"""The first vertical slice: an open-ended question, bounded tools, grounded answer."""
from __future__ import annotations

from wellloop import agents, tools
from wellloop.agents import nodes
from wellloop.providers.base import DeterministicProvider
from wellloop.store import open_store

ACCEPTANCE = "Why has my energy been declining?"


def test_acceptance_question_returns_a_grounded_answer(store) -> None:
    result = agents.investigate(store, "demo-person", ACCEPTANCE)

    assert result["framework"] in {"langgraph", "sequential"}
    assert result["windowDays"] >= 7
    assert result["budget"]["stepsUsed"] <= result["budget"]["maxSteps"]

    answer = result["answer"]
    assert answer["title"]
    assert answer["claims"], "an investigation must return evidence"
    assert answer["limits"], "an investigation must state its limits"

    kinds = {claim["kind"] for claim in result["claims"]}
    assert kinds <= {"observation", "association", "context", "hypothesis"}

    for claim in result["claims"]:
        assert claim["text"]
        assert claim["tool"] in tools.names()

    baseline = next(
        step for step in result["steps"] if step["tool"] == "compare_baseline"
    )
    assert baseline["ok"] is True


def test_the_answer_refuses_a_decline_the_data_does_not_show(store) -> None:
    result = agents.investigate(store, "demo-person", ACCEPTANCE)
    summary = result["answer"]["summary"].lower()
    assert "does not support a decline" in summary or "has not moved" in summary


def test_investigation_never_touches_user_data(store) -> None:
    labels = ("Day", "SleepSession", "MoodEntry", "HabitEvent", "Experiment")
    before = {
        label: store.execute(f"MATCH (n:{label}) RETURN count(n) AS n")[0]["n"] for label in labels
    }

    agents.investigate(store, "demo-person", "What should I test next?")

    after = {
        label: store.execute(f"MATCH (n:{label}) RETURN count(n) AS n")[0]["n"] for label in labels
    }
    assert after == before


def test_missing_data_produces_an_honest_answer(empty_conn) -> None:
    result = agents.investigate(empty_conn, "demo-person", ACCEPTANCE)
    answer = result["answer"]
    assert answer["insufficient"] is True
    assert "does not have enough" in answer["summary"]
    assert result["assessment"]["level"] == "insufficient"


def test_the_workflow_respects_its_step_budget(store) -> None:
    result = agents.investigate(store, "demo-person", ACCEPTANCE, max_steps=2)
    assert result["budget"]["stepsUsed"] <= 2
    assert len(result["steps"]) <= 2


def test_an_unknown_tool_from_the_model_is_dropped(store) -> None:
    class BadPlanner(DeterministicProvider):
        def refine_plan(self, question, context, catalog, draft):
            return {
                "steps": [
                    {"tool": "run_arbitrary_sql", "args": {}, "why": "nope"},
                    {"tool": "compare_baseline", "args": {"metric": "energy"}, "why": "allowed"},
                ],
                "note": "mixed plan",
            }

    result = agents.investigate(store, "demo-person", ACCEPTANCE, provider=BadPlanner())
    used = {step["tool"] for step in result["steps"]}
    assert "run_arbitrary_sql" not in used
    assert "compare_baseline" in used


def test_question_window_is_parsed_and_clamped() -> None:
    assert nodes.window_from("how was the last 2 weeks?") == 14
    assert nodes.window_from("the last 400 days") == 180
    assert nodes.window_from("no window mentioned") == 28
    assert nodes.outcome_from("why is my sleep worse") == "sleep_onset_min"
    assert nodes.outcome_from("why am I tired") == "energy"


def test_empty_store_schema_still_opens(tmp_path) -> None:
    connection = open_store(tmp_path / "tiny.rl")
    try:
        context = tools.invoke("inspect_person_context", connection, "demo-person", {})
        assert context["ok"] is True
        assert context["data"]["days"] == 0
    finally:
        connection.close()


def test_the_endpoint_keeps_the_connection_on_the_event_loop() -> None:
    """Relate connections are thread-affine; a sync endpoint would break them."""
    import inspect

    from wellloop import api

    assert inspect.iscoroutinefunction(api.agent_investigate)
