"""Bring-your-own-data import: merge daily wellness rows into the graph.

Kept deliberately simple: a person supplies one JSON document of day rows
(sleep, mood, habits, activity). The importer merges them into the existing
Relate store with the same ids and constraints the seed uses, so imported days
and the seeded demo stay in one graph and one timeline.
"""
from __future__ import annotations

import csv
import io
import re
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


HABIT_TYPES = {
    "coffee": "afternoon_caffeine",
    "espresso": "afternoon_caffeine",
    "black tea": "afternoon_caffeine",
    "tea": "afternoon_caffeine",
    "afternoon caffeine": "afternoon_caffeine",
    "morning caffeine": "morning_caffeine",
    "evening walk": "evening_walk",
    "walk": "evening_walk",
    "screen": "late_screen",
    "screen after 22:00": "late_screen",
    "late screen": "late_screen",
}


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def _number(value) -> float | int | None:
    if value is None or str(value).strip() == "":
        return None
    number = float(str(value).strip())
    return int(number) if number.is_integer() else number


def _habit(value: str) -> dict:
    """Accept `type`, `Label`, or `type:Label`; a leading `@` sets the time."""
    text = str(value or "").strip()
    if not text:
        return {}
    time = None
    if "@" in text:
        text, time = text.rsplit("@", 1)
        text = text.strip()
    if ":" in text:
        kind, label = (part.strip() for part in text.split(":", 1))
    else:
        label = text
        kind = HABIT_TYPES.get(text.lower()) or text
    kind = HABIT_TYPES.get(kind.lower()) or _slug(kind)
    return {"type": kind, "label": label or kind.replace("_", " ").title(), "time": time}


def _activity(value: str) -> dict:
    text = str(value or "").strip()
    if not text:
        return {}
    duration = None
    if ":" in text:
        text, raw = (part.strip() for part in text.split(":", 1))
        try:
            duration = _number(raw)
        except ValueError:
            duration = None
    return {"type": _slug(text) or "activity", "durationMin": duration}


def parse_csv(text: str) -> list[dict]:
    """Turn a flat daily CSV into the same day rows the JSON importer takes.

    Required column: ``date``. Optional: ``sleep_onset_time``,
    ``sleep_duration_min``, ``sleep_quality``, ``energy``, ``mood``, ``stress``,
    ``habits`` and ``activity``. Habits and activity are separated by `;`, and a
    habit may be ``type:Label@HH:MM``.
    """
    reader = csv.DictReader(io.StringIO(text))
    days: list[dict] = []
    for raw in reader:
        if not raw:
            continue
        row = {
            (key or "").strip().lower(): (value or "").strip()
            for key, value in raw.items()
        }
        day_date = row.get("date", "")
        if not day_date:
            continue
        try:
            date.fromisoformat(day_date)
        except ValueError as exc:
            raise ValueError(f"Bad date in CSV: {day_date}") from exc
        sleep = {}
        if row.get("sleep_onset_time"):
            sleep["onsetTime"] = row["sleep_onset_time"]
        if row.get("sleep_duration_min"):
            sleep["durationMin"] = _number(row["sleep_duration_min"])
        if row.get("sleep_quality"):
            sleep["quality"] = _number(row["sleep_quality"])
        mood = {}
        for key in ("energy", "mood", "stress"):
            if row.get(key):
                mood[key] = _number(row[key])
        habits = [item for item in (_habit(part) for part in row.get("habits", "").split(";")) if item]
        activity = [
            item for item in (_activity(part) for part in row.get("activity", "").split(";")) if item
        ]
        days.append(
            {
                "date": day_date,
                "sleep": sleep or None,
                "mood": mood or None,
                "habits": habits,
                "activity": activity,
            }
        )
    if not days:
        raise ValueError("No rows with a date were found in the CSV.")
    return days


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
            "MATCH (p:Person {id: $pid}), (d:Day {id: $id}) MERGE (p)-[:HAS_DAY]->(d)",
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
