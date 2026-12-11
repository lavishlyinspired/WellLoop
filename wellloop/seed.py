from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path

import relate

from .store import open_store, reset_store
from .text_embed import embed_text, habit_text

END_DATE = date(2026, 12, 10)
DEFAULT_PERSON = "demo-person"
SEED_VERSION = "1"

EXPERIMENT_CAFFEINE = "exp-caffeine-2pm"
EXPERIMENT_WALK = "exp-evening-walk"


@dataclass
class Generated:
    person: dict
    days: list[dict]
    sleeps: list[dict]
    moods: list[dict]
    habits: list[dict]
    activities: list[dict]
    checkins: list[dict]
    confounders: list[dict]
    coverage: list[dict]
    next_pairs: list[dict]
    hypotheses: list[dict]
    experiments: list[dict]
    phases: list[dict]
    phase_days: list[dict]
    plans: list[dict]
    confounder_phases: list[dict]


def _iso(d: date) -> str:
    return d.isoformat()


def _clock(onset_min: int) -> str:
    base = datetime.combine(date(2000, 1, 1), time(22, 0)) + timedelta(minutes=onset_min)
    return base.strftime("%H:%M")


def _recorded_at(d: date, late: bool = False, hour: int = 7, minute: int = 0) -> str:
    when = datetime.combine(d, time(hour, minute))
    if late:
        when += timedelta(days=2)
    return when.isoformat()


def _phase_for(day_index: int) -> str:
    if 30 <= day_index <= 43:
        return "caffeine_baseline"
    if 44 <= day_index <= 63:
        return "caffeine_intervention"
    if 76 <= day_index <= 82:
        return "walk_baseline"
    if 83 <= day_index <= 89:
        return "walk_intervention"
    return ""


