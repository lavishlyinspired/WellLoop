from __future__ import annotations

import random
import statistics
import time
from collections import Counter
from datetime import datetime
from typing import Any

import relate

from .text_embed import embed_text


def _rows(conn: relate.Connection, query: str, params: dict | None = None) -> list[dict]:
    return [dict(row) for row in conn.execute(query, params or {}).fetchall()]


def _mean(values: list[float]) -> float | None:
    return statistics.fmean(values) if values else None


def _bootstrap_diff(
    a: list[float], b: list[float], iterations: int = 2000, seed: int = 7
) -> tuple[float | None, float | None]:
    """Percentile bootstrap for mean(b) - mean(a)."""
    if len(a) < 2 or len(b) < 2:
        return None, None
    rng = random.Random(seed)
    diffs: list[float] = []
    for _ in range(iterations):
        sample_a = [a[rng.randrange(len(a))] for _ in range(len(a))]
        sample_b = [b[rng.randrange(len(b))] for _ in range(len(b))]
        diffs.append(statistics.fmean(sample_b) - statistics.fmean(sample_a))
    diffs.sort()
    low = diffs[int(0.025 * len(diffs))]
    high = diffs[max(0, int(0.975 * len(diffs)) - 1)]
    return low, high


def _latest_day(conn: relate.Connection, person_id: str) -> str | None:
    row = _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)
        RETURN d.date AS date
        ORDER BY d.dayIndex DESC
        LIMIT 1
        """,
        {"pid": person_id},
    )
    return row[0]["date"] if row else None


def daily_context(
    conn: relate.Connection, person_id: str, day_date: str | None = None
) -> dict | None:
    day_date = day_date or _latest_day(conn, person_id)
    if not day_date:
        return None

    rows = _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day {date: $date})
        OPTIONAL MATCH (d)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:HAS_MOOD]->(m:MoodEntry)
        OPTIONAL MATCH (d)-[:HAS_HABIT]->(h:HabitEvent)
        OPTIONAL MATCH (d)-[:HAS_ACTIVITY]->(a:ActivitySession)
        RETURN d.id AS id, d.date AS date, d.dayIndex AS dayIndex, d.weekday AS weekday,
               s.onsetTime AS sleepOnset, s.onsetMin AS onsetMin,
               s.durationMin AS sleepDuration, s.quality AS sleepQuality,
               m.energy AS energy, m.stress AS stress, m.mood AS mood,
               m.lateEntry AS lateEntry,
               collect(DISTINCT h.label) AS habits,
               collect(DISTINCT a.type) AS activities
        """,
        {"pid": person_id, "date": day_date},
    )
    if not rows:
        return None
    row = rows[0]
    day_id = row["id"]
    coverage = _rows(
        conn,
        "MATCH (w:CoverageWindow)-[:COVERS]->(d:Day {id: $id}) RETURN w.metric AS metric, w.state AS state",
        {"id": day_id},
    )
    confounders = _rows(
        conn,
        "MATCH (c:Confounder)-[:OCCURS_ON]->(d:Day {id: $id}) RETURN c.name AS name, c.label AS label",
        {"id": day_id},
    )
    checkins = _rows(
        conn,
        """
        MATCH (c:CheckIn)-[:FOR_DAY]->(d:Day {id: $id})
        OPTIONAL MATCH (c)-[:FOR_EXPERIMENT]->(e:Experiment)
        RETURN c.status AS status, c.adherence AS adherence, e.name AS experiment
        """,
        {"id": day_id},
    )
    row["habits"] = [h for h in row.get("habits", []) if h]
    row["activities"] = [a for a in row.get("activities", []) if a]
    row["coverage"] = coverage
    row["confounders"] = confounders
    row["checkins"] = checkins
    return row


def journal(conn: relate.Connection, person_id: str, limit: int = 60) -> dict:
    """A chronological feed of Day nodes with their connected context."""
    max_row = _rows(
        conn,
        "MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day) RETURN max(d.dayIndex) AS maxIndex",
        {"pid": person_id},
    )
    max_index = max_row[0]["maxIndex"] if max_row and max_row[0]["maxIndex"] is not None else 0
    min_index = max(0, max_index - max(0, limit) + 1)
    rows = _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)
        WHERE d.dayIndex >= $minIndex
        OPTIONAL MATCH (d)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:HAS_MOOD]->(m:MoodEntry)
        RETURN d.id AS id, d.date AS date, d.dayIndex AS dayIndex, d.weekday AS weekday,
               d.phase AS phase,
               s.onsetTime AS sleepOnset, s.durationMin AS sleepDuration,
               s.quality AS sleepQuality,
               m.energy AS energy, m.stress AS stress, m.mood AS mood,
               m.notes AS moodNotes
        ORDER BY d.dayIndex DESC
        """,
        {"pid": person_id, "minIndex": min_index},
    )
    by_id = {row["id"]: row for row in rows}
    for row in rows:
        row["habits"] = []
        row["activities"] = []
        row["checkins"] = []
        row["confounders"] = []

    habits = _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)-[:HAS_HABIT]->(h:HabitEvent)
        WHERE d.dayIndex >= $minIndex
        RETURN d.id AS id, h.label AS label, h.type AS type, h.time AS time, h.value AS value
        ORDER BY d.dayIndex
        """,
        {"pid": person_id, "minIndex": min_index},
    )
    activities = _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)-[:HAS_ACTIVITY]->(a:ActivitySession)
        WHERE d.dayIndex >= $minIndex
        RETURN d.id AS id, a.type AS type, a.durationMin AS durationMin
        ORDER BY d.dayIndex
        """,
        {"pid": person_id, "minIndex": min_index},
    )
    checkins = _rows(
        conn,
        """
        MATCH (c:CheckIn)-[:FOR_DAY]->(d:Day)
        WHERE d.dayIndex >= $minIndex
        RETURN d.id AS id, c.status AS status, c.notes AS notes
        ORDER BY d.dayIndex
        """,
        {"minIndex": min_index},
    )
    confounders = _rows(
        conn,
        """
        MATCH (cf:Confounder)-[:OCCURS_ON]->(d:Day)
        WHERE d.dayIndex >= $minIndex
        RETURN d.id AS id, cf.label AS label, cf.name AS name
        ORDER BY d.dayIndex
        """,
        {"minIndex": min_index},
    )

    for row in habits:
        entry = by_id.get(row["id"])
        if entry is not None:
            entry["habits"].append(row)
    for row in activities:
        entry = by_id.get(row["id"])
        if entry is not None:
            entry["activities"].append(row)
    for row in checkins:
        entry = by_id.get(row["id"])
        if entry is not None:
            entry["checkins"].append(row)
    for row in confounders:
        entry = by_id.get(row["id"])
        if entry is not None:
            entry["confounders"].append(row)

    return {
        "person": person_id,
        "count": len(rows),
        "window": {"from": rows[-1]["date"] if rows else None, "to": rows[0]["date"] if rows else None},
        "days": rows,
    }


def pattern_rows(
    conn: relate.Connection, person_id: str, window_days: int = 90
) -> list[dict]:
    max_row = _rows(
        conn,
        "MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day) RETURN max(d.dayIndex) AS maxIndex",
        {"pid": person_id},
    )
    max_index = max_row[0]["maxIndex"] if max_row and max_row[0]["maxIndex"] is not None else 0
    min_index = max(0, max_index - window_days + 1)
    return _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)
        WHERE d.dayIndex >= $minIndex
        OPTIONAL MATCH (d)-[:HAS_HABIT]->(h:HabitEvent {type: 'afternoon_caffeine'})
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(next:Day)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (next)-[:HAS_MOOD]->(m:MoodEntry)
        RETURN d.id AS dayId, d.date AS date, d.dayIndex AS dayIndex,
               CASE WHEN h IS NULL THEN false ELSE true END AS caffeine,
               s.onsetMin AS onsetMin, s.onsetTime AS onsetTime,
               m.energy AS energy, next.date AS outcomeDate
        ORDER BY d.dayIndex
        """,
        {"pid": person_id, "minIndex": min_index},
    )


