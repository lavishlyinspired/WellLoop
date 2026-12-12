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


def test_experiment_plan_compares_tested_and_open(conn) -> None:
    plan = analytics.experiment_plan(conn, "demo-person")
    caffeine = next(
        item for item in plan["tested"] if item["experimentId"] == EXPERIMENT_CAFFEINE
    )
    assert caffeine["conclusive"] is True
    assert caffeine["deltaOnsetMin"] < 0
    assert plan["recommended"]["hypothesisId"] == "hyp-late-screen"
    assert plan["recommended"]["design"]["primaryOutcome"] == "sleep_onset_min"
    assert plan["summary"]


def test_ask_runs_real_cypher(conn) -> None:
    from wellloop import ask

    result = ask.answer(
        conn, "demo-person", "Which habits are connected to my sleep?", "habit_sleep"
    )
    assert result["intent"] == "habit_sleep"
    assert result["queries"]
    assert result["queries"][0]["cypher"].lstrip().startswith("MATCH")
    assert result["queries"][0]["ms"] >= 0
    assert any(row[0] == "afternoon caffeine" for row in result["table"]["rows"])
    assert result["llm"]["used"] is False


def test_ask_covers_every_intent(conn) -> None:
    from wellloop import ask

    for intent in ask.INTENTS:
        result = ask.answer(conn, "demo-person", "show me", intent)
        assert result["intent"] == intent, intent
        assert result["answer"], intent
        assert result["queries"], intent


def test_csv_import_parser() -> None:
    from wellloop.importing import parse_csv

    days = parse_csv(
        "date,sleep_onset_time,sleep_duration_min,energy,habits,activity\n"
        "2026-12-11,23:05,435,6,evening walk:Evening walk@19:15,\n"
        "2026-12-12,00:10,395,5,late screen:Screen after 22:00@22:40,run:35\n"
    )
    assert len(days) == 2
    assert days[0]["sleep"]["onsetTime"] == "23:05"
    assert days[0]["mood"]["energy"] == 6
    assert days[0]["habits"][0]["type"] == "evening_walk"
    assert days[0]["habits"][0]["time"] == "19:15"
    assert days[1]["habits"][0]["type"] == "late_screen"
    assert days[1]["activity"][0]["type"] == "run"
    assert days[1]["activity"][0]["durationMin"] == 35


def test_read_only_cypher_guard() -> None:
    from wellloop import ai

    assert "LIMIT 50" in ai.validate_read_only("MATCH (n) RETURN n")
    for bad in ("MATCH (n) DELETE n", "CREATE (n:Day)", "MATCH (n) SET n.x = 1"):
        try:
            ai.validate_read_only(bad)
        except ValueError:
            continue
        raise AssertionError(f"write query was accepted: {bad}")


def test_curated_console_fallback_runs(conn) -> None:
    from wellloop import ai

    fallback = ai.curated_for(
        conn, "demo-person", "which habits are connected to my sleep?", "model down"
    )
    assert fallback["ok"] is True
    assert fallback["source"] == "curated"
    assert fallback["cypher"].lstrip().startswith("MATCH")
    assert fallback["params"]
    result = ai.run(conn, fallback["cypher"], limit=5, params=fallback["params"])
    assert result["returned"] <= 5
    assert result["columns"]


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

        plan = client.get("/api/next/plan").json()
        assert plan["recommended"]["design"]["baselineDays"] > 0
        suggestions = client.get("/api/ask/suggestions").json()
        assert suggestions and all({"intent", "question"} <= set(item) for item in suggestions)
        asked = client.post(
            "/api/ask",
            json={
                "question": "Which habits are connected to my sleep?",
                "intent": "habit_sleep",
            },
        )
        assert asked.status_code == 200
        assert asked.json()["queries"][0]["cypher"]

        assert client.get("/api/ai/status").status_code == 200
        run = client.post(
            "/api/relate/run",
            json={"cypher": "MATCH (n) RETURN count(*) AS n", "limit": 5},
        )
        assert run.status_code == 200
        assert run.json()["rows"][0]["n"] > 0
        refused = client.post(
            "/api/relate/run", json={"cypher": "MATCH (n) DELETE n"}
        )
        assert refused.status_code == 400

        assert client.get("/api/relate/query/not-a-query").status_code == 404
