"""Nodes for the investigation workflow.

Each node returns a partial state update. The nodes are plain functions so the
same code runs under LangGraph and under the sequential fallback, and so each
one can be tested without a model.
"""
from __future__ import annotations

import re
import time
import uuid
from collections import deque
from typing import Any

from .. import memory, tools
from .state import AgentContext, InvestigationState

RECENT_INVESTIGATIONS: deque[dict] = deque(maxlen=50)

METRIC_LABEL = {
    "energy": "Energy",
    "sleep_onset_min": "Sleep onset",
    "sleep_duration_min": "Sleep duration",
}

DIRECTION = {
    "energy": ("higher", "lower"),
    "sleep_onset_min": ("later", "earlier"),
    "sleep_duration_min": ("longer", "shorter"),
}


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def outcome_from(question: str) -> str:
    text = (question or "").lower()
    if any(word in text for word in ("energy", "tired", "fatigue", "flat", "mood")):
        return "energy"
    if any(word in text for word in ("sleep", "caffeine", "insomnia", "onset", "night")):
        return "sleep_onset_min"
    return "energy"


def window_from(question: str) -> int:
    match = re.search(r"(\d+)\s*(day|week|month)s?", (question or "").lower())
    if not match:
        return 28
    value = int(match.group(1)) * {"day": 1, "week": 7, "month": 30}[match.group(2)]
    return max(7, min(180, value))


def _step_tool(step: dict) -> str:
    return str(step.get("tool") or "")


def _step_data(state: InvestigationState, tool: str) -> dict | None:
    for step in state.get("steps", []):
        if step.get("tool") == tool and step.get("ok"):
            data = step.get("data")
            return data if isinstance(data, dict) else None
    return None


def _draft_plan(state: InvestigationState) -> list[dict]:
    question = state.get("question", "")
    text = question.lower()
    outcome = state.get("outcome", "energy")
    window = int(state.get("window_days") or 28)
    plan: list[dict] = []

    if any(word in text for word in ("last time", "before", "earlier", "previously", "again", "history")):
        plan.append(
            {
                "tool": "recall_investigations",
                "args": {"question": question, "limit": 3},
                "why": "what has already been investigated",
            }
        )

    plan += [
        {
            "tool": "compare_baseline",
            "args": {"metric": outcome, "window_days": window},
            "why": "recent observations against the previous period",
        },
        {
            "tool": "inspect_confounders",
            "args": {},
            "why": "competing explanations that overlap logged days",
        },
    ]
    if outcome in ("energy", "sleep_onset_min"):
        plan.append(
            {
                "tool": "discover_patterns",
                "args": {"window_days": max(90, window)},
                "why": "deterministic caffeine/sleep association with intervals",
            }
        )
    plan.append(
        {"tool": "trace_evidence", "args": {}, "why": "insights already stored with windows"}
    )
    if any(word in text for word in ("similar", "wording", "which habit", "find")):
        plan.append(
            {
                "tool": "semantic_search",
                "args": {"q": question, "limit": 4},
                "why": "wording-similar habit events",
            }
        )
    if any(word in text for word in ("test", "experiment", "try", "next", "should i")):
        plan.append(
            {
                "tool": "recommend_next_experiment",
                "args": {"limit": 2},
                "why": "untested hypotheses already in the graph",
            }
        )
    if any(word in text for word in ("should i test", "design", "create an experiment", "propose")):
        plan.append(
            {
                "tool": "design_experiment",
                "args": {"hypothesis": question, "behaviour": ""},
                "why": "draft a proposal that a person must approve",
            }
        )
    return plan


# --------------------------------------------------------------------------
# nodes
# --------------------------------------------------------------------------


def understand_question(state: InvestigationState, ctx: AgentContext) -> dict:
    question = state.get("question", "").strip()
    outcome = outcome_from(question)
    window = window_from(question)
    return {
        "outcome": outcome,
        "window_days": window,
        "notes": [f"outcome: {METRIC_LABEL[outcome]}", f"window: {window} days"],
    }