def association(
    conn: relate.Connection, person_id: str, window_days: int = 90
) -> dict[str, Any]:
    rows = pattern_rows(conn, person_id, window_days)
    caffeine_rows = [r for r in rows if r["caffeine"]]
    no_rows = [r for r in rows if not r["caffeine"]]

    caf_onset = [r["onsetMin"] for r in caffeine_rows if r["onsetMin"] is not None]
    no_onset = [r["onsetMin"] for r in no_rows if r["onsetMin"] is not None]
    caf_energy = [r["energy"] for r in caffeine_rows if r["energy"] is not None]
    no_energy = [r["energy"] for r in no_rows if r["energy"] is not None]

    mean_caf_onset = _mean(caf_onset)
    mean_no_onset = _mean(no_onset)
    mean_caf_energy = _mean(caf_energy)
    mean_no_energy = _mean(no_energy)

    delta_onset = (
        mean_caf_onset - mean_no_onset
        if mean_caf_onset is not None and mean_no_onset is not None
        else None
    )
    delta_energy = (
        mean_caf_energy - mean_no_energy
        if mean_caf_energy is not None and mean_no_energy is not None
        else None
    )
    ci_onset = _bootstrap_diff(no_onset, caf_onset)
    ci_energy = _bootstrap_diff(no_energy, caf_energy)

    dates = [r["date"] for r in rows if r["date"]]
    missing = sum(
        1 for r in rows if r["onsetMin"] is None or r["energy"] is None
    )
    enough = len(caf_onset) >= 5 and len(no_onset) >= 5

    if enough and delta_onset is not None:
        direction = "later" if delta_onset > 0.5 else "earlier" if delta_onset < -0.5 else "about the same"
        energy_direction = (
            "lower" if delta_energy is not None and delta_energy < -0.05
            else "higher" if delta_energy is not None and delta_energy > 0.05
            else "about the same"
        )
        energy_phrase = ""
        if delta_energy is not None:
            if delta_energy < -0.05:
                energy_phrase = (
                    f" and felt slightly less energetic the next day "
                    f"({abs(delta_energy):.1f} points lower)"
                )
            elif delta_energy > 0.05:
                energy_phrase = (
                    f" and felt slightly more energetic the next day "
                    f"({abs(delta_energy):.1f} points higher)"
                )
            else:
                energy_phrase = " and your next-day energy was about the same"
        if direction == "about the same":
            sleep_phrase = "you fell asleep at about the same time on average"
        else:
            sleep_phrase = (
                f"you fell asleep {abs(delta_onset):.0f} minutes {direction} on average"
            )
        summary = (
            f"On days when you had caffeine in the afternoon, {sleep_phrase}{energy_phrase}. "
            "This suggests afternoon caffeine may affect your sleep, but it doesn't "
            "prove caffeine was the cause."
        )
        claim_type = "association"
    else:
        summary = (
            "There are not enough complete days with and without afternoon caffeine to "
            "compare them honestly. WellLoop will not turn a small sample into an insight."
        )
        claim_type = "insufficient_data"

    limitations = [
        "Observational comparison, not a controlled experiment.",
        "Travel, illness, late exercise and stress can affect sleep and energy.",
        "Missing days are excluded, not scored as zero.",
    ]
    if enough:
        limitations.append(
            f"{missing} of {len(rows)} days in the window were incomplete for this comparison."
        )

    return {
        "claimType": claim_type,
        "summary": summary,
        "window": {
            "startDate": min(dates) if dates else None,
            "endDate": max(dates) if dates else None,
            "windowDays": window_days,
            "nDays": len(rows),
        },
        "n": {
            "caffeineDays": len(caffeine_rows),
            "noCaffeineDays": len(no_rows),
            "onsetCaffeine": len(caf_onset),
            "onsetNoCaffeine": len(no_onset),
            "energyCaffeine": len(caf_energy),
            "energyNoCaffeine": len(no_energy),
        },
        "means": {
            "onsetCaffeine": mean_caf_onset,
            "onsetNoCaffeine": mean_no_onset,
            "energyCaffeine": mean_caf_energy,
            "energyNoCaffeine": mean_no_energy,
        },
        "deltaOnsetMin": delta_onset,
        "ciOnset": {"low": ci_onset[0], "high": ci_onset[1]},
        "deltaEnergy": delta_energy,
        "ciEnergy": {"low": ci_energy[0], "high": ci_energy[1]},
        "missing": missing,
        "limitations": limitations,
        "evidence": rows,
    }


