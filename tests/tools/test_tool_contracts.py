"""Contract tests: every tool is typed, bounded, access-classified and safe."""
from __future__ import annotations

import pytest

from wellloop import tools

WRITE_ATTEMPTS = [
    "MATCH (n:Day) DETACH DELETE n",
    "CREATE (n:Day {id: 'x'})",
    "MATCH (n) SET n.hacked = true",
    "CALL db.labels()",
]


def test_catalog_is_well_formed() -> None:
    catalog = tools.catalog()
    assert len(catalog) >= 8
    for item in catalog:
        assert item["name"]
        assert item["version"].count(".") == 2
        assert item["access"] in {"read", "proposal", "write"}
        assert item["arguments"]["type"] == "object"
        assert isinstance(item["maxRows"], int) and item["maxRows"] > 0
        assert item["description"]


def test_no_tool_can_write_yet() -> None:
    assert {item["access"] for item in tools.catalog()} <= {"read", "proposal"}


@pytest.mark.parametrize("name", tools.names())
def test_unknown_arguments_are_rejected(store, name: str) -> None:
    result = tools.invoke(name, store, "demo-person", {"definitely_not_an_argument": 1})
    assert result["ok"] is False
    assert "unknown argument" in result["error"]


def test_required_arguments_are_enforced(store) -> None:
    result = tools.invoke("query_graph", store, "demo-person", {})
    assert result["ok"] is False
    assert "cypher is required" in result["error"]


@pytest.mark.parametrize("cypher", WRITE_ATTEMPTS)
def test_query_graph_refuses_writes_and_calls(store, cypher: str) -> None:
    before = store.execute("MATCH (n) RETURN count(n) AS n")[0]["n"]
    result = tools.invoke("query_graph", store, "demo-person", {"cypher": cypher})
    assert result["ok"] is False
    after = store.execute("MATCH (n) RETURN count(n) AS n")[0]["n"]
    assert before == after


def test_query_graph_returns_rows_with_a_bound(store) -> None:
    result = tools.invoke(
        "query_graph",
        store,
        "demo-person",
        {"cypher": "MATCH (d:Day) RETURN d.date AS date ORDER BY date DESC", "limit": 5},
    )
    assert result["ok"] is True
    assert result["access"] == "read"
    assert len(result["data"]["rows"]) <= 5
    assert result["data"]["columns"] == ["date"]


def test_context_tool_reports_the_store(store) -> None:
    result = tools.invoke("inspect_person_context", store, "demo-person", {"window_days": 30})
    assert result["ok"] is True
    data = result["data"]
    assert data["days"] == 90
    assert data["coverage"]["sleepDays"] > 0
    assert data["coverage"]["moodDays"] > 0
    assert data["habits"]


def test_design_experiment_is_a_proposal_only(store) -> None:
    before = store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"]
    result = tools.invoke(
        "design_experiment",
        store,
        "demo-person",
        {"hypothesis": "Afternoon caffeine delays my sleep"},
    )
    assert result["ok"] is True
    assert result["access"] == "proposal"
    assert result["data"]["requiresApproval"] is True
    assert result["data"]["created"] is False
    after = store.execute("MATCH (e:Experiment) RETURN count(e) AS n")[0]["n"]
    assert before == after


def test_evidence_assessment_levels() -> None:
    spec = tools.get("assess_evidence")
    assert spec is not None
    thin = spec.handler(None, "demo-person", {"sample_size": 3, "missing": 0, "window_days": 30})
    usable = spec.handler(None, "demo-person", {"sample_size": 14, "missing": 2, "window_days": 30})
    assert thin["level"] == "insufficient"
    assert usable["level"] == "usable"
    assert any("missing" in note for note in usable["notes"])
