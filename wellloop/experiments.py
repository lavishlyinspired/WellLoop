from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from uuid import uuid4

import relate

from . import analytics


def _slug(name: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return value[:30] or "experiment"


def _days_between(conn: relate.Connection, person_id: str, start: str, end: str) -> list[str]:
    rows = conn.execute(
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)
        WHERE d.date >= $start AND d.date <= $end
        RETURN d.id AS id, d.date AS date
        ORDER BY d.dayIndex
        """,
        {"pid": person_id, "start": start, "end": end},
    ).fetchall()
    return [dict(row)["id"] for row in rows]


def create_experiment(conn: relate.Connection, person_id: str, design: dict) -> dict:
    name = (design.get("name") or "").strip()
    hypothesis = (design.get("hypothesis") or "").strip()
    if not name or not hypothesis:
        raise ValueError("name and hypothesis are required")

    start_raw = design.get("startDate")
    if start_raw:
        start = date.fromisoformat(start_raw)
    else:
        row = conn.execute(
            "MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day) RETURN max(d.date) AS d",
            {"pid": person_id},
        ).fetchone()
        if not row or not row["d"]:
            raise ValueError("no days in the graph")
        start = date.fromisoformat(row["d"])

    baseline_days = max(1, int(design.get("baselineDays", 14)))
    intervention_days = max(1, int(design.get("interventionDays", 21)))
    baseline_end = start + timedelta(days=baseline_days - 1)
    intervention_start = baseline_end + timedelta(days=1)
    intervention_end = intervention_start + timedelta(days=intervention_days - 1)

    exp_id = f"exp-{_slug(name)}-{uuid4().hex[:6]}"
    hyp_id = f"hyp-{exp_id}"
    plan_id = f"{exp_id}:plan"
    baseline_id = f"{exp_id}:baseline"
    intervention_id = f"{exp_id}:intervention"
    now = datetime.now().isoformat()

    baseline_day_ids = _days_between(conn, person_id, start.isoformat(), baseline_end.isoformat())
    intervention_day_ids = _days_between(
        conn, person_id, intervention_start.isoformat(), intervention_end.isoformat()
    )
    if not baseline_day_ids or not intervention_day_ids:
        raise ValueError(
            "the selected window has no seeded days; choose a start date inside the demo store"
        )

    status = "not_started"
    today = date.today()
    if start <= today <= baseline_end:
        status = "baseline_in_progress"
    elif intervention_start <= today <= intervention_end:
        status = "intervention_in_progress"
    elif intervention_end < today:
        status = "ready_for_evaluation"

    conn.execute(
        """
        MERGE (h:Hypothesis {id: $id})
        SET h.statement = $statement, h.createdAt = $createdAt, h.status = 'testing'
        """,
        {"id": hyp_id, "statement": hypothesis, "createdAt": now},
    )
    conn.execute(
        """
        MERGE (e:Experiment {id: $id})
        SET e.name = $name, e.status = $status, e.behaviour = $behaviour,
            e.startDate = $startDate, e.endDate = $endDate,
            e.primaryOutcome = $primaryOutcome, e.secondaryOutcome = $secondaryOutcome,
            e.createdAt = $createdAt, e.lockedAt = $lockedAt
        """,
        {
            "id": exp_id,
            "name": name,
            "status": status,
            "behaviour": design.get("behaviour", ""),
            "startDate": start.isoformat(),
            "endDate": intervention_end.isoformat(),
            "primaryOutcome": design.get("primaryOutcome", "sleep_onset_min"),
            "secondaryOutcome": design.get("secondaryOutcome", "energy"),
            "createdAt": now,
            "lockedAt": now,
        },
    )
    conn.execute(
        """
        MATCH (p:Person {id: $pid})
        MATCH (h:Hypothesis {id: $hid})
        MATCH (e:Experiment {id: $eid})
        MERGE (p)-[:HAS_HYPOTHESIS]->(h)
        MERGE (p)-[:HAS_EXPERIMENT]->(e)
        MERGE (e)-[:TESTS]->(h)
        """,
        {"pid": person_id, "hid": hyp_id, "eid": exp_id},
    )
    conn.execute(
        """
        MERGE (a:AnalysisPlan {id: $id})
        SET a.targetBehaviour = $behaviour, a.primaryOutcome = $primaryOutcome,
            a.secondaryOutcome = $secondaryOutcome, a.minN = $minN, a.lockedAt = $lockedAt
        WITH a
        MATCH (e:Experiment {id: $eid})
        MERGE (e)-[:HAS_ANALYSIS_PLAN]->(a)
        """,
        {
            "id": plan_id,
            "behaviour": design.get("behaviour", ""),
            "primaryOutcome": design.get("primaryOutcome", "sleep_onset_min"),
            "secondaryOutcome": design.get("secondaryOutcome", "energy"),
            "minN": int(design.get("minN", 5)),
            "lockedAt": now,
            "eid": exp_id,
        },
    )
    for phase_id, phase_type, phase_start, phase_end, day_ids in (
        (
            baseline_id,
            "baseline",
            start.isoformat(),
            baseline_end.isoformat(),
            baseline_day_ids,
        ),
        (
            intervention_id,
            "intervention",
            intervention_start.isoformat(),
            intervention_end.isoformat(),
            intervention_day_ids,
        ),
    ):
        conn.execute(
            """
            MERGE (p:ExperimentPhase {id: $id})
            SET p.type = $type, p.startDate = $startDate, p.endDate = $endDate
            WITH p
            MATCH (e:Experiment {id: $eid})
            MERGE (e)-[:HAS_PHASE]->(p)
            """,
            {
                "id": phase_id,
                "type": phase_type,
                "startDate": phase_start,
                "endDate": phase_end,
                "eid": exp_id,
            },
        )
        if day_ids:
            conn.execute(
                """
                UNWIND $rows AS row
                MATCH (p:ExperimentPhase {id: $pid})
                MATCH (d:Day {id: row})
                MERGE (p)-[:INCLUDES_DAY]->(d)
                """,
                {"rows": day_ids, "pid": phase_id},
            )

    for confounder in design.get("confounders") or []:
        label = str(confounder).strip()
        if not label:
            continue
        name_value = _slug(label)
        conn.execute(
            """
            MERGE (c:Confounder {name: $name})
            SET c.label = $label, c.kind = 'user'
            """,
            {"name": name_value, "label": label},
        )

    return analytics.experiment_detail(conn, exp_id) or {"id": exp_id, "status": status}


def add_checkin(
    conn: relate.Connection,
    experiment_id: str,
    day_date: str,
    status: str,
    adherence: bool | None = None,
    notes: str = "",
) -> dict:
    if status not in {"done", "skipped", "unknown"}:
        raise ValueError("status must be done, skipped or unknown")
    rows = conn.execute(
        """
        MATCH (e:Experiment {id: $eid})-[:HAS_PHASE]->(:ExperimentPhase)-[:INCLUDES_DAY]->(d:Day {date: $date})
        RETURN d.id AS dayId
        LIMIT 1
        """,
        {"eid": experiment_id, "date": day_date},
    ).fetchall()
    if not rows:
        raise ValueError("that date is not part of the experiment")
    day_id = rows[0]["dayId"]
    checkin_id = f"{experiment_id}:{day_date}"
    conn.execute(
        """
        MERGE (c:CheckIn {id: $id})
        SET c.status = $status, c.adherence = $adherence, c.notes = $notes,
            c.recordedAt = $recordedAt
        WITH c
        MATCH (d:Day {id: $dayId})
        MATCH (e:Experiment {id: $eid})
        MERGE (c)-[:FOR_DAY]->(d)
        MERGE (c)-[:FOR_EXPERIMENT]->(e)
        """,
        {
            "id": checkin_id,
            "status": status,
            "adherence": adherence,
            "notes": notes,
            "recordedAt": datetime.now().isoformat(),
            "dayId": day_id,
            "eid": experiment_id,
        },
    )
    return {"id": checkin_id, "status": status, "date": day_date, "dayId": day_id}