def generate(person_id: str = DEFAULT_PERSON, days: int = 90, seed: int = 42) -> Generated:
    rng = random.Random(seed)
    end = END_DATE
    start = end - timedelta(days=days - 1)

    person = {
        "id": person_id,
        "displayName": "Demo person",
        "timezone": "Europe/Berlin",
        "createdAt": datetime.combine(start, time(8, 0)).isoformat(),
        "seedVersion": SEED_VERSION,
    }

    day_rows: list[dict] = []
    sleeps: list[dict] = []
    moods: list[dict] = []
    habits: list[dict] = []
    activities: list[dict] = []
    checkins: list[dict] = []
    confounders: list[dict] = []
    coverage: list[dict] = []
    next_pairs: list[dict] = []

    prev_caffeine = False
    prev_walk = False
    prev_late_exercise = False
    prev_high_stress = False
    prev_illness = False
    prev_travel = False

    for i in range(days):
        d = start + timedelta(days=i)
        day_id = f"{person_id}:{_iso(d)}"
        phase = _phase_for(i)

        is_caffeine_intervention = 44 <= i <= 63
        is_walk_intervention = 83 <= i <= 89

        travel = i in {40, 41, 42}
        illness = i in {55, 56}
        stress = rng.randint(2, 8)
        high_stress = stress >= 8

        p_caffeine = 0.15 if is_caffeine_intervention else 0.58
        caffeine = rng.random() < p_caffeine
        caffeine_minute = rng.randint(13 * 60 + 30, 16 * 60 + 30)
        caffeine_afternoon = caffeine and caffeine_minute >= 14 * 60
        if caffeine:
            kind = "afternoon_caffeine" if caffeine_afternoon else "morning_caffeine"
            habits.append(
                {
                    "id": f"{day_id}:caffeine",
                    "dayId": day_id,
                    "type": kind,
                    "label": rng.choice(["Coffee", "Espresso", "Black tea"]),
                    "time": f"{caffeine_minute // 60:02d}:{caffeine_minute % 60:02d}",
                    "value": rng.choice([80, 95, 120, 150]),
                    "notes": "afternoon caffeine" if caffeine_afternoon else "morning caffeine",
                }
            )

        walk = rng.random() < (0.85 if is_walk_intervention else 0.30)
        if walk:
            habits.append(
                {
                    "id": f"{day_id}:walk",
                    "dayId": day_id,
                    "type": "evening_walk",
                    "label": "Evening walk",
                    "time": f"19:{rng.randint(0, 59):02d}",
                    "value": rng.randint(20, 50),
                    "notes": "planned evening walk",
                }
            )

        late_screen = rng.random() < 0.35
        if late_screen:
            minute = rng.randint(21 * 60 + 30, 23 * 60 + 30)
            habits.append(
                {
                    "id": f"{day_id}:screen",
                    "dayId": day_id,
                    "type": "late_screen",
                    "label": "Screen after 22:00",
                    "time": f"{minute // 60:02d}:{minute % 60:02d}",
                    "value": 1,
                    "notes": "untested hypothesis",
                }
            )

        late_exercise = (rng.random() < 0.12) and not walk
        if late_exercise:
            minutes = rng.randint(25, 60)
            start_minute = rng.randint(19 * 60 + 30, 21 * 60)
            activities.append(
                {
                    "id": f"{day_id}:activity",
                    "dayId": day_id,
                    "type": rng.choice(["run", "cycling", "strength"]),
                    "startAt": f"{_iso(d)}T{start_minute // 60:02d}:{start_minute % 60:02d}:00",
                    "durationMin": minutes,
                    "intensity": rng.choice(["moderate", "hard"]),
                    "late": True,
                }
            )

        missing_mood = i in {12, 27, 41, 58, 72, 84}
        missing_sleep = i in {18, 50, 63}

        if not missing_sleep:
            onset = 60 + rng.randint(-45, 50)
            if prev_caffeine:
                onset += rng.randint(25, 55)
            if prev_late_exercise:
                onset += rng.randint(10, 30)
            if prev_walk:
                onset -= rng.randint(8, 20)
            if prev_high_stress:
                onset += rng.randint(8, 25)
            if prev_illness:
                onset += rng.randint(20, 50)
            if prev_travel:
                onset += rng.randint(15, 45)
            if is_caffeine_intervention and not prev_caffeine:
                onset -= rng.randint(0, 10)
            onset = max(0, min(200, onset))

            duration = rng.randint(330, 510)
            if illness:
                duration -= 30
            if travel:
                duration -= 15
            duration = max(300, min(540, duration))

            quality = rng.randint(4, 9)
            if prev_caffeine:
                quality -= 1
            if illness:
                quality -= 2
            quality = max(1, min(10, quality))

            start_dt = datetime.combine(d - timedelta(days=1), time(22, 0)) + timedelta(minutes=onset)
            end_dt = start_dt + timedelta(minutes=duration)
            sleeps.append(
                {
                    "id": f"{day_id}:sleep",
                    "dayId": day_id,
                    "startAt": start_dt.isoformat(),
                    "endAt": end_dt.isoformat(),
                    "onsetMin": onset,
                    "onsetTime": _clock(onset),
                    "durationMin": duration,
                    "quality": quality,
                }
            )
        else:
            coverage.append(
                {
                    "id": f"{day_id}:coverage:sleep",
                    "dayId": day_id,
                    "metric": "sleep",
                    "state": "permission_denied" if i == 50 else "missing",
                    "date": _iso(d),
                }
            )

        if not missing_mood:
            energy = 6.5 + rng.uniform(-1.4, 1.4)
            if not missing_sleep:
                if duration < 390:
                    energy -= 1.0
                elif duration > 450:
                    energy += 0.3
            if prev_caffeine:
                energy -= 0.8
            if prev_walk:
                energy += 0.3
            if illness:
                energy -= 1.5
            if travel:
                energy -= 0.5
            if high_stress:
                energy -= 0.5
            if is_caffeine_intervention and not prev_caffeine:
                energy += 0.3
            energy = round(min(10, max(1, energy)), 1)

            mood = round(min(10, max(1, 10 - stress / 2 + rng.uniform(-1, 1))), 1)
            late_entry = i in {7, 33, 66}
            moods.append(
                {
                    "id": f"{day_id}:mood",
                    "dayId": day_id,
                    "energy": energy,
                    "stress": stress,
                    "mood": mood,
                    "recordedAt": _recorded_at(d, late=late_entry),
                    "lateEntry": late_entry,
                }
            )
        else:
            coverage.append(
                {
                    "id": f"{day_id}:coverage:energy",
                    "dayId": day_id,
                    "metric": "energy",
                    "state": "not_logged",
                    "date": _iso(d),
                }
            )

        day_rows.append(
            {
                "id": day_id,
                "personId": person_id,
                "date": _iso(d),
                "dayIndex": i,
                "weekday": d.strftime("%a"),
                "timezone": "Europe/Berlin",
                "phase": phase,
            }
        )

        if i > 0:
            next_pairs.append(
                {
                    "a": f"{person_id}:{_iso(d - timedelta(days=1))}",
                    "b": day_id,
                }
            )

        for name, label, kind, on in (
            ("travel", "Travel day", "context", travel),
            ("illness", "Illness", "context", illness),
            ("high_stress", "Unusually high stress", "context", high_stress),
            ("late_exercise", "Late exercise", "context", late_exercise),
        ):
            if on:
                confounders.append(
                    {"name": name, "label": label, "kind": kind, "dayId": day_id}
                )

        if 30 <= i <= 63:
            if missing_mood or missing_sleep:
                status, adherence = "unknown", None
            elif i <= 43:
                status, adherence = "done", True
            elif caffeine_afternoon:
                status, adherence = "skipped", False
            else:
                status, adherence = "done", True
            checkins.append(
                {
                    "id": f"{EXPERIMENT_CAFFEINE}:{_iso(d)}",
                    "experimentId": EXPERIMENT_CAFFEINE,
                    "dayId": day_id,
                    "status": status,
                    "adherence": adherence,
                    "notes": "avoid caffeine after 2 PM",
                    "recordedAt": _recorded_at(d, hour=20),
                }
            )

        if 76 <= i <= 89:
            if missing_mood or missing_sleep:
                status, adherence = "unknown", None
            elif i <= 82:
                status, adherence = "done", True
            elif walk:
                status, adherence = "done", True
            else:
                status, adherence = "skipped", False
            checkins.append(
                {
                    "id": f"{EXPERIMENT_WALK}:{_iso(d)}",
                    "experimentId": EXPERIMENT_WALK,
                    "dayId": day_id,
                    "status": status,
                    "adherence": adherence,
                    "notes": "evening walk",
                    "recordedAt": _recorded_at(d, hour=21),
                }
            )

        prev_caffeine = caffeine_afternoon
        prev_walk = walk
        prev_late_exercise = late_exercise
        prev_high_stress = high_stress
        prev_illness = illness
        prev_travel = travel

    day30 = start + timedelta(days=30)
    day43 = start + timedelta(days=43)
    day44 = start + timedelta(days=44)
    day63 = start + timedelta(days=63)
    day76 = start + timedelta(days=76)
    day82 = start + timedelta(days=82)
    day83 = start + timedelta(days=83)
    day89 = start + timedelta(days=89)
    locked1 = datetime.combine(day30, time(8, 0)).isoformat()
    locked2 = datetime.combine(day76, time(8, 0)).isoformat()

    hypotheses = [
        {
            "id": "hyp-caffeine-afternoon",
            "statement": "Avoiding caffeine after 2 PM may be associated with earlier sleep onset and higher next-day energy.",
            "createdAt": datetime.combine(start + timedelta(days=28), time(9, 0)).isoformat(),
            "status": "tested",
        },
        {
            "id": "hyp-evening-walk",
            "statement": "A 20-40 minute walk after 19:00 may be associated with earlier sleep onset.",
            "createdAt": datetime.combine(start + timedelta(days=74), time(9, 0)).isoformat(),
            "status": "testing",
        },
        {
            "id": "hyp-late-screen",
            "statement": "Screen time after 22:00 may be associated with later sleep onset.",
            "createdAt": datetime.combine(start + timedelta(days=86), time(9, 0)).isoformat(),
            "status": "untested",
        },
    ]

    experiments = [
        {
            "id": EXPERIMENT_CAFFEINE,
            "name": "Avoid caffeine after 2 PM",
            "status": "evaluated",
            "behaviour": "No coffee, espresso or black tea after 14:00",
            "startDate": _iso(day30),
            "endDate": _iso(day63),
            "primaryOutcome": "sleep_onset_min",
            "secondaryOutcome": "energy",
            "createdAt": locked1,
            "lockedAt": locked1,
            "hypothesisId": "hyp-caffeine-afternoon",
        },
        {
            "id": EXPERIMENT_WALK,
            "name": "Evening walk",
            "status": "intervention_in_progress",
            "behaviour": "Walk for 20-40 minutes after 19:00",
            "startDate": _iso(day76),
            "endDate": _iso(day89),
            "primaryOutcome": "sleep_onset_min",
            "secondaryOutcome": "energy",
            "createdAt": locked2,
            "lockedAt": locked2,
            "hypothesisId": "hyp-evening-walk",
        },
    ]

    phases = [
        {
            "id": f"{EXPERIMENT_CAFFEINE}:baseline",
            "experimentId": EXPERIMENT_CAFFEINE,
            "type": "baseline",
            "startDate": _iso(day30),
            "endDate": _iso(day43),
        },
        {
            "id": f"{EXPERIMENT_CAFFEINE}:intervention",
            "experimentId": EXPERIMENT_CAFFEINE,
            "type": "intervention",
            "startDate": _iso(day44),
            "endDate": _iso(day63),
        },
        {
            "id": f"{EXPERIMENT_WALK}:baseline",
            "experimentId": EXPERIMENT_WALK,
            "type": "baseline",
            "startDate": _iso(day76),
            "endDate": _iso(day82),
        },
        {
            "id": f"{EXPERIMENT_WALK}:intervention",
            "experimentId": EXPERIMENT_WALK,
            "type": "intervention",
            "startDate": _iso(day83),
            "endDate": _iso(day89),
        },
    ]

    phase_days: list[dict] = []
    for phase in phases:
        start_i = (date.fromisoformat(phase["startDate"]) - start).days
        end_i = (date.fromisoformat(phase["endDate"]) - start).days
        for i in range(start_i, end_i + 1):
            phase_days.append(
                {
                    "phaseId": phase["id"],
                    "dayId": f"{person_id}:{_iso(start + timedelta(days=i))}",
                    "dayIndex": i,
                }
            )

    plans = [
        {
            "id": f"{EXPERIMENT_CAFFEINE}:plan",
            "experimentId": EXPERIMENT_CAFFEINE,
            "targetBehaviour": "No caffeine after 14:00",
            "primaryOutcome": "sleep_onset_min",
            "secondaryOutcome": "energy",
            "minN": 5,
            "lockedAt": locked1,
        },
        {
            "id": f"{EXPERIMENT_WALK}:plan",
            "experimentId": EXPERIMENT_WALK,
            "targetBehaviour": "Walk after 19:00",
            "primaryOutcome": "sleep_onset_min",
            "secondaryOutcome": "energy",
            "minN": 5,
            "lockedAt": locked2,
        },
    ]

    confounder_phases: list[dict] = []
    for link in confounders:
        day_i = (date.fromisoformat(link["dayId"].split(":")[-1]) - start).days
        for phase in phases:
            start_i = (date.fromisoformat(phase["startDate"]) - start).days
            end_i = (date.fromisoformat(phase["endDate"]) - start).days
            if start_i <= day_i <= end_i:
                confounder_phases.append(
                    {"confounder": link["name"], "phaseId": phase["id"]}
                )

    for habit in habits:
        habit["embedding"] = embed_text(habit_text(habit))

    return Generated(
        person=person,
        days=day_rows,
        sleeps=sleeps,
        moods=moods,
        habits=habits,
        activities=activities,
        checkins=checkins,
        confounders=confounders,
        coverage=coverage,
        next_pairs=next_pairs,
        hypotheses=hypotheses,
        experiments=experiments,
        phases=phases,
        phase_days=phase_days,
        plans=plans,
        confounder_phases=confounder_phases,
    )


