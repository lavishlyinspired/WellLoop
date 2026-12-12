"""LangGraph workflow for bounded, grounded investigation.

The same node functions run under LangGraph when it is installed, and under a
small sequential runner otherwise, so the feature degrades instead of breaking.
"""
from __future__ import annotations

import time
from typing import Any

from ..providers.base import DeterministicProvider
from . import nodes
from .state import InvestigationState

NODE_ORDER = (
    ("understand_question", nodes.understand_question),
    ("load_person_context", nodes.load_person_context),
    ("plan_investigation", nodes.plan_investigation),
    ("validate_plan", nodes.validate_plan),
    ("execute_selected_tools", nodes.execute_selected_tools),
    ("assess_evidence", nodes.assess_evidence),
    ("compose_grounded_answer", nodes.compose_grounded_answer),
    ("persist_investigation_summary", nodes.persist_investigation_summary),
)


def langgraph_available() -> bool:
    try:
        from langgraph.graph import StateGraph  # noqa: F401
    except Exception:  # noqa: BLE001 - optional dependency
        return False
    return True


def build_graph(ctx: dict):
    from langgraph.graph import END, StateGraph

    graph = StateGraph(InvestigationState)
    for name, node in NODE_ORDER:
        graph.add_node(name, lambda state, node=node: node(state, ctx))
    graph.set_entry_point("understand_question")
    graph.add_edge("understand_question", "load_person_context")
    graph.add_edge("load_person_context", "plan_investigation")
    graph.add_edge("plan_investigation", "validate_plan")
    graph.add_edge("validate_plan", "execute_selected_tools")
    graph.add_edge("execute_selected_tools", "assess_evidence")
    graph.add_conditional_edges(
        "assess_evidence",
        nodes.route_after_assessment,
        {"retry": "execute_selected_tools", "done": "compose_grounded_answer"},
    )
    graph.add_edge("compose_grounded_answer", "persist_investigation_summary")
    graph.add_edge("persist_investigation_summary", END)
    return graph.compile()


def run_sequential(ctx: dict, state: dict) -> dict:
    state.update(nodes.understand_question(state, ctx))
    state.update(nodes.load_person_context(state, ctx))
    state.update(nodes.plan_investigation(state, ctx))
    state.update(nodes.validate_plan(state, ctx))
    for _ in range(int(ctx.get("max_loops") or 1) + 1):
        state.update(nodes.execute_selected_tools(state, ctx))
        state.update(nodes.assess_evidence(state, ctx))
        if nodes.route_after_assessment(state) != "retry":
            break
        state.update(nodes.validate_plan(state, ctx))
    state["plan"] = []
    state.update(nodes.compose_grounded_answer(state, ctx))
    state.update(nodes.persist_investigation_summary(state, ctx))
    return state


def investigate(
    store: Any,
    person_id: str,
    question: str,
    provider: Any = None,
    max_steps: int = 8,
    max_loops: int = 1,
    max_ms: float = 8000.0,
) -> dict:
    """Run one bounded investigation and return the answer plus its trace."""
    started = time.perf_counter()
    provider = provider or DeterministicProvider()
    ctx = {
        "store": store,
        "person_id": person_id,
        "provider": provider,
        "max_steps": max(1, min(int(max_steps), 10)),
        "max_loops": max(0, min(int(max_loops), 2)),
        "max_ms": max(500.0, float(max_ms)),
    }
    initial: dict = {
        "question": question,
        "person_id": person_id,
        "steps": [],
        "trace": [],
        "loops": 0,
    }

    if langgraph_available():
        final = build_graph(ctx).invoke(initial)
        framework = "langgraph"
    else:
        final = run_sequential(ctx, initial)
        framework = "sequential"

    answer = final.get("answer") or {}
    steps = [
        {"tool": step.get("tool"), "ok": step.get("ok"), "ms": step.get("ms"), "error": step.get("error")}
        for step in final.get("steps", [])
    ]
    return {
        "investigationId": final.get("investigation_id"),
        "question": question,
        "framework": framework,
        "provider": getattr(provider, "name", "deterministic"),
        "outcome": final.get("outcome"),
        "windowDays": final.get("window_days"),
        "answer": answer,
        "claims": answer.get("claims", []),
        "limits": answer.get("limits", []),
        "assessment": final.get("assessment"),
        "steps": steps,
        "trace": final.get("trace", []),
        "notes": final.get("notes", []),
        "memoryStored": bool(final.get("memoryStored")),
        "budget": {
            "maxSteps": ctx["max_steps"],
            "stepsUsed": len(steps),
            "maxLoops": ctx["max_loops"],
            "maxMs": ctx["max_ms"],
        },
        "ms": round((time.perf_counter() - started) * 1000, 2),
    }