def persist_association_insight(
    conn: relate.Connection,
    person_id: str,
    window_days: int = 90,
    insight_id: str = "insight-caffeine-sleep-energy",
    evidence_id: str = "ev-caffeine-60d",
    created_at: str | None = None,
) -> dict[str, Any]:
    result = association(conn, person_id, window_days)
    created = created_at or datetime.now().isoformat()
    conn.execute(
        """
        MERGE (i:Insight {id: $id})
        SET i.type = 'association', i.claimType = $claimType, i.summary = $summary,
            i.createdAt = $createdAt, i.windowDays = $windowDays
        """,
        {
            "id": insight_id,
            "claimType": result["claimType"],
            "summary": result["summary"],
            "createdAt": created,
            "windowDays": window_days,
        },
    )
    conn.execute(
        """
        MERGE (w:EvidenceWindow {id: $id})
        SET w.startDate = $startDate, w.endDate = $endDate, w.sampleSize = $sampleSize,
            w.nCaffeine = $nCaffeine, w.nNoCaffeine = $nNoCaffeine,
            w.deltaOnsetMin = $deltaOnsetMin, w.deltaEnergy = $deltaEnergy,
            w.ciLow = $ciLow, w.ciHigh = $ciHigh, w.missing = $missing, w.kind = 'association'
        """,
        {
            "id": evidence_id,
            "startDate": result["window"]["startDate"],
            "endDate": result["window"]["endDate"],
            "sampleSize": result["n"]["onsetCaffeine"] + result["n"]["onsetNoCaffeine"],
            "nCaffeine": result["n"]["caffeineDays"],
            "nNoCaffeine": result["n"]["noCaffeineDays"],
            "deltaOnsetMin": result["deltaOnsetMin"],
            "deltaEnergy": result["deltaEnergy"],
            "ciLow": result["ciOnset"]["low"],
            "ciHigh": result["ciOnset"]["high"],
            "missing": result["missing"],
        },
    )
    conn.execute(
        """
        MATCH (p:Person {id: $pid})
        MATCH (i:Insight {id: $iid})
        MERGE (p)-[:HAS_INSIGHT]->(i)
        """,
        {"pid": person_id, "iid": insight_id},
    )
    conn.execute(
        """
        MATCH (i:Insight {id: $iid})
        MATCH (h:Hypothesis {id: 'hyp-caffeine-afternoon'})
        MERGE (i)-[:GENERATED_FROM]->(h)
        """,
        {"iid": insight_id},
    )
    conn.execute(
        """
        MATCH (i:Insight {id: $iid})
        MATCH (w:EvidenceWindow {id: $wid})
        MERGE (i)-[:SUPPORTED_BY]->(w)
        """,
        {"iid": insight_id, "wid": evidence_id},
    )
    days = [{"dayId": row["dayId"]} for row in result["evidence"] if row.get("dayId")]
    if days:
        conn.execute(
            """
            UNWIND $rows AS row
            MATCH (w:EvidenceWindow {id: $wid})
            MATCH (d:Day {id: row.dayId})
            MERGE (w)-[:CONTAINS]->(d)
            """,
            {"rows": days, "wid": evidence_id},
        )
    return result


def phase_stats(conn: relate.Connection, experiment_id: str) -> dict[str, dict]:
    rows = _rows(
        conn,
        """
        MATCH (e:Experiment {id: $eid})-[:HAS_PHASE]->(p:ExperimentPhase)
        OPTIONAL MATCH (p)-[:INCLUDES_DAY]->(d:Day)
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_MOOD]->(m:MoodEntry)
        OPTIONAL MATCH (c:CheckIn)-[:FOR_DAY]->(d)
        OPTIONAL MATCH (c)-[:FOR_EXPERIMENT]->(e)
        OPTIONAL MATCH (cf:Confounder)-[:OCCURS_ON]->(d)
        RETURN p.type AS phase, p.startDate AS startDate, p.endDate AS endDate,
               d.id AS dayId, d.date AS date, d.dayIndex AS dayIndex,
               s.onsetMin AS onsetMin, s.onsetTime AS onsetTime, m.energy AS energy,
               c.status AS checkIn, c.adherence AS adherence,
               collect(DISTINCT cf.name) AS confounders
        ORDER BY d.dayIndex
        """,
        {"eid": experiment_id},
    )

    phases: dict[str, dict] = {}
    for row in rows:
        phase = row["phase"]
        state = phases.setdefault(
            phase,
            {
                "phase": phase,
                "startDate": row["startDate"],
                "endDate": row["endDate"],
                "days": {},
            },
        )
        day_id = row["dayId"]
        if not day_id:
            continue
        day = state["days"].setdefault(
            day_id,
            {
                "dayId": day_id,
                "date": row["date"],
                "dayIndex": row["dayIndex"],
                "onsetMin": None,
                "onsetTime": None,
                "energy": None,
                "checkIn": None,
                "confounders": set(),
            },
        )
        if row["onsetMin"] is not None:
            day["onsetMin"] = row["onsetMin"]
            day["onsetTime"] = row["onsetTime"]
        if row["energy"] is not None:
            day["energy"] = row["energy"]
        if row["checkIn"] is not None:
            day["checkIn"] = row["checkIn"]
        for name in row.get("confounders") or []:
            if name:
                day["confounders"].add(name)

    out: dict[str, dict] = {}
    for phase, state in phases.items():
        days = sorted(state["days"].values(), key=lambda d: d["dayIndex"] or 0)
        onset = [d["onsetMin"] for d in days if d["onsetMin"] is not None]
        energy = [d["energy"] for d in days if d["energy"] is not None]
        statuses = Counter(d["checkIn"] for d in days if d["checkIn"])
        confounders = sorted({name for d in days for name in d["confounders"]})
        missing = sum(1 for d in days if d["onsetMin"] is None or d["energy"] is None)
        out[phase] = {
            "phase": phase,
            "startDate": state["startDate"],
            "endDate": state["endDate"],
            "dayCount": len(days),
            "n": len(onset),
            "nEnergy": len(energy),
            "meanOnset": _mean(onset),
            "meanEnergy": _mean(energy),
            "onset": onset,
            "energy": energy,
            "adherence": {
                "done": statuses.get("done", 0),
                "skipped": statuses.get("skipped", 0),
                "unknown": statuses.get("unknown", 0),
            },
            "missingDays": missing,
            "confounders": confounders,
            "days": days,
        }
    return out


