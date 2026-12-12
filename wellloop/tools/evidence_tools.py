"""Read/compute evidence tools: patterns, baselines, confounders, lineage, quality."""
from __future__ import annotations

from statistics import mean
from typing import Any

from .. import analytics
from . import ToolSpec, connection, fetch_rows, register

METRICS = ["energy", "sleep_onset_min", "sleep_duration_min"]


def _series(store: Any, person_id: str) -> list[dict]:
    return fetch_rows(store, 
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)
        OPTIONAL MATCH (d)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:HAS_MOOD]->(m:MoodEntry)
        RETURN d.date AS date, d.dayIndex AS dayIndex,
               s.onsetMin AS onsetMin, s.durationMin AS durationMin,
               m.energy AS energy
        ORDER BY d.date
        """,
        {"pid": person_id},
    )


def _value(row: dict, metric: str) -> float | None:
    key = {"energy": "energy", "sleep_onset_min": "onsetMin", "sleep_duration_min": "durationMin"}[
        metric
    ]
    value = row.get(key)
    return float(value) if isinstance(value, (int, float)) else None


def compare_baseline(store: Any, person_id: str, args: dict) -> dict:
    metric = str(args.get("metric") or "energy")
    window = int(args.get("window_days") or 28)
    rows = [row for row in _series(store, person_id) if _value(row, metric) is not None]
    if len(rows) < 4:
        return {
            "metric": metric,
            "windowDays": window,
            "recent": {"n": 0},
            "previous": {"n": 0},
            "delta": None,
            "note": "not enough observations to compare a recent period with a baseline",
            "dates": [],
        }

    half = max(2, min(window // 2, len(rows) // 2))
    recent_rows = rows[-half:]
    previous_rows = rows[-2 * half : -half] or rows[:half]
    recent = [value for row in recent_rows if (value := _value(row, metric)) is not None]
    previous = [value for row in previous_rows if (value := _value(row, metric)) is not None]
    delta = round(mean(recent) - mean(previous), 2) if recent and previous else None
    return {
        "metric": metric,
        "windowDays": window,
        "unit": {"energy": "0-10", "sleep_onset_min": "minutes after 22:00", "sleep_duration_min": "minutes"}[
            metric
        ],
        "recent": {"n": len(recent), "mean": round(mean(recent), 2) if recent else None},
        "previous": {"n": len(previous), "mean": round(mean(previous), 2) if previous else None},
        "delta": delta,
        "recentDates": [row["date"] for row in recent_rows][-6:],
        "previousDates": [row["date"] for row in previous_rows][-6:],
        "note": "a difference between two periods is an observation, not a cause",
    }


def discover_patterns(store: Any, person_id: str, args: dict) -> dict:
    window = int(args.get("window_days") or 90)
    result = analytics.association(connection(store), person_id, window_days=window)
    return {
        "claimType": result.get("claimType"),
        "windowDays": result.get("windowDays", window),
        "n": result.get("n"),
        "deltaOnsetMin": result.get("deltaOnsetMin"),
        "ciOnset": result.get("ciOnset"),
        "deltaEnergy": result.get("deltaEnergy"),
        "ciEnergy": result.get("ciEnergy"),
        "summary": result.get("summary"),
        "dates": (result.get("dates") or [])[:6],
    }


def inspect_confounders(store: Any, person_id: str, args: dict) -> dict:
    experiment_id = args.get("experiment_id")
    if experiment_id:
        phases = fetch_rows(store, 
            """
            MATCH (e:Experiment {id: $eid})-[:HAS_PHASE]->(p:ExperimentPhase)
            OPTIONAL MATCH (p)<-[:AFFECTS]-(c:Confounder)
            RETURN p.type AS phase, c.name AS name, c.label AS label
            ORDER BY p.type, c.name
            """,
            {"eid": experiment_id},
        )
        grouped: dict[str, list[str]] = {}
        for row in phases:
            if row.get("label") or row.get("name"):
                grouped.setdefault(row["phase"] or "unknown", []).append(
                    row.get("label") or row.get("name")
                )
        return {"experiment": experiment_id, "byPhase": grouped}

    tag_rows = fetch_rows(store,
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)<-[:OCCURS_ON]-(c:Confounder)
        RETURN c.name AS name, c.label AS label, count(d) AS days,
               collect(d.date)[0..4] AS sampleDates
        ORDER BY days DESC
        """,
        {"pid": person_id},
    )
    return {
        "confounders": [
            {
                "name": row["name"],
                "label": row.get("label") or row.get("name"),
                "days": row["days"],
                "sampleDates": row.get("sampleDates") or [],
            }
            for row in tag_rows
        ]
    }