def load_person_context(state: InvestigationState, ctx: AgentContext) -> dict:
    result = tools.invoke(
        "inspect_person_context",
        ctx["store"],
        ctx["person_id"],
        {"window_days": state.get("window_days", 28)},
    )
    notes = list(state.get("notes", []))
    if not result.get("ok"):
        return {"context": {}, "notes": notes + [f"context unavailable: {result.get('error')}"]}

    context = result["data"]
    days = int(context.get("days") or 0)
    window = int(state.get("window_days") or 28)
    if days and days < window:
        window = max(7, days)
        notes.append(f"window narrowed to the {days} days on file")
    return {"context": context, "window_days": window, "notes": notes}


def plan_investigation(state: InvestigationState, ctx: AgentContext) -> dict:
    draft = _draft_plan(state)
    notes = list(state.get("notes", []))
    provider = ctx.get("provider")
    refined = None
    if provider is not None:
        try:
            refined = provider.refine_plan(
                state.get("question", ""),
                state.get("context", {}),
                tools.catalog(),
                draft,
            )
        except Exception as error:  # noqa: BLE001 - provider is optional
            notes.append(f"planner unavailable: {type(error).__name__}")
    if refined and refined.get("steps"):
        if refined.get("note"):
            notes.append(str(refined["note"])[:160])
        return {"plan": refined["steps"], "notes": notes}
    return {"plan": draft, "notes": notes}


def validate_plan(state: InvestigationState, ctx: AgentContext) -> dict:
    allowed = {item["name"] for item in tools.catalog()}
    clean: list[dict] = []
    notes = list(state.get("notes", []))
    for step in (state.get("plan") or [])[:6]:
        name = _step_tool(step)
        spec = tools.get(name)
        if spec is None:
            notes.append(f"dropped unknown tool {name!r}")
            continue
        if spec.access == "write":
            notes.append(f"dropped write tool {name!r}")
            continue
        args = step.get("args") if isinstance(step.get("args"), dict) else {}
        clean.append({"tool": name, "args": args, "why": str(step.get("why") or "")[:120]})
    if not clean:
        clean = [{"tool": "compare_baseline", "args": {"metric": state.get("outcome", "energy")}, "why": "fallback"}]
    return {"plan": clean, "notes": notes}


def execute_selected_tools(state: InvestigationState, ctx: AgentContext) -> dict:
    steps = list(state.get("steps", []))
    trace = list(state.get("trace", []))
    max_steps = int(ctx.get("max_steps") or 8)
    max_ms = float(ctx.get("max_ms") or 8000)
    started = time.perf_counter()

    for step in state.get("plan") or []:
        if len(steps) >= max_steps:
            trace.append({"tool": "budget", "ok": False, "why": "step budget reached"})
            break
        if (time.perf_counter() - started) * 1000 > max_ms:
            trace.append({"tool": "budget", "ok": False, "why": "time budget reached"})
            break
        name = _step_tool(step)
        result = tools.invoke(name, ctx["store"], ctx["person_id"], step.get("args") or {})
        steps.append(
            {
                "tool": name,
                "ok": bool(result.get("ok")),
                "ms": result.get("ms"),
                "error": result.get("error"),
                "data": result.get("data"),
            }
        )
        trace.append(
            {
                "tool": name,
                "args": step.get("args") or {},
                "ok": bool(result.get("ok")),
                "ms": result.get("ms"),
                "why": step.get("why") or "",
            }
        )
    return {"steps": steps, "trace": trace, "plan": []}