def evaluate_experiment(
    conn: relate.Connection,
    experiment_id: str,
    persist: bool = True,
    evaluated_at: str | None = None,
) -> dict[str, Any]:
    stats = phase_stats(conn, experiment_id)
    baseline = stats.get("baseline")
    intervention = stats.get("intervention")
    if not baseline or not intervention:
        raise ValueError(f"Experiment {experiment_id} needs baseline and intervention phases")

    plan = _rows(
        conn,
        "MATCH (e:Experiment {id: $eid})-[:HAS_ANALYSIS_PLAN]->(a:AnalysisPlan) RETURN a.minN AS minN",
        {"eid": experiment_id},
    )
    min_n = plan[0]["minN"] if plan and plan[0]["minN"] is not None else 5

    base_onset = baseline["onset"]
    int_onset = intervention["onset"]
    base_energy = baseline["energy"]
    int_energy = intervention["energy"]

    delta_onset = (
        _mean(int_onset) - _mean(base_onset)
        if _mean(int_onset) is not None and _mean(base_onset) is not None
        else None
    )
    delta_energy = (
        _mean(int_energy) - _mean(base_energy)
        if _mean(int_energy) is not None and _mean(base_energy) is not None
        else None
    )
    ci_onset = _bootstrap_diff(base_onset, int_onset)
    ci_energy = _bootstrap_diff(base_energy, int_energy)

    adherence = intervention["adherence"]
    adherent_total = adherence["done"] + adherence["skipped"]
    adherence_rate = adherence["done"] / adherent_total if adherent_total else 0.0
    confounders = intervention["confounders"]

    reasons: list[str] = []
    if len(base_onset) < min_n:
        reasons.append(f"baseline has {len(base_onset)} complete sleep nights, fewer than {min_n}")
    if len(int_onset) < min_n:
        reasons.append(f"intervention has {len(int_onset)} complete sleep nights, fewer than {min_n}")
    if adherence_rate < 0.6:
        reasons.append(f"adherence was {adherence_rate:.0%}, below the 60% threshold")

    onset_signal = (
        ci_onset[0] is not None
        and ci_onset[1] is not None
        and (ci_onset[0] > 0 or ci_onset[1] < 0)
    )
    energy_signal = (
        ci_energy[0] is not None
        and ci_energy[1] is not None
        and (ci_energy[0] > 0 or ci_energy[1] < 0)
    )
    if reasons:
        status = "inconclusive"
    elif onset_signal or energy_signal:
        status = "evaluated"
    else:
        status = "inconclusive"
        reasons.append("the likely range includes no change")

    if status == "evaluated" and delta_onset is not None:
        direction = "earlier" if delta_onset < 0 else "later"
        summary = (
            f"Sleep onset moved {abs(delta_onset):.0f} minutes {direction} during the intervention "
            f"(from {baseline['meanOnset']:.0f} minutes after 10 PM to "
            f"{intervention['meanOnset']:.0f}; likely range {ci_onset[0]:.0f} to {ci_onset[1]:.0f}). "
            f"Next-day energy changed by {delta_energy:+.1f} points. Adherence was {adherence_rate:.0%}."
        )
        if confounders:
            summary += f" Confounders in the intervention window: {', '.join(confounders)}."
    else:
        summary = "No conclusion: " + "; ".join(reasons) + "."

    result = {
        "experimentId": experiment_id,
        "status": status,
        "summary": summary,
        "baseline": baseline,
        "intervention": intervention,
        "deltaOnsetMin": delta_onset,
        "ciOnset": {"low": ci_onset[0], "high": ci_onset[1]},
        "deltaEnergy": delta_energy,
        "ciEnergy": {"low": ci_energy[0], "high": ci_energy[1]},
        "adherenceRate": adherence_rate,
        "confounders": confounders,
        "reasons": reasons,
        "minN": min_n,
    }

    if persist:
        _persist_result(conn, experiment_id, result, evaluated_at)
    return result