def trace_evidence(store: Any, person_id: str, args: dict) -> dict:
    insight_id = args.get("insight_id")
    if insight_id:
        path = analytics.evidence_path(connection(store), insight_id)
        return {"insight": insight_id, "found": bool(path), "path": path}

    insight_rows = fetch_rows(store,
        """
        MATCH (p:Person {id: $pid})-[:HAS_INSIGHT]->(i:Insight)
        OPTIONAL MATCH (i)-[:SUPPORTED_BY]->(w:EvidenceWindow)
        RETURN i.id AS id, i.title AS title, i.kind AS kind,
               w.id AS windowId, w.startDate AS startDate, w.endDate AS endDate,
               w.sampleSize AS sampleSize
        ORDER BY i.id
        """,
        {"pid": person_id},
    )
    return {
        "insights": [
            {
                "id": row["id"],
                "title": row.get("title"),
                "kind": row.get("kind"),
                "window": {
                    "id": row.get("windowId"),
                    "startDate": row.get("startDate"),
                    "endDate": row.get("endDate"),
                    "sampleSize": row.get("sampleSize"),
                },
            }
            for row in insight_rows
        ]
    }


def assess_evidence(store: Any, person_id: str, args: dict) -> dict:
    sample = int(args.get("sample_size") or 0)
    missing = int(args.get("missing") or 0)
    window = int(args.get("window_days") or 30)
    notes: list[str] = []
    if sample < 5:
        level = "insufficient"
        notes.append("fewer than 5 observations; no conclusion is defensible")
    elif sample < 10:
        level = "thin"
        notes.append("5-9 observations; treat any difference as a hint")
    else:
        level = "usable"
        notes.append(f"{sample} observations available in the window")
    if missing:
        notes.append(f"{missing} expected observations are missing and are not zeroes")
    if window > 120:
        notes.append("a long window mixes seasons and life changes")
    return {
        "level": level,
        "sampleSize": sample,
        "missing": missing,
        "windowDays": window,
        "notes": notes,
        "rules": {
            "association": "reported as an association, never as a cause",
            "missing": "missing data is excluded, not treated as zero",
        },
    }


register(
    ToolSpec(
        name="compare_baseline",
        version="1.0.0",
        access="read",
        description=(
            "Compare the most recent observations of one metric with the previous "
            "period of the same length, returning both means, n and the dates used."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "metric": {"type": "string", "enum": METRICS},
                "window_days": {"type": "integer", "minimum": 4, "maximum": 180},
            },
            "additionalProperties": False,
        },
        handler=compare_baseline,
    )
)

register(
    ToolSpec(
        name="discover_patterns",
        version="1.0.0",
        access="read",
        description=(
            "Deterministic caffeine-vs-sleep association with bootstrap intervals, "
            "sample sizes and the summary already used by the Evidence page."
        ),
        input_schema={
            "type": "object",
            "properties": {"window_days": {"type": "integer", "minimum": 7, "maximum": 180}},
            "additionalProperties": False,
        },
        handler=discover_patterns,
    )
)

register(
    ToolSpec(
        name="inspect_confounders",
        version="1.0.0",
        access="read",
        description=(
            "Confounders that occur on days, or the confounders attached to each phase "
            "of one experiment."
        ),
        input_schema={
            "type": "object",
            "properties": {"experiment_id": {"type": "string"}},
            "additionalProperties": False,
        },
        handler=inspect_confounders,
    )
)

register(
    ToolSpec(
        name="trace_evidence",
        version="1.0.0",
        access="read",
        description=(
            "Evidence lineage: the insights in the graph with their windows, or the "
            "day-by-day path for one insight."
        ),
        input_schema={
            "type": "object",
            "properties": {"insight_id": {"type": "string"}},
            "additionalProperties": False,
        },
        handler=trace_evidence,
    )
)

register(
    ToolSpec(
        name="assess_evidence",
        version="1.0.0",
        access="read",
        description=(
            "Turn sample size, missingness and window length into a usable/thin/"
            "insufficient verdict with notes."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "sample_size": {"type": "integer", "minimum": 0},
                "missing": {"type": "integer", "minimum": 0},
                "window_days": {"type": "integer", "minimum": 1, "maximum": 365},
            },
            "additionalProperties": False,
        },
        handler=assess_evidence,
    )
)
