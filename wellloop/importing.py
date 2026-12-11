"""Bring-your-own-data import: merge daily wellness rows into the graph.

Kept deliberately simple: a person supplies one JSON document of day rows
(sleep, mood, habits, activity). The importer merges them into the existing
Relate store with the same ids and constraints the seed uses, so imported days
and the seeded demo stay in one graph and one timeline.
"""
from __future__ import annotations

from datetime import date, timedelta

import relate

from .text_embed import embed_text, habit_text

# The seeded timeline starts here; imported days keep a continuous dayIndex.
EPOCH = date(2026, 9, 12)


def onset_min(onset_time: str) -> int:
    hours, minutes = (int(part) for part in str(onset_time).split(":"))
    minutes_of_day = hours * 60 + minutes
    if minutes_of_day < 12 * 60:
        minutes_of_day += 24 * 60
    return minutes_of_day - 22 * 60


def _embed(habit: dict) -> list[float]:
    return embed_text(habit_text(habit))


def import_days(
    conn: relate.Connection,
    person_id: str,
    days: list[dict],
    display_name: str = "You",
    timezone: str = "Europe/Berlin",
) -> dict:
    if not days:
        raise ValueError("No days supplied.")

    conn.execute(
        "MERGE (p:Person {id: $id}) "
        "SET p.displayName = coalesce($name, p.displayName), "
        "    p.timezone = coalesce($tz, p.timezone), p.seedVersion = 'imported'",
        {"id": person_id, "name": display_name, "tz": timezone},
    )

    ordered = sorted(days, key=lambda row: str(row.get("date")))
    day_ids: list[str] = []
    for row in ordered:
        day = date.fromisoformat(str(row["date"]))
        day_id = f"{person_id}:{day.isoformat()}"
        day_ids.append(day_id)
        conn.execute(
            "MERGE (d:Day {id: $id}) "
            "SET d.date = $date, d.personId = $pid, d.dayIndex = $index, "
            "    d.weekday = $weekday, d.timezone = $tz",
            {
                "id": day_id,
                "date": day.isoformat(),
                "pid": person_id,
                "index": (day - EPOCH).days,
                "weekday": day.strftime("%a"),
                "tz": timezone,
            },
        )
        conn.execute(
            "MATCH (p:Person {id: $pid}) MERGE (p)-[:HAS_DAY]->(d:Day {id: $id})",
            {"pid": person_id, "id": day_id},
        )

    for previous, current in zip(day_ids, day_ids[1:]):
        conn.execute(
            "MATCH (a:Day {id: $a}), (b:Day {id: $b}) MERGE (a)-[:NEXT_DAY]->(b)",
            {"a": previous, "b": current},
        )

    for index, row in enumerate(ordered):
        day_id = day_ids[index]
        sleep = row.get("sleep") or {}
        if sleep.get("onsetTime"):
            conn.execute(
                "MERGE (s:SleepSession {id: $id}) "
                "SET s.onsetTime = $onset, s.onsetMin = $min, s.durationMin = $dur, "
                "    s.quality = $quality, s.startAt = $start, s.endAt = $end "
                "WITH s MATCH (d:Day {id: $day}) MERGE (d)-[:HAS_SLEEP]->(s)",
                {
                    "id": f"{day_id}:sleep",
                    "onset": sleep["onsetTime"],
                    "min": onset_min(sleep["onsetTime"]),
                    "dur": sleep.get("durationMin"),
                    "quality": sleep.get("quality"),
                    "start": None,
                    "end": None,
                    "day": day_id,
                },
            )

        mood = row.get("mood") or {}
        if any(key in mood for key in ("energy", "mood", "stress")):
            conn.execute(
                "MERGE (m:MoodEntry {id: $id}) "
                "SET m.energy = $energy, m.mood = $mood, m.stress = $stress "
                "WITH m MATCH (d:Day {id: $day}) MERGE (d)-[:HAS_MOOD]->(m)",
                {
                    "id": f"{day_id}:mood",
                    "energy": mood.get("energy"),
                    "mood": mood.get("mood"),
                    "stress": mood.get("stress"),
                    "day": day_id,
                },
            )

        for habit_index, habit in enumerate(row.get("habits") or []):
            conn.execute(
                "MERGE (h:HabitEvent {id: $id}) "
                "SET h.type = $type, h.label = $label, h.time = $time, "
                "    h.value = $value, h.notes = $notes, h.embedding = $embedding "
                "WITH h MATCH (d:Day {id: $day}) MERGE (d)-[:HAS_HABIT]->(h)",
                {
                    "id": f"{day_id}:habit:{habit_index}",
                    "type": habit.get("type", "manual"),
                    "label": habit.get("label", "Habit"),
                    "time": habit.get("time"),
                    "value": habit.get("value"),
                    "notes": habit.get("notes", ""),
                    "embedding": _embed(habit),
                    "day": day_id,
                },
            )

        for activity_index, activity in enumerate(row.get("activity") or []):
            conn.execute(
                "MERGE (a:ActivitySession {id: $id}) "
                "SET a.type = $type, a.durationMin = $dur, a.intensity = $intensity, "
                "    a.startAt = $start, a.late = $late "
                "WITH a MATCH (d:Day {id: $day}) MERGE (d)-[:HAS_ACTIVITY]->(a)",
                {
                    "id": f"{day_id}:activity:{activity_index}",
                    "type": activity.get("type", "activity"),
                    "dur": activity.get("durationMin"),
                    "intensity": activity.get("intensity"),
                    "start": activity.get("startAt"),
                    "late": bool(activity.get("late")),
                    "day": day_id,
                },
            )

    return {"imported": len(ordered), "person": person_id}