def _persist_result(
    conn: relate.Connection,
    experiment_id: str,
    result: dict,
    evaluated_at: str | None = None,
) -> None:
    result_id = f"result:{experiment_id}"
    created = evaluated_at or datetime.now().isoformat()
    conn.execute(
        """
        MERGE (r:ExperimentResult {id: $id})
        SET r.status = $status, r.summary = $summary, r.evaluatedAt = $evaluatedAt,
            r.nBaseline = $nBaseline, r.nIntervention = $nIntervention,
            r.meanOnsetBaseline = $meanOnsetBaseline, r.meanOnsetIntervention = $meanOnsetIntervention,
            r.deltaOnsetMin = $deltaOnsetMin, r.ciLow = $ciLow, r.ciHigh = $ciHigh,
            r.deltaEnergy = $deltaEnergy, r.ciEnergyLow = $ciEnergyLow, r.ciEnergyHigh = $ciEnergyHigh,
            r.adherenceRate = $adherenceRate, r.confounders = $confounders,
            r.reasons = $reasons, r.minN = $minN
        """,
        {
            "id": result_id,
            "status": result["status"],
            "summary": result["summary"],
            "evaluatedAt": created,
            "nBaseline": result["baseline"]["n"],
            "nIntervention": result["intervention"]["n"],
            "meanOnsetBaseline": result["baseline"]["meanOnset"],
            "meanOnsetIntervention": result["intervention"]["meanOnset"],
            "deltaOnsetMin": result["deltaOnsetMin"],
            "ciLow": result["ciOnset"]["low"],
            "ciHigh": result["ciOnset"]["high"],
            "deltaEnergy": result["deltaEnergy"],
            "ciEnergyLow": result["ciEnergy"]["low"],
            "ciEnergyHigh": result["ciEnergy"]["high"],
            "adherenceRate": result["adherenceRate"],
            "confounders": result["confounders"],
            "reasons": result["reasons"],
            "minN": result["minN"],
        },
    )
    conn.execute(
        """
        MATCH (e:Experiment {id: $eid})
        MATCH (r:ExperimentResult {id: $rid})
        MERGE (e)-[:HAS_RESULT]->(r)
        WITH e, r
        MATCH (e)-[:HAS_ANALYSIS_PLAN]->(a:AnalysisPlan)
        MERGE (r)-[:EVALUATES]->(a)
        """,
        {"eid": experiment_id, "rid": result_id},
    )

    for phase_name in ("baseline", "intervention"):
        phase = result[phase_name]
        wid = f"ev:{experiment_id}:{phase_name}"
        conn.execute(
            """
            MERGE (w:EvidenceWindow {id: $id})
            SET w.startDate = $startDate, w.endDate = $endDate, w.sampleSize = $sampleSize,
                w.phase = $phase, w.kind = 'experiment', w.missingDays = $missingDays
            """,
            {
                "id": wid,
                "startDate": phase["startDate"],
                "endDate": phase["endDate"],
                "sampleSize": phase["n"],
                "phase": phase_name,
                "missingDays": phase["missingDays"],
            },
        )
        conn.execute(
            """
            MATCH (r:ExperimentResult {id: $rid})
            MATCH (w:EvidenceWindow {id: $wid})
            MERGE (r)-[:DERIVED_FROM]->(w)
            """,
            {"rid": result_id, "wid": wid},
        )
        days = [{"dayId": d["dayId"]} for d in phase["days"]]
        if days:
            conn.execute(
                """
                UNWIND $rows AS row
                MATCH (w:EvidenceWindow {id: $wid})
                MATCH (d:Day {id: row.dayId})
                MERGE (w)-[:CONTAINS]->(d)
                """,
                {"rows": days, "wid": wid},
            )

    insight_id = f"insight:{experiment_id}"
    conn.execute(
        """
        MERGE (i:Insight {id: $id})
        SET i.type = 'experiment_result', i.claimType = 'experiment_result',
            i.summary = $summary, i.createdAt = $createdAt, i.status = $status
        """,
        {
            "id": insight_id,
            "summary": result["summary"],
            "createdAt": created,
            "status": result["status"],
        },
    )
    conn.execute(
        """
        MATCH (e:Experiment {id: $eid})
        MATCH (i:Insight {id: $iid})
        MATCH (r:ExperimentResult {id: $rid})
        MERGE (i)-[:RELATES_TO]->(r)
        WITH e, i
        MATCH (p:Person)-[:HAS_EXPERIMENT]->(e)
        MERGE (p)-[:HAS_INSIGHT]->(i)
        """,
        {"eid": experiment_id, "iid": insight_id, "rid": result_id},
    )
    conn.execute(
        """
        MATCH (i:Insight {id: $iid})
        MATCH (e:Experiment {id: $eid})-[:TESTS]->(h:Hypothesis)
        MERGE (i)-[:GENERATED_FROM]->(h)
        """,
        {"iid": insight_id, "eid": experiment_id},
    )
    conn.execute(
        """
        MATCH (i:Insight {id: $iid})
        MATCH (r:ExperimentResult {id: $rid})-[:DERIVED_FROM]->(w:EvidenceWindow)
        MERGE (i)-[:SUPPORTED_BY]->(w)
        """,
        {"iid": insight_id, "rid": result_id},
    )


