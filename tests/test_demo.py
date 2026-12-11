from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from wellloop import analytics  # noqa: E402
from wellloop.seed import EXPERIMENT_CAFFEINE, build_demo  # noqa: E402
from wellloop.store import open_store  # noqa: E402


@pytest.fixture(scope="module")
def demo_path(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("wellloop") / "demo.rl"
    build_demo(path, reset=True)
    return path


@pytest.fixture
def conn(demo_path: Path):
    connection = open_store(demo_path)
    yield connection
    connection.close()


def test_seed_shape(conn) -> None:
    counts = {}
    for label in ("Day", "SleepSession", "MoodEntry", "HabitEvent", "Experiment"):
        row = conn.execute(
            f"MATCH (n:{label}) RETURN count(*) AS n"
        ).fetchone()
        counts[label] = dict(row)["n"]
    assert counts == {
        "Day": 90,
        "SleepSession": 87,
        "MoodEntry": 84,
        "HabitEvent": 103,
        "Experiment": 2,
    }


def test_association_is_grounded(conn) -> None:
    result = analytics.association(conn, "demo-person", window_days=90)
    assert result["claimType"] == "association"
    assert result["n"]["onsetCaffeine"] >= 5
    assert result["n"]["onsetNoCaffeine"] >= 5
    assert result["deltaOnsetMin"] > 20
    assert result["ciOnset"]["low"] > 0
    assert result["deltaEnergy"] < 0
    assert "doesn't prove" in result["summary"]


def test_experiment_evaluation(conn) -> None:
    result = analytics.evaluate_experiment(conn, EXPERIMENT_CAFFEINE, persist=False)
    assert result["status"] == "evaluated"
    assert result["deltaOnsetMin"] < 0
    assert result["ciOnset"]["high"] < 0
    assert result["adherenceRate"] >= 0.6
    assert "illness" in result["confounders"]
    assert result["baseline"]["n"] >= 5
    assert result["intervention"]["n"] >= 5


def test_evidence_lineage(conn) -> None:
    evidence = analytics.evidence_path(conn, "insight-caffeine-sleep-energy")
    assert evidence is not None
    assert evidence["window"]["sampleSize"] > 0
    assert len(evidence["days"]) == 90
    assert any(row["caffeine"] for row in evidence["days"])
    assert any(not row["caffeine"] for row in evidence["days"])


def test_next_experiment_and_search(conn) -> None:
    nxt = analytics.what_to_test_next(conn, "demo-person")
    assert any(item["id"] == "hyp-late-screen" for item in nxt)
    assert all("reasons" in item for item in nxt)
    hits = analytics.search_habits(conn, "coffee")
    assert hits
    assert all("label" in hit for hit in hits)


def test_graph_payload(conn) -> None:
    payload = analytics.graph_payload(conn)
    assert payload["meta"]["nodeCount"] > 400
    assert payload["meta"]["linkCount"] > 500
    assert payload["meta"]["minDayIndex"] == 0
    assert payload["meta"]["maxDayIndex"] == 89


def test_reseed_is_idempotent(demo_path: Path) -> None:
    before = open_store(demo_path)
    counts_before = dict(
        before.execute("MATCH (n) RETURN count(*) AS n").fetchone()
    )["n"]
    before.close()

    build_demo(demo_path, reset=False)

    after = open_store(demo_path)
    counts_after = dict(after.execute("MATCH (n) RETURN count(*) AS n").fetchone())["n"]
    after.close()
    assert counts_after == counts_before


def test_api_smoke() -> None:
    from fastapi.testclient import TestClient

    from wellloop.api import app

    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        today = client.get("/api/today")
        assert today.status_code == 200
        assert today.json()["date"]
        pattern = client.get("/api/patterns").json()
        assert pattern["claimType"] == "association"
        experiments = client.get("/api/experiments").json()
        assert experiments
        graph = client.get("/api/graph").json()
        assert graph["meta"]["nodeCount"] > 100
        assert client.get("/api/export/experiment/exp-caffeine-2pm.md").status_code == 200

        queries = client.get("/api/relate/queries").json()
        assert len(queries) >= 8
        assert all({"id", "title", "cypher"} <= set(query) for query in queries)

        labels = client.get("/api/relate/query/labels").json()
        assert labels["columns"] == ["label", "nodes"]
        assert labels["count"] >= 5
        assert any(row["label"] == "Day" for row in labels["rows"])
        assert labels["ms"] >= 0

        assert client.get("/api/relate/query/not-a-query").status_code == 404