def assess_evidence(state: InvestigationState, ctx: AgentContext) -> dict:
    baseline = _step_data(state, "compare_baseline") or {}
    recent = baseline.get("recent") or {}
    previous = baseline.get("previous") or {}
    sample = int(recent.get("n") or 0) + int(previous.get("n") or 0)
    context = state.get("context") or {}
    coverage = context.get("coverage") or {}
    missing = int(coverage.get("energyMissing") or 0)

    result = tools.invoke(
        "assess_evidence",
        ctx["store"],
        ctx["person_id"],
        {
            "sample_size": sample,
            "missing": missing,
            "window_days": int(state.get("window_days") or 28),
        },
    )
    assessment = result.get("data") or {"level": "insufficient", "notes": ["assessment failed"]}
    loops = int(state.get("loops") or 0)
    update: dict[str, Any] = {"assessment": assessment, "loops": loops}

    if assessment.get("level") == "insufficient" and loops < int(ctx.get("max_loops") or 1):
        window = int(state.get("window_days") or 28)
        wider = min(180, max(window * 2, window + 30))
        update["plan"] = [
            {
                "tool": "compare_baseline",
                "args": {"metric": state.get("outcome", "energy"), "window_days": wider},
                "why": "widen the window once after insufficient evidence",
            }
        ]
        update["loops"] = loops + 1
        update["notes"] = list(state.get("notes", [])) + [
            f"widened the window to {wider} days to look for a baseline"
        ]
    return update


def route_after_assessment(state: InvestigationState) -> str:
    return "retry" if state.get("plan") else "done"