def what_to_test_next(conn: relate.Connection, person_id: str) -> list[dict]:
    rows = _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_HYPOTHESIS]->(h:Hypothesis)
        WHERE NOT EXISTS { MATCH (:Experiment)-[:TESTS]->(h) }
        OPTIONAL MATCH (h)<-[:GENERATED_FROM]-(i:Insight)
        RETURN h.id AS id, h.statement AS statement, h.status AS status,
               h.createdAt AS createdAt, i.summary AS insight
        """,
        {"pid": person_id},
    )
    late_screen = _rows(
        conn,
        """
        MATCH (:Day)-[:HAS_HABIT]->(h:HabitEvent {type: 'late_screen'})
        RETURN count(*) AS n
        """,
    )
    late_screen_n = late_screen[0]["n"] if late_screen else 0
    out = []
    for row in rows:
        score = 0
        reasons = []
        if row["insight"]:
            score += 2
            reasons.append("an existing insight points at it")
        if "screen" in (row["statement"] or "").lower() and late_screen_n:
            score += 1
            reasons.append(f"you logged {late_screen_n} late-screen nights")
        if row["status"] == "untested":
            score += 1
            reasons.append("it has never been tested")
        out.append(
            {
                **row,
                "score": score,
                "reasons": reasons,
                "relatedHabitCount": late_screen_n if "screen" in (row["statement"] or "").lower() else 0,
            }
        )
    out.sort(key=lambda r: (-r["score"], r["statement"] or ""))
    return out


def _design_for(statement: str) -> dict:
    """A small, honest default design derived from the hypothesis wording."""
    lowered = (statement or "").lower()
    if "screen" in lowered:
        behaviour = "No screens after 22:00"
    elif "walk" in lowered:
        behaviour = "Walk for 20-40 minutes after 19:00"
    elif "caffeine" in lowered:
        behaviour = "No caffeine after 14:00"
    else:
        behaviour = statement
    return {
        "baselineDays": 7,
        "interventionDays": 14,
        "behaviour": behaviour,
        "primaryOutcome": "sleep_onset_min",
        "secondaryOutcome": "energy",
    }


def experiment_plan(conn: relate.Connection, person_id: str) -> dict:
    """Compare what has already been tested with what is still open.

    This is the experiment-level counterpart to ``what_to_test_next``: it keeps
    the tested hypotheses (and their stored results) next to the untested ones,
    so a recommendation can say *why* it is next rather than only *what* it is.
    """
    rows = _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_HYPOTHESIS]->(h:Hypothesis)
        OPTIONAL MATCH (e:Experiment)-[:TESTS]->(h)
        OPTIONAL MATCH (e)-[:HAS_RESULT]->(r:ExperimentResult)
        RETURN h.id AS hypothesisId, h.statement AS statement,
               h.status AS hypothesisStatus, h.createdAt AS createdAt,
               e.id AS experimentId, e.name AS experimentName,
               e.status AS experimentStatus, r.status AS resultStatus,
               r.deltaOnsetMin AS deltaOnsetMin, r.deltaEnergy AS deltaEnergy,
               r.ciLow AS ciLow, r.ciHigh AS ciHigh,
               r.adherenceRate AS adherenceRate
        ORDER BY h.createdAt
        """,
        {"pid": person_id},
    )

    hypotheses: dict[str, dict] = {}
    for row in rows:
        item = hypotheses.setdefault(
            row["hypothesisId"],
            {
                "hypothesisId": row["hypothesisId"],
                "statement": row["statement"],
                "hypothesisStatus": row["hypothesisStatus"],
                "createdAt": row["createdAt"],
                "experiments": [],
            },
        )
        if not row["experimentId"]:
            continue
        if any(exp["id"] == row["experimentId"] for exp in item["experiments"]):
            continue
        item["experiments"].append(
            {
                "id": row["experimentId"],
                "name": row["experimentName"],
                "status": row["experimentStatus"],
                "result": {
                    "status": row["resultStatus"],
                    "deltaOnsetMin": row["deltaOnsetMin"],
                    "deltaEnergy": row["deltaEnergy"],
                    "ciLow": row["ciLow"],
                    "ciHigh": row["ciHigh"],
                    "adherenceRate": row["adherenceRate"],
                }
                if row["resultStatus"]
                else None,
            }
        )

    tested: list[dict] = []
    for item in hypotheses.values():
        if not item["experiments"]:
            continue
        for exp in item["experiments"]:
            result = exp["result"] or {}
            ci_low = result.get("ciLow")
            ci_high = result.get("ciHigh")
            conclusive = None
            if ci_low is not None and ci_high is not None:
                conclusive = not (ci_low <= 0 <= ci_high)
            parts = []
            delta = result.get("deltaOnsetMin")
            if delta is not None:
                parts.append(
                    f"Sleep onset moved {abs(round(delta))} min "
                    f"{'earlier' if delta < 0 else 'later'}"
                )
            if ci_low is not None and ci_high is not None:
                parts.append(f"likely range {round(ci_low)} to {round(ci_high)} min")
            if result.get("deltaEnergy") is not None:
                parts.append(f"next-day energy {result['deltaEnergy']:+.1f} points")
            if result.get("adherenceRate") is not None:
                parts.append(f"adherence {round(result['adherenceRate'] * 100)}%")
            tested.append(
                {
                    "hypothesisId": item["hypothesisId"],
                    "statement": item["statement"],
                    "hypothesisStatus": item["hypothesisStatus"],
                    "experimentId": exp["id"],
                    "experimentName": exp["name"],
                    "experimentStatus": exp["status"],
                    "resultStatus": result.get("status"),
                    "deltaOnsetMin": delta,
                    "deltaEnergy": result.get("deltaEnergy"),
                    "ciLow": ci_low,
                    "ciHigh": ci_high,
                    "adherenceRate": result.get("adherenceRate"),
                    "conclusive": conclusive,
                    "conclusion": (
                        "; ".join(parts)
                        if parts
                        else "An experiment is attached, but no result is stored yet."
                    ),
                }
            )

    untested = what_to_test_next(conn, person_id)
    recommended = None
    if untested:
        top = untested[0]
        recommended = {
            "hypothesisId": top["id"],
            "statement": top["statement"],
            "reasons": top.get("reasons") or [],
            "design": _design_for(top["statement"]),
        }

    with_result = sum(1 for item in tested if item["resultStatus"])
    running = sum(1 for item in tested if not item["resultStatus"])
    tested_word = "hypothesis" if len(tested) == 1 else "hypotheses"
    tested_verb = "has" if len(tested) == 1 else "have"
    untested_word = "hypothesis remains" if len(untested) == 1 else "hypotheses remain"
    summary = (
        f"{len(tested)} {tested_word} {tested_verb} an experiment: "
        f"{with_result} with a stored result and {running} still running. "
        f"{len(untested)} {untested_word} untested."
    )
    return {
        "summary": summary,
        "tested": tested,
        "untested": untested,
        "recommended": recommended,
    }


