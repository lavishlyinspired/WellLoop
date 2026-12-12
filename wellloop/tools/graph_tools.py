"""Read-only graph tools: person context, validated Cypher, temporal context."""
from __future__ import annotations

from typing import Any

from .. import ai
from . import ToolSpec, ToolValidationError, fetch_rows, register

FORBIDDEN_IN_CYPHER = ("CALL",)


def inspect_person_context(store: Any, person_id: str, args: dict) -> dict:
    window = int(args.get("window_days") or 30)
    bounds_rows = fetch_rows(store, 
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)
        RETURN min(d.date) AS firstDate, max(d.date) AS lastDate, count(d) AS days
        """,
        {"pid": person_id},
    )
    bounds = bounds_rows[0] if bounds_rows else {}
    coverage = fetch_rows(store, 
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)
        OPTIONAL MATCH (d)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:HAS_MOOD]->(m:MoodEntry)
        RETURN count(d) AS days,
               count(DISTINCT s) AS sleepDays,
               count(DISTINCT m) AS moodDays,
               sum(CASE WHEN m IS NOT NULL AND m.energy IS NULL THEN 1 ELSE 0 END) AS energyMissing,
               sum(CASE WHEN s IS NOT NULL AND s.onsetMin IS NULL THEN 1 ELSE 0 END) AS onsetMissing
        """,
        {"pid": person_id},
    )
    counts = coverage[0] if coverage else {}
    habits = fetch_rows(store, 
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(:Day)-[:HAS_HABIT]->(h:HabitEvent)
        RETURN h.type AS type, count(*) AS days ORDER BY days DESC
        """,
        {"pid": person_id},
    )
    return {
        "person": person_id,
        "firstDate": bounds.get("firstDate"),
        "lastDate": bounds.get("lastDate"),
        "latestDate": bounds.get("lastDate"),
        "days": counts.get("days", 0),
        "windowDays": window,
        "coverage": {
            "sleepDays": counts.get("sleepDays", 0),
            "moodDays": counts.get("moodDays", 0),
            "energyMissing": counts.get("energyMissing", 0),
            "onsetMissing": counts.get("onsetMissing", 0),
        },
        "habits": [{"type": row["type"], "days": row["days"]} for row in habits[:8]],
    }


def query_graph(store: Any, person_id: str, args: dict) -> dict:
    raw = str(args.get("cypher") or "")
    limit = int(args.get("limit") or 25)
    upper = raw.upper()
    for word in FORBIDDEN_IN_CYPHER:
        if f" {word} " in f" {upper} ":
            raise ToolValidationError(
                "query_graph does not allow procedure calls; use MATCH/WITH/RETURN only"
            )
    try:
        cypher = ai.validate_read_only(raw)
    except ValueError as error:  # noqa: BLE001 - becomes a structured tool error
        raise ToolValidationError(str(error)) from error

    if " LIMIT " in f" {cypher.upper()} ":
        try:
            declared = int(cypher.upper().rsplit("LIMIT", 1)[1].strip().split()[0])
        except (ValueError, IndexError):
            declared = limit
        if declared > limit:
            raise ToolValidationError(f"query_graph allows at most LIMIT {limit}")

    result_rows = fetch_rows(store, cypher, {})
    columns = list(result_rows[0].keys()) if result_rows else []
    return {
        "cypher": cypher,
        "columns": columns,
        "rows": result_rows[:limit],
        "rowCount": len(result_rows),
        "truncated": len(result_rows) > limit,
        "person": person_id,
    }


def inspect_temporal_context(store: Any, person_id: str, args: dict) -> dict:
    day_date = str(args.get("date") or "")
    day_rows = fetch_rows(store,
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day {date: $date})
        OPTIONAL MATCH (d)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:HAS_MOOD]->(m:MoodEntry)
        OPTIONAL MATCH (prev:Day)-[:NEXT_DAY]->(d)
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(next:Day)
        OPTIONAL MATCH (next)-[:HAS_SLEEP]->(nextSleep:SleepSession)
        OPTIONAL MATCH (next)-[:HAS_MOOD]->(nextMood:MoodEntry)
        RETURN d.date AS date, d.dayIndex AS dayIndex, d.phase AS phase,
               s.onsetMin AS onsetMin, s.onsetTime AS onsetTime, s.durationMin AS durationMin,
               m.energy AS energy, m.stress AS stress,
               prev.date AS previousDate, next.date AS nextDate,
               nextSleep.onsetMin AS nextOnsetMin, nextMood.energy AS nextEnergy
        """,
        {"pid": person_id, "date": day_date},
    )
    if not day_rows:
        return {"date": day_date, "found": False}
    row = day_rows[0]
    habits = fetch_rows(store, 
        """
        MATCH (:Day {date: $date})-[:HAS_HABIT]->(h:HabitEvent)
        RETURN h.type AS type, h.time AS time, h.label AS label ORDER BY h.time
        """,
        {"date": day_date},
    )
    return {
        "date": row["date"],
        "found": True,
        "phase": row.get("phase"),
        "sleep": {
            "onsetMin": row.get("onsetMin"),
            "onsetTime": row.get("onsetTime"),
            "durationMin": row.get("durationMin"),
        },
        "mood": {"energy": row.get("energy"), "stress": row.get("stress")},
        "habits": [dict(item) for item in habits],
        "previousDate": row.get("previousDate"),
        "nextDate": row.get("nextDate"),
        "nextDay": {"onsetMin": row.get("nextOnsetMin"), "energy": row.get("nextEnergy")},
        "convention": "a sleep session belongs to the wake-up day",
    }


register(
    ToolSpec(
        name="inspect_person_context",
        version="1.0.0",
        access="read",
        description=(
            "Person-level context: first and last day in the store, how many days have "
            "sleep and mood, which habits exist, and the requested window length."
        ),
        input_schema={
            "type": "object",
            "properties": {"window_days": {"type": "integer", "minimum": 1, "maximum": 365}},
            "additionalProperties": False,
        },
        handler=inspect_person_context,
    )
)

register(
    ToolSpec(
        name="query_graph",
        version="1.0.0",
        access="read",
        description=(
            "Run one validated, read-only Cypher query with no parameters. Only "
            "MATCH/WITH/RETURN, a single statement, and a bounded LIMIT."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "cypher": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            },
            "required": ["cypher"],
            "additionalProperties": False,
        },
        handler=query_graph,
        max_rows=50,
    )
)

register(
    ToolSpec(
        name="inspect_temporal_context",
        version="1.0.0",
        access="read",
        description=(
            "One day with its sleep, mood and habits, plus the previous and next day "
            "so a caffeine-today/sleep-tonight/energy-tomorrow chain can be checked."
        ),
        input_schema={
            "type": "object",
            "properties": {"date": {"type": "string"}},
            "required": ["date"],
            "additionalProperties": False,
        },
        handler=inspect_temporal_context,
    )
)