def _run(conn: relate.Connection, query: str, rows: list[dict], **params: object) -> None:
    if not rows:
        return
    conn.execute(query, {"rows": rows, **params})


def load(conn: relate.Connection, data: Generated, loaded_at: str | None = None) -> None:
    at = loaded_at or datetime.now().isoformat()
    conn.execute(
        """
        MERGE (p:Person {id: $id})
        SET p.displayName = $displayName, p.timezone = $timezone,
            p.createdAt = $createdAt, p.seedVersion = $seedVersion
        """,
        data.person,
    )
    conn.execute(
        "MERGE (s:DataSource {id: 'synthetic'}) SET s.name = 'Synthetic wellness generator', s.version = '1'"
    )

    _run(
        conn,
        """
        UNWIND $rows AS row
        MERGE (d:Day {id: row.id})
        SET d.personId = row.personId, d.date = row.date, d.dayIndex = row.dayIndex,
            d.weekday = row.weekday, d.timezone = row.timezone, d.phase = row.phase
        """,
        data.days,
    )
    _run(
        conn,
        """
        UNWIND $rows AS row
        MATCH (p:Person {id: $personId})
        MATCH (d:Day {id: row.id})
        MERGE (p)-[:HAS_DAY]->(d)
        """,
        data.days,
        personId=data.person["id"],
    )
    _run(
        conn,
        """
        UNWIND $rows AS row
        MATCH (a:Day {id: row.a})
        MATCH (b:Day {id: row.b})
        MERGE (a)-[:NEXT_DAY]->(b)
        """,
        data.next_pairs,
    )
    _run(
        conn,
        """
        MATCH (src:DataSource {id: 'synthetic'})
        UNWIND $rows AS row
        MATCH (d:Day {id: row.dayId})
        MERGE (s:SleepSession {id: row.id})
        SET s.startAt = row.startAt, s.endAt = row.endAt, s.onsetMin = row.onsetMin,
            s.onsetTime = row.onsetTime, s.durationMin = row.durationMin, s.quality = row.quality
        MERGE (d)-[:HAS_SLEEP]->(s)
        MERGE (s)-[:FROM_SOURCE]->(src)
        """,
        data.sleeps,
    )
    _run(
        conn,
        """
        MATCH (src:DataSource {id: 'synthetic'})
        UNWIND $rows AS row
        MATCH (d:Day {id: row.dayId})
        MERGE (m:MoodEntry {id: row.id})
        SET m.energy = row.energy, m.stress = row.stress, m.mood = row.mood,
            m.recordedAt = row.recordedAt, m.lateEntry = row.lateEntry
        MERGE (d)-[:HAS_MOOD]->(m)
        MERGE (m)-[:FROM_SOURCE]->(src)
        """,
        data.moods,
    )
    _run(
        conn,
        """
        MATCH (src:DataSource {id: 'synthetic'})
        UNWIND $rows AS row
        MATCH (d:Day {id: row.dayId})
        MERGE (h:HabitEvent {id: row.id})
        SET h.type = row.type, h.label = row.label, h.time = row.time,
            h.value = row.value, h.notes = row.notes, h.embedding = row.embedding
        MERGE (d)-[:HAS_HABIT]->(h)
        MERGE (h)-[:FROM_SOURCE]->(src)
        """,
        data.habits,
    )
    _run(
        conn,
        """
        MATCH (src:DataSource {id: 'synthetic'})
        UNWIND $rows AS row
        MATCH (d:Day {id: row.dayId})
        MERGE (a:ActivitySession {id: row.id})
        SET a.type = row.type, a.startAt = row.startAt, a.durationMin = row.durationMin,
            a.intensity = row.intensity, a.late = row.late
        MERGE (d)-[:HAS_ACTIVITY]->(a)
        MERGE (a)-[:FROM_SOURCE]->(src)
        """,
        data.activities,
    )
    _run(
        conn,
        """
        UNWIND $rows AS row
        MATCH (d:Day {id: row.dayId})
        MERGE (w:CoverageWindow {id: row.id})
        SET w.metric = row.metric, w.state = row.state, w.date = row.date
        MERGE (w)-[:COVERS]->(d)
        """,
        data.coverage,
    )
    _run(
        conn,
        """
        UNWIND $rows AS row
        MERGE (c:Confounder {name: row.name})
        SET c.label = row.label, c.kind = row.kind
        WITH c, row
        MATCH (d:Day {id: row.dayId})
        MERGE (c)-[:OCCURS_ON]->(d)
        """,
        data.confounders,
    )

    for row in data.hypotheses:
        conn.execute(
            """
            MERGE (h:Hypothesis {id: $id})
            SET h.statement = $statement, h.createdAt = $createdAt, h.status = $status
            WITH h
            MATCH (p:Person {id: $personId})
            MERGE (p)-[:HAS_HYPOTHESIS]->(h)
            """,
            {**row, "personId": data.person["id"]},
        )

    for row in data.experiments:
        conn.execute(
            """
            MERGE (e:Experiment {id: $id})
            SET e.name = $name, e.status = $status, e.behaviour = $behaviour,
                e.startDate = $startDate, e.endDate = $endDate,
                e.primaryOutcome = $primaryOutcome, e.secondaryOutcome = $secondaryOutcome,
                e.createdAt = $createdAt, e.lockedAt = $lockedAt
            WITH e
            MATCH (h:Hypothesis {id: $hypothesisId})
            MERGE (e)-[:TESTS]->(h)
            WITH e
            MATCH (p:Person {id: $personId})
            MERGE (p)-[:HAS_EXPERIMENT]->(e)
            """,
            {**row, "personId": data.person["id"]},
        )

    for row in data.phases:
        conn.execute(
            """
            MERGE (p:ExperimentPhase {id: $id})
            SET p.type = $type, p.startDate = $startDate, p.endDate = $endDate
            WITH p
            MATCH (e:Experiment {id: $experimentId})
            MERGE (e)-[:HAS_PHASE]->(p)
            """,
            row,
        )
    _run(
        conn,
        """
        UNWIND $rows AS row
        MATCH (p:ExperimentPhase {id: row.phaseId})
        MATCH (d:Day {id: row.dayId})
        MERGE (p)-[:INCLUDES_DAY]->(d)
        """,
        data.phase_days,
    )

    for row in data.plans:
        conn.execute(
            """
            MERGE (a:AnalysisPlan {id: $id})
            SET a.targetBehaviour = $targetBehaviour, a.primaryOutcome = $primaryOutcome,
                a.secondaryOutcome = $secondaryOutcome, a.minN = $minN, a.lockedAt = $lockedAt
            WITH a
            MATCH (e:Experiment {id: $experimentId})
            MERGE (e)-[:HAS_ANALYSIS_PLAN]->(a)
            """,
            row,
        )

    _run(
        conn,
        """
        UNWIND $rows AS row
        MATCH (c:Confounder {name: row.confounder})
        MATCH (p:ExperimentPhase {id: row.phaseId})
        MERGE (c)-[:AFFECTS]->(p)
        """,
        data.confounder_phases,
    )

    for row in data.checkins:
        conn.execute(
            """
            MERGE (c:CheckIn {id: $id})
            SET c.status = $status, c.adherence = $adherence, c.notes = $notes,
                c.recordedAt = $recordedAt
            WITH c
            MATCH (d:Day {id: $dayId})
            MATCH (e:Experiment {id: $experimentId})
            MERGE (c)-[:FOR_DAY]->(d)
            MERGE (c)-[:FOR_EXPERIMENT]->(e)
            """,
            row,
        )

    conn.execute(
        "MERGE (i:ImportRun {id: 'import-synthetic'}) SET i.source = 'synthetic', i.rows = $rows, i.at = $at",
        {"rows": len(data.days) + len(data.sleeps) + len(data.moods) + len(data.habits), "at": at},
    )


def build_demo(
    db_path: Path,
    person_id: str = DEFAULT_PERSON,
    days: int = 90,
    seed: int = 42,
    reset: bool = True,
    built_at: str | None = None,
) -> Generated:
    if reset:
        reset_store(db_path)
    conn = open_store(db_path)
    try:
        data = generate(person_id=person_id, days=days, seed=seed)
        # A fixed stamp keeps the committed sample's content reproducible;
        # user-triggered evaluations in the API still use the real clock.
        stamp = built_at or datetime.combine(END_DATE, time(22, 0)).isoformat()
        load(conn, data, loaded_at=stamp)
        from . import analytics

        analytics.persist_association_insight(
            conn, person_id, window_days=90, created_at=stamp
        )
        analytics.evaluate_experiment(
            conn, EXPERIMENT_CAFFEINE, persist=True, evaluated_at=stamp
        )
    finally:
        conn.close()
    return data