def experiments_summary(conn: relate.Connection, person_id: str) -> list[dict]:
    rows = _rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_EXPERIMENT]->(e:Experiment)
        OPTIONAL MATCH (e)-[:HAS_PHASE]->(ph:ExperimentPhase)
        OPTIONAL MATCH (e)-[:HAS_RESULT]->(r:ExperimentResult)
        RETURN e.id AS id, e.name AS name, e.status AS status, e.behaviour AS behaviour,
               e.startDate AS startDate, e.endDate AS endDate,
               e.primaryOutcome AS primaryOutcome, e.secondaryOutcome AS secondaryOutcome,
               e.lockedAt AS lockedAt,
               ph.type AS phaseType, ph.startDate AS phaseStart, ph.endDate AS phaseEnd,
               r.status AS resultStatus, r.summary AS resultSummary,
               r.deltaOnsetMin AS deltaOnsetMin, r.deltaEnergy AS deltaEnergy,
               r.ciLow AS ciLow, r.ciHigh AS ciHigh,
               r.adherenceRate AS adherenceRate, r.evaluatedAt AS evaluatedAt
        ORDER BY e.startDate DESC, phaseType
        """,
        {"pid": person_id},
    )
    experiments: dict[str, dict] = {}
    for row in rows:
        exp = experiments.setdefault(
            row["id"],
            {
                "id": row["id"],
                "name": row["name"],
                "status": row["status"],
                "behaviour": row["behaviour"],
                "startDate": row["startDate"],
                "endDate": row["endDate"],
                "primaryOutcome": row["primaryOutcome"],
                "secondaryOutcome": row["secondaryOutcome"],
                "lockedAt": row["lockedAt"],
                "phases": [],
                "result": None,
            },
        )
        if row["phaseType"]:
            exp["phases"].append(
                {
                    "type": row["phaseType"],
                    "startDate": row["phaseStart"],
                    "endDate": row["phaseEnd"],
                }
            )
        if row["resultStatus"]:
            exp["result"] = {
                "status": row["resultStatus"],
                "summary": row["resultSummary"],
                "deltaOnsetMin": row["deltaOnsetMin"],
                "deltaEnergy": row["deltaEnergy"],
                "ciLow": row["ciLow"],
                "ciHigh": row["ciHigh"],
                "adherenceRate": row["adherenceRate"],
                "evaluatedAt": row["evaluatedAt"],
            }
    return list(experiments.values())


def experiment_detail(conn: relate.Connection, experiment_id: str) -> dict | None:
    summary = None
    for exp in _all_experiments_for_detail(conn, experiment_id):
        summary = exp
    if not summary:
        return None
    stats = phase_stats(conn, experiment_id)
    plan = _rows(
        conn,
        "MATCH (e:Experiment {id: $eid})-[:HAS_ANALYSIS_PLAN]->(a:AnalysisPlan) RETURN a.targetBehaviour AS targetBehaviour, a.primaryOutcome AS primaryOutcome, a.secondaryOutcome AS secondaryOutcome, a.minN AS minN, a.lockedAt AS lockedAt",
        {"eid": experiment_id},
    )
    checkins = _rows(
        conn,
        """
        MATCH (c:CheckIn)-[:FOR_EXPERIMENT]->(e:Experiment {id: $eid})
        OPTIONAL MATCH (c)-[:FOR_DAY]->(d:Day)
        RETURN c.id AS id, c.status AS status, c.adherence AS adherence,
               c.notes AS notes, d.date AS date, d.dayIndex AS dayIndex
        ORDER BY d.dayIndex
        """,
        {"eid": experiment_id},
    )
    confounders = _rows(
        conn,
        """
        MATCH (e:Experiment {id: $eid})-[:HAS_PHASE]->(p:ExperimentPhase)<-[:AFFECTS]-(c:Confounder)
        RETURN DISTINCT c.name AS name, c.label AS label, p.type AS phase
        """,
        {"eid": experiment_id},
    )
    summary["phasesDetail"] = stats
    summary["plan"] = plan[0] if plan else None
    summary["checkins"] = checkins
    summary["confounders"] = confounders
    return summary


def _all_experiments_for_detail(conn: relate.Connection, experiment_id: str) -> list[dict]:
    rows = _rows(
        conn,
        """
        MATCH (e:Experiment {id: $eid})
        OPTIONAL MATCH (e)-[:HAS_PHASE]->(ph:ExperimentPhase)
        OPTIONAL MATCH (e)-[:HAS_RESULT]->(r:ExperimentResult)
        RETURN e.id AS id, e.name AS name, e.status AS status, e.behaviour AS behaviour,
               e.startDate AS startDate, e.endDate AS endDate,
               e.primaryOutcome AS primaryOutcome, e.secondaryOutcome AS secondaryOutcome,
               e.lockedAt AS lockedAt,
               ph.type AS phaseType, ph.startDate AS phaseStart, ph.endDate AS phaseEnd,
               r.status AS resultStatus, r.summary AS resultSummary,
               r.deltaOnsetMin AS deltaOnsetMin, r.deltaEnergy AS deltaEnergy,
               r.ciLow AS ciLow, r.ciHigh AS ciHigh,
               r.adherenceRate AS adherenceRate, r.evaluatedAt AS evaluatedAt
        ORDER BY phaseType
        """,
        {"eid": experiment_id},
    )
    if not rows:
        return []
    exp = {
        "id": rows[0]["id"],
        "name": rows[0]["name"],
        "status": rows[0]["status"],
        "behaviour": rows[0]["behaviour"],
        "startDate": rows[0]["startDate"],
        "endDate": rows[0]["endDate"],
        "primaryOutcome": rows[0]["primaryOutcome"],
        "secondaryOutcome": rows[0]["secondaryOutcome"],
        "lockedAt": rows[0]["lockedAt"],
        "phases": [],
        "result": None,
    }
    for row in rows:
        if row["phaseType"]:
            exp["phases"].append(
                {
                    "type": row["phaseType"],
                    "startDate": row["phaseStart"],
                    "endDate": row["phaseEnd"],
                }
            )
        if row["resultStatus"]:
            exp["result"] = {
                "status": row["resultStatus"],
                "summary": row["resultSummary"],
                "deltaOnsetMin": row["deltaOnsetMin"],
                "deltaEnergy": row["deltaEnergy"],
                "ciLow": row["ciLow"],
                "ciHigh": row["ciHigh"],
                "adherenceRate": row["adherenceRate"],
                "evaluatedAt": row["evaluatedAt"],
            }
    return [exp]


def evidence_path(conn: relate.Connection, insight_id: str) -> dict | None:
    rows = _rows(
        conn,
        """
        MATCH (i:Insight {id: $iid})-[:SUPPORTED_BY]->(w:EvidenceWindow)-[:CONTAINS]->(d:Day)
        OPTIONAL MATCH (d)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:HAS_MOOD]->(m:MoodEntry)
        OPTIONAL MATCH (d)-[:HAS_HABIT]->(h:HabitEvent)
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(ns:SleepSession)
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_MOOD]->(nm:MoodEntry)
        OPTIONAL MATCH (cf:Confounder)-[:OCCURS_ON]->(d)
        RETURN i.id AS insightId, i.summary AS summary, i.claimType AS claimType,
               w.id AS windowId, w.startDate AS startDate, w.endDate AS endDate,
               w.sampleSize AS sampleSize,
               d.id AS dayId, d.date AS date, d.dayIndex AS dayIndex,
               s.onsetMin AS onsetMin, s.onsetTime AS onsetTime, s.durationMin AS durationMin,
               m.energy AS energy, m.stress AS stress,
               ns.onsetMin AS nextOnsetMin, nm.energy AS nextEnergy,
               collect(DISTINCT h.label) AS habits,
               collect(DISTINCT h.type) AS habitTypes,
               collect(DISTINCT cf.label) AS confounders
        ORDER BY d.dayIndex
        """,
        {"iid": insight_id},
    )
    if not rows:
        return None
    for row in rows:
        row["habits"] = [h for h in row.get("habits", []) if h]
        row["confounders"] = [c for c in row.get("confounders", []) if c]
        row["caffeine"] = "afternoon_caffeine" in (row.get("habitTypes") or [])
    return {
        "insightId": rows[0]["insightId"],
        "summary": rows[0]["summary"],
        "claimType": rows[0]["claimType"],
        "window": {
            "id": rows[0]["windowId"],
            "startDate": rows[0]["startDate"],
            "endDate": rows[0]["endDate"],
            "sampleSize": rows[0]["sampleSize"],
        },
        "days": rows,
    }


def graph_payload(conn: relate.Connection, limit_nodes: int = 2500) -> dict:
    nodes = _rows(
        conn,
        """
        MATCH (n)
        WHERE n:Person OR n:Day OR n:SleepSession OR n:HabitEvent OR n:MoodEntry
           OR n:ActivitySession OR n:CheckIn OR n:Confounder OR n:CoverageWindow
           OR n:Hypothesis OR n:Experiment OR n:ExperimentPhase OR n:AnalysisPlan
           OR n:ExperimentResult OR n:EvidenceWindow OR n:Insight
        RETURN id(n) AS id, labels(n) AS labels, properties(n) AS props
        LIMIT $limit
        """,
        {"limit": limit_nodes},
    )
    links = _rows(
        conn,
        """
        MATCH (a)-[r]->(b)
        RETURN id(a) AS source, id(b) AS target, type(r) AS type, properties(r) AS props
        LIMIT 6000
        """,
    )
    node_ids = {n["id"] for n in nodes}
    links = [
        link for link in links
        if link["source"] in node_ids and link["target"] in node_ids
    ]

    by_id = {}
    for node in nodes:
        label = node["labels"][0] if node["labels"] else "Node"
        props = dict(node["props"] or {})
        props.pop("embedding", None)  # keep the 3D payload lean; embeddings are for search only
        by_id[node["id"]] = {
            "id": node["id"],
            "label": label,
            "labels": node["labels"],
            "props": props,
            "dayIndex": props.get("dayIndex"),
            "date": props.get("date"),
            "phase": props.get("phase"),
        }

    for link in links:
        source = by_id.get(link["source"])
        target = by_id.get(link["target"])
        if not source or not target:
            continue
        if source["label"] == "Day" and target["dayIndex"] is None:
            target["dayIndex"] = source["dayIndex"]
            target["date"] = source["date"]
            target["phase"] = source["phase"]
        if target["label"] == "Day" and source["dayIndex"] is None:
            source["dayIndex"] = target["dayIndex"]
            source["date"] = target["date"]
            source["phase"] = target["phase"]

    indices = [n["dayIndex"] for n in by_id.values() if isinstance(n["dayIndex"], int)]
    return {
        "nodes": list(by_id.values()),
        "links": links,
        "meta": {
            "minDayIndex": min(indices) if indices else 0,
            "maxDayIndex": max(indices) if indices else 0,
            "nodeCount": len(by_id),
            "linkCount": len(links),
        },
    }


def search_habits(conn: relate.Connection, q: str, limit: int = 10) -> list[dict]:
    try:
        return _rows(
            conn,
            """
            MATCH (h:HabitEvent)
            SEARCH h IN (FULLTEXT INDEX habit_text FOR $q LIMIT $limit) SCORE AS score
            RETURN h.id AS id, h.label AS label, h.type AS type, h.notes AS notes,
                   score
            ORDER BY score DESC
            """,
            {"q": q, "limit": limit},
        )
    except Exception:
        return _rows(
            conn,
            """
            MATCH (h:HabitEvent)
            WHERE h.label CONTAINS $q OR h.notes CONTAINS $q
            RETURN h.id AS id, h.label AS label, h.type AS type, h.notes AS notes,
                   0.0 AS score
            LIMIT $limit
            """,
            {"q": q, "limit": limit},
        )


def semantic_search(conn: relate.Connection, q: str, limit: int = 8) -> list[dict]:
    """Nearest habit events by Relate's vector index over label/type/notes."""
    vector = embed_text(q)
    candidates = max(limit * 8, 32)
    try:
        rows = _rows(
            conn,
            """
            CALL db.index.vector.queryNodes('habit_semantic', $k, $embedding)
            YIELD node, score
            RETURN node.id AS id, node.label AS label, node.type AS type,
                   node.notes AS notes, node.time AS time, score
            ORDER BY score DESC
            """,
            {"k": candidates, "embedding": vector},
        )
    except Exception:
        return search_habits(conn, q, limit=limit)
    seen: set[tuple[str, str]] = set()
    unique: list[dict] = []
    for row in rows:
        key = (str(row.get("label") or ""), str(row.get("notes") or row.get("type") or ""))
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
        if len(unique) >= limit:
            break
    # Attach the outcome each habit type is actually connected to. The night
    # after a habit belongs to the next Day, so the traversal says NEXT_DAY.
    try:
        stats_rows = _rows(
            conn,
            """
            MATCH (d:Day)-[:HAS_HABIT]->(h:HabitEvent)
            OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
            RETURN h.type AS type, count(DISTINCT d) AS days, avg(s.onsetMin) AS meanOnset
            """,
        )
        stats = {row["type"]: row for row in stats_rows if row.get("type")}
    except Exception:
        stats = {}
    for row in unique:
        stat = stats.get(row.get("type")) or {}
        row["outcomeDays"] = stat.get("days")
        row["outcomeOnset"] = stat.get("meanOnset")
    return unique


