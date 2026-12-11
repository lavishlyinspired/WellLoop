"""Read-only Cypher presets for the in-app Relate console.

The console is intentionally a whitelist: the API never accepts arbitrary
Cypher from the browser. Each entry is a real query against the embedded
`examples/demo.rl` store, so the UI can show the graph being queried rather than
a mock.
"""
from __future__ import annotations

import time

import relate

QUERIES: list[dict[str, str]] = [
    {
        "id": "labels",
        "title": "Node labels",
        "description": "Every label in the store and how many nodes carry it.",
        "cypher": "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS nodes ORDER BY nodes DESC",
    },
    {
        "id": "relationships",
        "title": "Relationship types",
        "description": "The edges that make this a graph rather than a table.",
        "cypher": "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS count ORDER BY count DESC",
    },
    {
        "id": "next-day",
        "title": "Caffeine → next-day sleep",
        "description": "The temporal traversal: a habit on day D, sleep on the wake-up day D+1.",
        "cypher": """MATCH (d:Day)-[:HAS_HABIT]->(h:HabitEvent)
WHERE h.type = 'afternoon_caffeine'
MATCH (d)-[:NEXT_DAY]->(n:Day)-[:HAS_SLEEP]->(s:SleepSession)
RETURN d.date AS caffeine_day, n.date AS sleep_day, s.onsetTime AS onset, s.onsetMin AS onset_min
ORDER BY d.date DESC LIMIT 10""",
    },
    {
        "id": "phase-comparison",
        "title": "Experiment phases",
        "description": "Baseline and intervention compared in one traversal.",
        "cypher": """MATCH (e:Experiment {id:'exp-caffeine-2pm'})-[:HAS_PHASE]->(p:ExperimentPhase)-[:INCLUDES_DAY]->(d:Day)-[:HAS_SLEEP]->(s:SleepSession)
RETURN p.type AS phase, count(s) AS nights, round(avg(s.onsetMin),1) AS mean_onset_min
ORDER BY phase""",
    },
    {
        "id": "evidence-lineage",
        "title": "Evidence lineage",
        "description": "The exact path from a claim to the days behind it.",
        "cypher": """MATCH (i:Insight {id:'insight-caffeine-sleep-energy'})-[:SUPPORTED_BY]->(w:EvidenceWindow)-[:CONTAINS]->(d:Day)
RETURN w.id AS window, w.startDate AS start_date, w.endDate AS end_date, w.sampleSize AS n, count(d) AS days""",
    },
    {
        "id": "confounders",
        "title": "Confounders by phase",
        "description": "Which real-life events touch which experimental window.",
        "cypher": """MATCH (c:Confounder)-[:AFFECTS]->(p:ExperimentPhase)
RETURN c.name AS confounder, p.type AS phase, count(*) AS touches
ORDER BY confounder""",
    },
    {
        "id": "untested",
        "title": "What to test next",
        "description": "Untested hypotheses are a traversal, not a backlog table.",
        "cypher": """MATCH (h:Hypothesis)
WHERE NOT EXISTS { MATCH (:Experiment)-[:TESTS]->(h) }
RETURN h.id AS id, h.statement AS statement, h.status AS status""",
    },
    {
        "id": "fulltext",
        "title": "Full-text habit search",
        "description": "Relate's full-text index over habit labels and notes.",
        "cypher": """MATCH (h:HabitEvent)
SEARCH h IN (FULLTEXT INDEX habit_text FOR 'coffee' LIMIT 5) SCORE AS score
RETURN h.label AS habit, h.type AS type, h.time AS time, round(score,2) AS score
ORDER BY score DESC""",
    },
    {
        "id": "provenance",
        "title": "Provenance",
        "description": "Every observation still points at the source that produced it.",
        "cypher": """MATCH (n)-[:FROM_SOURCE]->(s:DataSource)
RETURN s.name AS source, s.version AS version, count(n) AS nodes
ORDER BY nodes DESC""",
    },
]


def list_queries() -> list[dict[str, str]]:
    keys = ("id", "title", "description", "cypher")
    return [{key: query[key] for key in keys} for query in QUERIES]


def run_query(conn: relate.Connection, query_id: str) -> dict:
    query = next((item for item in QUERIES if item["id"] == query_id), None)
    if query is None:
        raise KeyError(query_id)

    started = time.perf_counter()
    rows = [dict(row) for row in conn.execute(query["cypher"]).fetchall()]
    elapsed_ms = (time.perf_counter() - started) * 1000

    return {
        "id": query["id"],
        "title": query["title"],
        "description": query["description"],
        "cypher": query["cypher"],
        "columns": list(rows[0].keys()) if rows else [],
        "rows": rows,
        "count": len(rows),
        "ms": round(elapsed_ms, 2),
    }