def compose_grounded_answer(state: InvestigationState, ctx: AgentContext) -> dict:
    steps = state.get("steps", [])
    assessment = state.get("assessment") or {}
    outcome = state.get("outcome", "energy")
    label = METRIC_LABEL[outcome]
    claims: list[dict] = []

    baseline = _step_data(state, "compare_baseline") or {}
    if baseline.get("delta") is not None:
        claims.append(
            {
                "kind": "observation",
                "tool": "compare_baseline",
                "text": (
                    f"{label} averaged {baseline['recent']['mean']} across "
                    f"{baseline['recent']['n']} recent observations and "
                    f"{baseline['previous']['mean']} across {baseline['previous']['n']} earlier ones "
                    f"({baseline['delta']:+.1f})."
                ),
                "n": baseline["recent"]["n"] + baseline["previous"]["n"],
                "sources": (baseline.get("recentDates") or []) + (baseline.get("previousDates") or []),
            }
        )

    patterns = _step_data(state, "discover_patterns") or {}
    if patterns.get("summary"):
        counts = patterns.get("n") or {}
        claim = {
            "kind": "association",
            "tool": "discover_patterns",
            "text": str(patterns["summary"]),
            "n": counts,
            "sources": patterns.get("dates") or [],
        }
        if counts.get("onsetCaffeine") is not None:
            claim["nText"] = (
                f"{counts.get('onsetCaffeine')} with vs {counts.get('onsetNoCaffeine')} without"
            )
        claims.append(claim)

    confounders = _step_data(state, "inspect_confounders") or {}
    tags = confounders.get("confounders") or []
    if tags:
        top = tags[0]
        claims.append(
            {
                "kind": "context",
                "tool": "inspect_confounders",
                "text": (
                    f"{len(tags)} context tags overlap logged days; the most frequent is "
                    f"{top['label']} ({top['days']} days)."
                ),
                "n": sum(int(item.get("days") or 0) for item in tags),
                "sources": top.get("sampleDates") or [],
            }
        )

    lineage = _step_data(state, "trace_evidence") or {}
    insights = lineage.get("insights") or []
    if insights:
        claims.append(
            {
                "kind": "observation",
                "tool": "trace_evidence",
                "text": f"{len(insights)} stored insight(s) already carry an evidence window.",
                "n": len(insights),
                "sources": [],
            }
        )

    recalled = _step_data(state, "recall_investigations") or {}
    prior = recalled.get("investigations") or []
    if prior:
        claims.append(
            {
                "kind": "observation",
                "tool": "recall_investigations",
                "text": (
                    f"{len(prior)} earlier investigation(s) used similar wording; the most recent "
                    f"asked “{str(prior[0].get('question') or '')[:70]}”."
                ),
                "n": len(prior),
                "sources": [],
            }
        )

    candidates = (_step_data(state, "recommend_next_experiment") or {}).get("candidates") or []
    if candidates:
        claims.append(
            {
                "kind": "hypothesis",
                "tool": "recommend_next_experiment",
                "text": f"Untested in this graph: {candidates[0]['statement']}",
                "n": len(candidates),
                "sources": [],
            }
        )

    limits = list(assessment.get("notes") or [])
    if not limits:
        limits.append("the graph did not return an assessment")
    limits.append("an association in one person's data is not proof of cause")

    failed = [step["tool"] for step in steps if not step.get("ok")]
    if failed:
        limits.append(f"tool(s) that did not return evidence: {', '.join(sorted(set(failed)))}")

    insufficient = assessment.get("level") == "insufficient" or not baseline.get("delta")
    threshold = {"energy": 0.3, "sleep_onset_min": 5.0, "sleep_duration_min": 10.0}.get(outcome, 0.3)
    delta = baseline.get("delta")
    if insufficient or delta is None:
        summary = (
            f"The graph does not have enough usable {label.lower()} observations to say "
            "whether it has been changing. Logging more days is the next step, not a new theory."
        )
    elif abs(delta) <= threshold:
        summary = (
            f"{label} has not moved meaningfully: the recent average is {delta:+} against the "
            f"previous period across {baseline.get('recent', {}).get('n')}+"
            f"{baseline.get('previous', {}).get('n')} observations, so the graph does not "
            "support a decline."
        )
    else:
        up, down = DIRECTION.get(outcome, ("higher", "lower"))
        direction = up if delta > 0 else down
        summary = (
            f"{label} is {direction} by {abs(delta):.1f} between the recent period "
            f"({baseline.get('recent', {}).get('n')} observations) and the previous one "
            f"({baseline.get('previous', {}).get('n')}). "
            + (claims[1]["text"] if len(claims) > 1 and claims[1]["kind"] == "association" else "")
        ).strip()

    answer = {
        "title": f"{label} investigation",
        "summary": summary,
        "claims": claims,
        "limits": limits,
        "next": (
            f"A test to consider: {candidates[0]['statement']} (requires your approval)."
            if candidates
            else "More logged days, with confounders tagged, would make the next answer stronger."
        ),
        "insufficient": insufficient,
        "assessment": assessment,
    }

    proposal = _step_data(state, "design_experiment") or {}
    if proposal.get("proposalId"):
        answer["proposal"] = {
            "id": proposal["proposalId"],
            "status": proposal.get("status"),
            "name": (proposal.get("design") or {}).get("name"),
            "requiresApproval": True,
            "design": proposal.get("design"),
        }
        answer["next"] = "A proposal is waiting for your approval; nothing has been created."

    provider = ctx.get("provider")
    if provider is not None and not insufficient:
        try:
            prose = provider.rewrite_answer(answer)
        except Exception:  # noqa: BLE001 - prose is optional
            prose = None
        if prose:
            answer["prose"] = prose
            answer["proseNote"] = "model-written from the same numbers; it adds no facts"

    return {"answer": answer}


def persist_investigation_summary(state: InvestigationState, ctx: AgentContext) -> dict:
    """Keep the summary in the graph (schema v2) and in an in-process ring."""
    investigation_id = uuid.uuid4().hex[:12]
    payload = {**state, "investigationId": investigation_id}
    stored = None
    try:
        stored = memory.record(tools.connection(ctx["store"]), ctx["person_id"], payload)
    except Exception:  # noqa: BLE001 - memory must never break an answer
        stored = None
    RECENT_INVESTIGATIONS.appendleft(
        {
            "id": investigation_id,
            "at": time.time(),
            "question": state.get("question", ""),
            "answer": state.get("answer", {}),
            "trace": state.get("trace", []),
        }
    )
    return {"investigation_id": investigation_id, "memoryStored": bool(stored)}