PATH_QUERY = """
MATCH (a {id: $from}), (b {id: $to})
MATCH p = shortestPath((a)-[*..8]-(b))
WHERE none(r IN relationships(p) WHERE type(r) = 'FROM_SOURCE')
RETURN [n IN nodes(p) | {id: id(n), label: labels(n)[0],
        name: coalesce(n.name, n.label, n.date, n.id)}] AS nodes,
       [r IN relationships(p) | {type: type(r), source: id(startNode(r)),
        target: id(endNode(r))}] AS rels
LIMIT 1
"""


def shortest_path(conn: relate.Connection, from_id: str, to_id: str) -> dict:
    """One shortest path between two nodes, for the graph explorer."""
    started = time.perf_counter()
    rows = _rows(conn, PATH_QUERY, {"from": from_id, "to": to_id})
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    if not rows:
        return {
            "found": False,
            "from": from_id,
            "to": to_id,
            "ms": elapsed_ms,
            "nodes": [],
            "rels": [],
            "cypher": PATH_QUERY.strip(),
        }
    row = rows[0]
    return {
        "found": True,
        "from": from_id,
        "to": to_id,
        "ms": elapsed_ms,
        "nodes": row.get("nodes") or [],
        "rels": row.get("rels") or [],
        "cypher": PATH_QUERY.strip(),
    }
