"""Ask the Graph.

A question is routed to one of a few curated intents. Each intent runs real,
read-only Cypher against the same Relate store, computes its numbers in Python,
and returns the exact query, its timing, the rows and a plain-language answer.

An LLM is optional and deliberately last: it only rewrites the deterministic
answer. Without a key the feature still returns everything except the prose
rewrite. The model never gets to invent a number.
"""
from __future__ import annotations

import json
import re
import textwrap
import time
from typing import Any

import relate

from . import analytics

# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------


def _q(
    conn: relate.Connection,
    label: str,
    cypher: str,
    params: dict | None = None,
) -> dict[str, Any]:
    """Run one query and keep the exact text + timing for the UI."""
    query = textwrap.dedent(cypher).strip()
    started = time.perf_counter()
    rows = [dict(row) for row in conn.execute(query, params or {}).fetchall()]
    elapsed = round((time.perf_counter() - started) * 1000, 2)
    return {
        "label": label,
        "cypher": query,
        "params": params or {},
        "ms": elapsed,
        "rowCount": len(rows),
        "rows": rows,
    }


def _mean(values: list[float]) -> float | None:
    values = [v for v in values if v is not None]
    if not values:
        return None
    return sum(values) / len(values)


def _clock(onset_min: float | None) -> str:
    """onsetMin is minutes after 22:00, matching the SleepSession property."""
    if onset_min is None:
        return "—"
    total = (22 * 60 + int(round(onset_min))) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def _duration(minutes: float | None) -> str:
    if minutes is None:
        return "—"
    whole = int(round(minutes))
    return f"{whole // 60}h {whole % 60:02d}m"


def _minutes(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{abs(int(round(value)))} minutes"


def _delta_word(value: float | None) -> str:
    if value is None:
        return "about the same as usual"
    if value > 0.5:
        return f"{abs(int(round(value)))} minutes later than usual"
    if value < -0.5:
        return f"{abs(int(round(value)))} minutes earlier than usual"
    return "about the same as usual"


def _signed(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "—"
    return f"{value:+.{digits}f}"


def _join(items: list[str]) -> str:
    items = [item for item in items if item]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return f"{', '.join(items[:-1])} and {items[-1]}"


HABIT_LABELS = {
    "afternoon_caffeine": "afternoon caffeine",
    "morning_caffeine": "morning caffeine",
    "evening_walk": "an evening walk",
    "late_screen": "screen time after 22:00",
}


def _habit_label(value: str | None) -> str:
    if not value:
        return ""
    return HABIT_LABELS.get(value, str(value).replace("_", " "))


def _pretty_phase(value: str | None) -> str:
    return str(value or "").replace("_", " ")


def _checkin_text(checkins: dict[str, str] | None) -> str:
    if not checkins:
        return "—"
    values = list(checkins.values())
    done = sum(1 for status in values if status == "done")
    skipped = sum(1 for status in values if status == "skipped")
    unknown = sum(1 for status in values if status == "unknown")
    return f"{done} done · {skipped} skipped · {unknown} unknown"


# --------------------------------------------------------------------------
# routing + suggestions
# --------------------------------------------------------------------------

INTENTS = (
    "why_day",
    "habit_sleep",
    "mood_energy",
    "phase_change",
    "support_insight",
    "confounders_experiment",
    "what_next",
)

INTENT_LABELS = {
    "why_day": "One night",
    "habit_sleep": "Habit ↔ sleep",
    "mood_energy": "Mood & energy",
    "phase_change": "Phase comparison",
    "support_insight": "Evidence lineage",
    "confounders_experiment": "Confounder check",
    "what_next": "Next experiment",
}

DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def route(question: str, intent: str | None = None) -> str:
    if intent in INTENTS:
        return intent
    text = (question or "").lower()
    if any(word in text for word in ("confound", "overlap", "coincide", "context")):
        return "confounders_experiment"
    if any(word in text for word in ("support", "evidence", "observation", "prove", "back up")):
        return "support_insight"
    if any(word in text for word in ("next", "recommend", "should i test", "what to test", "idea")):
        return "what_next"
    if any(word in text for word in ("phase", "baseline", "intervention", "changed", "difference")):
        return "phase_change"
    if DATE_RE.search(question or "") or (
        "why" in text and any(word in text for word in ("sleep", "tired", "night", "worse", "bad"))
    ):
        return "why_day"
    if any(word in text for word in ("energy", "mood", "stress", "anxious", "exhausted")):
        return "mood_energy"
    return "habit_sleep"


def _worst_recent_day(conn: relate.Connection, person_id: str, window: int = 30) -> dict | None:
    max_row = analytics._rows(
        conn,
        "MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day) RETURN max(d.dayIndex) AS maxIndex",
        {"pid": person_id},
    )
    max_index = max_row[0]["maxIndex"] if max_row and max_row[0]["maxIndex"] is not None else 0
    rows = analytics._rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)-[:HAS_SLEEP]->(s:SleepSession)
        WHERE d.dayIndex >= $minIndex
        RETURN d.date AS date, d.dayIndex AS dayIndex, s.onsetMin AS onsetMin
        ORDER BY s.onsetMin DESC
        LIMIT 1
        """,
        {"pid": person_id, "minIndex": max(0, max_index - window + 1)},
    )
    return rows[0] if rows else None


_TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", re.IGNORECASE)


def _time_tokens(text: str) -> set[str]:
    """Normalise clock times so '3 PM' and '2 PM' can never collide."""
    tokens = set()
    for match in _TIME_RE.finditer(text or ""):
        hour, minute, meridiem = match.group(1), match.group(2), match.group(3).lower()
        tokens.add(f"{int(hour)}{meridiem}" + (f":{minute}" if minute else ""))
    return tokens


def _default_experiment(conn: relate.Connection, person_id: str) -> dict | None:
    experiments = analytics.experiments_summary(conn, person_id)
    evaluated = [item for item in experiments if item.get("result")]
    chosen = evaluated[0] if evaluated else (experiments[0] if experiments else None)
    return chosen


def _experiment_for_question(
    conn: relate.Connection, person_id: str, question: str
) -> dict | None:
    text = (question or "").lower()
    experiments = analytics.experiments_summary(conn, person_id)
    for item in experiments:
        name = str(item.get("name") or "").lower()
        if name and name in text:
            return item
    # A clock time in the question is a specific claim about which experiment is
    # meant: "after 3 PM" must never be answered with "after 2 PM".
    asked_times = _time_tokens(text)
    if asked_times:
        for item in experiments:
            if _time_tokens(str(item.get("name") or "")) == asked_times:
                return item
        return None
    for item in experiments:
        if item.get("result") and "caffeine" in text and "caffeine" in str(item.get("name") or "").lower():
            return item
    return _default_experiment(conn, person_id)


def _experiment_names(conn: relate.Connection, person_id: str) -> list[str]:
    return [
        str(item.get("name"))
        for item in analytics.experiments_summary(conn, person_id)
        if item.get("name")
    ]


def _no_experiment_message(
    conn: relate.Connection, person_id: str, question: str, title: str
) -> dict[str, Any]:
    """Explain a miss instead of answering about a different experiment."""
    names = _experiment_names(conn, person_id)
    if not names:
        return _empty(title, "There is no experiment in the graph yet.")
    asked = sorted(_time_tokens(question))
    asked_hint = f" for {', '.join(asked).replace('pm', ' PM').replace('am', ' AM')}" if asked else ""
    listed = ", ".join(f"“{name}”" for name in names)
    return _empty(
        title,
        f"There is no experiment in the graph{asked_hint}. The experiments here are "
        f"{listed} — ask about one of those, and every number stays traceable.",
    )


def suggestions(conn: relate.Connection, person_id: str) -> list[dict[str, str]]:
    worst = _worst_recent_day(conn, person_id)
    experiment = _default_experiment(conn, person_id)
    experiment_name = (experiment or {}).get("name") or "the caffeine experiment"
    return [
        {
            "intent": "why_day",
            "question": (
                f"Why was my sleep worse on {worst['date']}?"
                if worst
                else "Why was my sleep worse on a bad night?"
            ),
        },
        {"intent": "habit_sleep", "question": "Which habits are connected to my sleep?"},
        {"intent": "mood_energy", "question": "How have my energy and stress been trending?"},
        {
            "intent": "phase_change",
            "question": f"What changed between baseline and intervention in {experiment_name}?",
        },
        {
            "intent": "support_insight",
            "question": "Which observations support the caffeine insight?",
        },
        {
            "intent": "confounders_experiment",
            "question": f"Which confounders overlap {experiment_name}?",
        },
        {"intent": "what_next", "question": "What should I test next?"},
    ]


# --------------------------------------------------------------------------
# intents
# --------------------------------------------------------------------------


def _why_day(conn: relate.Connection, person_id: str, question: str) -> dict[str, Any]:
    match = DATE_RE.search(question or "")
    target_date = match.group(0) if match else None
    if not target_date:
        text = (question or "").lower()
        window = 30
        if any(word in text for word in ("yesterday", "last night", "tonight", "today")):
            window = 1
        elif any(word in text for word in ("last week", "this week", "past week", "week")):
            window = 7
        elif any(word in text for word in ("last month", "this month", "past month", "month")):
            window = 30
        worst = _worst_recent_day(conn, person_id, window=window)
        if worst:
            target_date = worst["date"]
    if not target_date:
        return _empty("One night", "There is no sleep data in the graph yet.")

    day = _q(
        conn,
        "The night, its habits and its context",
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day {date: $date})
        OPTIONAL MATCH (d)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:HAS_MOOD]->(m:MoodEntry)
        OPTIONAL MATCH (d)-[:HAS_HABIT]->(h:HabitEvent)
        OPTIONAL MATCH (d)-[:HAS_ACTIVITY]->(a:ActivitySession)
        OPTIONAL MATCH (cf:Confounder)-[:OCCURS_ON]->(d)
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(nd:Day)-[:HAS_MOOD]->(nm:MoodEntry)
        RETURN d.id AS dayId, d.date AS date, d.dayIndex AS dayIndex,
               d.weekday AS weekday, d.phase AS phase,
               s.onsetMin AS onsetMin, s.onsetTime AS onsetTime,
               s.durationMin AS durationMin, s.quality AS quality,
               m.energy AS energy, m.stress AS stress,
               collect(DISTINCT h.id) AS habitIds,
               collect(DISTINCT h.label) AS habits,
               collect(DISTINCT a.type) AS activities,
               collect(DISTINCT cf.label) AS context,
               nm.energy AS nextEnergy
        """,
        {"pid": person_id, "date": target_date},
    )
    if not day["rows"]:
        return _empty("One night", f"No Day node found for {target_date}.")

    row = day["rows"][0]
    day_index = row.get("dayIndex") or 0
    baseline = _q(
        conn,
        "Your recent baseline (previous 90 days)",
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)-[:HAS_SLEEP]->(s:SleepSession)
        WHERE d.dayIndex >= $minIndex AND d.dayIndex < $maxIndex
        RETURN avg(s.onsetMin) AS meanOnset, avg(s.durationMin) AS meanDuration,
               count(*) AS nights
        """,
        {"pid": person_id, "minIndex": max(0, day_index - 90), "maxIndex": day_index},
    )
    previous = _q(
        conn,
        "The previous day",
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(pd:Day)-[:NEXT_DAY]->(d:Day {date: $date})
        OPTIONAL MATCH (pd)-[:HAS_HABIT]->(ph:HabitEvent)
        RETURN pd.date AS date, collect(DISTINCT ph.label) AS habits
        """,
        {"pid": person_id, "date": target_date},
    )

    base = (baseline["rows"] or [{}])[0]
    mean_onset = base.get("meanOnset")
    onset = row.get("onsetMin")
    delta = (onset - mean_onset) if (onset is not None and mean_onset is not None) else None
    habits = [item for item in (row.get("habits") or []) if item]
    activities = [item for item in (row.get("activities") or []) if item]
    context = [item for item in (row.get("context") or []) if item]
    prev_habits = ((previous["rows"] or [{}])[0].get("habits") or []) if previous["rows"] else []

    if onset is None:
        answer = f"There is no SleepSession attached to {row.get('date')}, so the graph cannot explain last night's onset."
    else:
        answer = (
            f"On {row.get('date')} you fell asleep at {_clock(onset)} — "
            f"{_delta_word(delta)} ({_clock(mean_onset)} over the previous "
            f"{base.get('nights') or 0} nights). You slept {_duration(row.get('durationMin'))}"
            + (
                f" with self-reported quality {row.get('quality')}/10"
                if row.get("quality") is not None
                else ""
            )
            + "."
        )
        details = []
        if habits:
            details.append(f"The same day's graph has {_join(habits)}.")
        if activities:
            details.append(f"Activity: {_join(activities)}.")
        if context:
            details.append(f"Context tagged on the day: {_join(context)}.")
        if prev_habits:
            details.append(f"The day before, you had {_join(prev_habits)}.")
        if row.get("nextEnergy") is not None:
            details.append(f"Next-day energy was {row.get('nextEnergy')}/10.")
        if details:
            answer += "\n\n" + " ".join(details)
        answer += (
            "\n\nOne night is one observation. The graph shows what happened together; "
            "an experiment is how you would separate them."
        )

    facts = [
        {
            "label": "Sleep onset",
            "value": _clock(onset),
            "sub": _delta_word(delta) if delta is not None else "no baseline",
        },
        {
            "label": "Sleep duration",
            "value": _duration(row.get("durationMin")),
            "sub": f"usual {_duration(base.get('meanDuration'))}",
        },
    ]
    if row.get("quality") is not None:
        facts.append({"label": "Quality", "value": f"{row.get('quality')}/10", "sub": "self-reported"})
    if row.get("energy") is not None:
        facts.append({"label": "Energy", "value": f"{row.get('energy')}/10", "sub": "that morning"})
    if row.get("nextEnergy") is not None:
        facts.append(
            {"label": "Next-day energy", "value": f"{row.get('nextEnergy')}/10", "sub": "the day after"}
        )

    node_ids = [row.get("dayId")] + [item for item in (row.get("habitIds") or []) if item]
    return {
        "intent": "why_day",
        "title": f"What was different on {row.get('date')}",
        "answer": answer,
        "facts": facts,
        "table": None,
        "queries": [day, baseline, previous],
        "nodeIds": [item for item in node_ids if item],
    }


def _habit_sleep(conn: relate.Connection, person_id: str) -> dict[str, Any]:
    query = _q(
        conn,
        "Every day with its sleep and habits (90 days)",
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)
        WHERE d.dayIndex >= $minIndex
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(nd:Day)
        OPTIONAL MATCH (nd)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (nd)-[:HAS_MOOD]->(m:MoodEntry)
        OPTIONAL MATCH (d)-[:HAS_HABIT]->(h:HabitEvent)
        RETURN d.date AS date, s.onsetMin AS onsetMin, s.durationMin AS durationMin,
               m.energy AS energy, h.type AS type, h.label AS label
        """,
        {"pid": person_id, "minIndex": max(0, _max_index(conn, person_id) - 89)},
    )

    days: dict[str, dict[str, Any]] = {}
    for row in query["rows"]:
        if not row.get("date"):
            continue
        entry = days.setdefault(
            row["date"], {"onset": None, "duration": None, "energy": None, "types": set()}
        )
        if row.get("onsetMin") is not None:
            entry["onset"] = row["onsetMin"]
        if row.get("durationMin") is not None:
            entry["duration"] = row["durationMin"]
        if row.get("energy") is not None:
            entry["energy"] = row["energy"]
        if row.get("type"):
            entry["types"].add(row["type"])

    with_sleep = [entry for entry in days.values() if entry["onset"] is not None]
    types = sorted({kind for entry in with_sleep for kind in entry["types"]})

    comparisons = []
    for kind in types:
        inside = [entry for entry in with_sleep if kind in entry["types"]]
        outside = [entry for entry in with_sleep if kind not in entry["types"]]
        if len(inside) < 5 or len(outside) < 5:
            continue
        mean_in = _mean([entry["onset"] for entry in inside])
        mean_out = _mean([entry["onset"] for entry in outside])
        energy_in = _mean([entry["energy"] for entry in inside if entry["energy"] is not None])
        energy_out = _mean([entry["energy"] for entry in outside if entry["energy"] is not None])
        delta = (mean_in - mean_out) if (mean_in is not None and mean_out is not None) else None
        comparisons.append(
            {
                "type": kind,
                "label": _habit_label(kind),
                "days": len(inside),
                "without": len(outside),
                "meanIn": mean_in,
                "meanOut": mean_out,
                "delta": delta,
                "deltaEnergy": (energy_in - energy_out)
                if (energy_in is not None and energy_out is not None)
                else None,
            }
        )
    comparisons.sort(key=lambda item: abs(item["delta"] or 0), reverse=True)

    if not comparisons:
        return _empty(
            "Habit ↔ sleep",
            "There are not yet two groups of at least five nights to compare.",
            [query],
        )

    top = comparisons[0]
    direction = "later" if (top["delta"] or 0) > 0 else "earlier"
    answer = (
        f"Across {len(with_sleep)} nights with sleep data, the clearest habit signal is "
        f"{top['label']}: sleep onset averaged {_clock(top['meanIn'])} on the {top['days']} days "
        f"you logged it, versus {_clock(top['meanOut'])} on the {top['without']} days you did not — "
        f"about {_minutes(top['delta'])} {direction}."
    )
    if top["deltaEnergy"] is not None:
        answer += f" Next-day energy differed by {_signed(top['deltaEnergy'])} points."
    if len(comparisons) > 1:
        answer += (
            f"\n\nThe next strongest is {comparisons[1]['label']} "
            f"({_minutes(comparisons[1]['delta'])} "
            f"{'later' if (comparisons[1]['delta'] or 0) > 0 else 'earlier'})."
        )
    answer += (
        "\n\nThese are group differences, not proof of cause: the habit may be travelling with "
        "stress, travel or late exercise. The graph keeps those context tags so you can test it."
    )

    table = {
        "columns": ["Habit", "Days with", "Onset with", "Days without", "Onset without", "Difference"],
        "rows": [
            [
                item["label"],
                item["days"],
                _clock(item["meanIn"]),
                item["without"],
                _clock(item["meanOut"]),
                f"{_signed(item['delta'], 0)} min",
            ]
            for item in comparisons
        ],
    }
    return {
        "intent": "habit_sleep",
        "title": "Which habits track your sleep",
        "answer": answer,
        "facts": [
            {
                "label": "Nights compared",
                "value": str(len(with_sleep)),
                "sub": "with a sleep session",
            },
            {
                "label": "Habits seen",
                "value": str(len(types)),
                "sub": "types in the window",
            },
            {
                "label": "Strongest signal",
                "value": top["label"],
                "sub": f"{_signed(top['delta'], 0)} min",
            },
        ],
        "table": table,
        "queries": [query],
        "nodeIds": _ids_for_type(conn, top["type"]),
    }


def _mood_energy(conn: relate.Connection, person_id: str) -> dict[str, Any]:
    by_phase = _q(
        conn,
        "Energy, mood and stress by phase",
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)-[:HAS_MOOD]->(m:MoodEntry)
        RETURN coalesce(d.phase, 'unphased') AS phase,
               count(*) AS days,
               avg(m.energy) AS energy, avg(m.mood) AS mood, avg(m.stress) AS stress
        ORDER BY phase
        """,
        {"pid": person_id},
    )
    recent = _q(
        conn,
        "Recent energy, mood and stress",
        """
        MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day)-[:HAS_MOOD]->(m:MoodEntry)
        RETURN d.id AS id, d.date AS date, d.phase AS phase,
               m.energy AS energy, m.mood AS mood, m.stress AS stress
        ORDER BY d.dayIndex DESC
        LIMIT 14
        """,
        {"pid": person_id},
    )
    rows = recent["rows"]
    if not rows and not by_phase["rows"]:
        return _empty("Mood & energy", "There are no mood entries in the graph yet.")

    energies = [row["energy"] for row in rows if row.get("energy") is not None]
    moods = [row["mood"] for row in rows if row.get("mood") is not None]
    stresses = [row["stress"] for row in rows if row.get("stress") is not None]
    mean_energy = _mean(energies)
    mean_mood = _mean(moods)
    mean_stress = _mean(stresses)

    with_energy = [row for row in rows if row.get("energy") is not None]
    best = max(with_energy, key=lambda row: row["energy"]) if with_energy else None
    low = min(with_energy, key=lambda row: row["energy"]) if with_energy else None

    parts: list[str] = []
    if mean_energy is not None:
        tail = f" and stress {mean_stress:.1f}/10" if mean_stress is not None else ""
        mood_bit = f", mood {mean_mood:.1f}/10" if mean_mood is not None else ""
        parts.append(
            f"Over your last {len(rows)} logged days, energy averaged "
            f"{mean_energy:.1f}/10{mood_bit}{tail}."
        )
    if best and low:
        parts.append(
            f"Your highest-energy day was {best['date']} ({best['energy']:.1f}/10); "
            f"your lowest was {low['date']} ({low['energy']:.1f}/10)."
        )
    phases = [row for row in by_phase["rows"] if row.get("energy") is not None]
    if len(phases) > 1:
        ranked = sorted(phases, key=lambda row: row["energy"], reverse=True)
        top, bottom = ranked[0], ranked[-1]
        parts.append(
            f"{_pretty_phase(top['phase']).capitalize()} has the highest average energy "
            f"({top['energy']:.1f}/10 over {top['days']} days); "
            f"{_pretty_phase(bottom['phase'])} the lowest "
            f"({bottom['energy']:.1f}/10 over {bottom['days']} days)."
        )
    parts.append(
        "Energy, mood and stress are self-reported on the same days as sleep, so read these "
        "as within-person trends rather than a comparison with anyone else."
    )

    table = {
        "columns": ["Phase", "Days", "Avg energy", "Avg mood", "Avg stress"],
        "rows": [
            [
                _pretty_phase(row["phase"]),
                row["days"],
                f"{row['energy']:.1f}" if row.get("energy") is not None else "—",
                f"{row['mood']:.1f}" if row.get("mood") is not None else "—",
                f"{row['stress']:.1f}" if row.get("stress") is not None else "—",
            ]
            for row in by_phase["rows"]
        ],
    }
    return {
        "intent": "mood_energy",
        "title": "How your energy, mood and stress are trending",
        "answer": " ".join(parts),
        "facts": [
            {
                "label": "Days in window",
                "value": str(len(rows)),
                "sub": "last 14 with a mood entry",
            },
            {
                "label": "Avg energy",
                "value": f"{mean_energy:.1f}/10" if mean_energy is not None else "—",
                "sub": "self-reported",
            },
            {
                "label": "Avg stress",
                "value": f"{mean_stress:.1f}/10" if mean_stress is not None else "—",
                "sub": "self-reported",
            },
        ],
        "table": table,
        "queries": [by_phase, recent],
        "nodeIds": [row["id"] for row in rows if row.get("id")],
    }


def _max_index(conn: relate.Connection, person_id: str) -> int:
    rows = analytics._rows(
        conn,
        "MATCH (p:Person {id: $pid})-[:HAS_DAY]->(d:Day) RETURN max(d.dayIndex) AS maxIndex",
        {"pid": person_id},
    )
    return (rows[0]["maxIndex"] if rows and rows[0]["maxIndex"] is not None else 0)


def _ids_for_type(conn: relate.Connection, habit_type: str, limit: int = 12) -> list[str]:
    rows = analytics._rows(
        conn,
        """
        MATCH (:Day)-[:HAS_HABIT]->(h:HabitEvent {type: $type})
        RETURN h.id AS id ORDER BY h.id DESC LIMIT $limit
        """,
        {"type": habit_type, "limit": limit},
    )
    return [row["id"] for row in rows if row.get("id")]


def _phase_change(conn: relate.Connection, person_id: str, question: str) -> dict[str, Any]:
    experiment = _experiment_for_question(conn, person_id, question)
    if not experiment:
        return _no_experiment_message(conn, person_id, question, "Phase comparison")
    query = _q(
        conn,
        "Each phase, its days, the following night and check-ins",
        """
        MATCH (e:Experiment {id: $eid})-[:HAS_PHASE]->(p:ExperimentPhase)
        OPTIONAL MATCH (p)-[:INCLUDES_DAY]->(d:Day)
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_MOOD]->(m:MoodEntry)
        OPTIONAL MATCH (c:CheckIn)-[:FOR_DAY]->(d)
        OPTIONAL MATCH (c)-[:FOR_EXPERIMENT]->(e)
        RETURN p.type AS phase, p.startDate AS startDate, p.endDate AS endDate,
               d.id AS dayId, s.onsetMin AS onsetMin, m.energy AS energy,
               c.id AS checkinId, c.status AS checkinStatus
        """,
        {"eid": experiment["id"]},
    )

    phases: dict[str, dict[str, Any]] = {}
    for row in query["rows"]:
        phase = row.get("phase")
        state = phases.setdefault(
            phase,
            {
                "startDate": row.get("startDate"),
                "endDate": row.get("endDate"),
                "onsets": {},
                "energies": {},
                "checkins": {},
            },
        )
        day_id = row.get("dayId")
        if not day_id:
            continue
        if row.get("onsetMin") is not None:
            state["onsets"][day_id] = row["onsetMin"]
        if row.get("energy") is not None:
            state["energies"][day_id] = row["energy"]
        if row.get("checkinId"):
            state["checkins"][row["checkinId"]] = row.get("checkinStatus")

    if "baseline" not in phases or "intervention" not in phases:
        return _empty(
            "Phase comparison",
            f"{experiment['name']} does not have both a baseline and an intervention phase.",
            [query],
        )

    base = phases["baseline"]
    inter = phases["intervention"]
    base_onset = _mean(list(base["onsets"].values()))
    inter_onset = _mean(list(inter["onsets"].values()))
    base_energy = _mean(list(base["energies"].values()))
    inter_energy = _mean(list(inter["energies"].values()))
    delta_onset = (
        (inter_onset - base_onset)
        if (base_onset is not None and inter_onset is not None)
        else None
    )
    delta_energy = (
        (inter_energy - base_energy)
        if (base_energy is not None and inter_energy is not None)
        else None
    )
    adherence = None
    done = skipped = unknown = 0
    if inter["checkins"]:
        statuses = list(inter["checkins"].values())
        done = sum(1 for status in statuses if status == "done")
        skipped = sum(1 for status in statuses if status == "skipped")
        unknown = sum(1 for status in statuses if status == "unknown")
        known = done + skipped
        adherence = done / known if known else None

    answer = (
        f"In “{experiment['name']}”, sleep onset averaged {_clock(base_onset)} across "
        f"{len(base['onsets'])} baseline nights and {_clock(inter_onset)} across "
        f"{len(inter['onsets'])} intervention nights — "
        f"{_minutes(delta_onset)} {'later' if (delta_onset or 0) > 0 else 'earlier'}"
        if delta_onset is not None
        else f"In “{experiment['name']}”, the graph does not have enough sleep data in both phases."
    )
    if delta_energy is not None:
        answer += f". Next-day energy moved from {base_energy:.1f} to {inter_energy:.1f} ({_signed(delta_energy)})."
    if adherence is not None:
        answer += (
            f" {round(adherence * 100)}% of known intervention check-ins were done "
            f"({done} done, {skipped} skipped, {unknown} unknown)."
        )
    answer += (
        "\n\nThe plan was locked before the intervention, which makes this comparison stronger "
        "than a raw correlation. It is still one person in one window, and the context tags in "
        "the intervention still matter."
    )

    table = {
        "columns": ["Phase", "Window", "Nights", "Mean onset", "Mean energy", "Check-ins"],
        "rows": [
            [
                _pretty_phase(name),
                f"{state['startDate']} → {state['endDate']}",
                len(state["onsets"]),
                _clock(_mean(list(state["onsets"].values()))),
                f"{_mean(list(state['energies'].values())):.1f}"
                if state["energies"]
                else "—",
                _checkin_text(state["checkins"]),
            ]
            for name, state in (("baseline", base), ("intervention", inter))
        ],
    }
    return {
        "intent": "phase_change",
        "title": f"Baseline vs intervention · {experiment['name']}",
        "answer": answer,
        "facts": [
            {
                "label": "Sleep onset change",
                "value": f"{_signed(delta_onset, 0)} min",
                "sub": "intervention minus baseline",
            },
            {
                "label": "Energy change",
                "value": _signed(delta_energy),
                "sub": "points, next day",
            },
            {
                "label": "Adherence",
                "value": "—" if adherence is None else f"{round(adherence * 100)}%",
                "sub": "check-ins marked done",
            },
        ],
        "table": table,
        "queries": [query],
        "nodeIds": [experiment["id"]],
    }


def _support_insight(conn: relate.Connection, person_id: str) -> dict[str, Any]:
    insights = analytics._rows(
        conn,
        """
        MATCH (p:Person {id: $pid})-[:HAS_INSIGHT]->(i:Insight)
        RETURN i.id AS id, i.summary AS summary, i.claimType AS claimType,
               i.createdAt AS createdAt
        ORDER BY i.createdAt DESC
        """,
        {"pid": person_id},
    )
    if not insights:
        return _empty("Evidence lineage", "There is no stored insight to trace yet.")
    insight = next(
        (item for item in insights if item.get("claimType") == "association"), insights[0]
    )
    query = _q(
        conn,
        "The evidence window and every day inside it",
        """
        MATCH (i:Insight {id: $iid})-[:SUPPORTED_BY]->(w:EvidenceWindow)-[:CONTAINS]->(d:Day)
        OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
        OPTIONAL MATCH (d)-[:HAS_HABIT]->(h:HabitEvent)
        RETURN w.id AS window, w.startDate AS startDate, w.endDate AS endDate,
               w.sampleSize AS sampleSize, d.date AS date, s.onsetMin AS onsetMin,
               collect(DISTINCT h.type) AS types
        """,
        {"iid": insight["id"]},
    )

    by_day: dict[str, dict[str, Any]] = {}
    for row in query["rows"]:
        if not row.get("date"):
            continue
        entry = by_day.setdefault(row["date"], {"onset": None, "types": set()})
        if row.get("onsetMin") is not None:
            entry["onset"] = row["onsetMin"]
        for kind in row.get("types") or []:
            entry["types"].add(kind)

    with_sleep = [entry for entry in by_day.values() if entry["onset"] is not None]
    caffeine = [entry for entry in with_sleep if "afternoon_caffeine" in entry["types"]]
    other = [entry for entry in with_sleep if "afternoon_caffeine" not in entry["types"]]
    window = (query["rows"] or [{}])[0]

    answer = insight.get("summary") or "This insight has no summary."
    if caffeine and other:
        answer += (
            f"\n\nBehind it: {len(with_sleep)} nights with sleep data inside the window "
            f"{window.get('startDate')} → {window.get('endDate')}. "
            f"{len(caffeine)} had afternoon caffeine and averaged {_clock(_mean([e['onset'] for e in caffeine]))}; "
            f"{len(other)} did not and averaged {_clock(_mean([e['onset'] for e in other]))}."
        )
    answer += (
        "\n\nEvery number above comes from Day nodes connected to the EvidenceWindow, not from "
        "a summary table. Missing days are kept as missing rather than filled in."
    )

    table = {
        "columns": ["Group", "Nights", "Mean onset", "Difference"],
        "rows": [
            [
                "afternoon caffeine",
                len(caffeine),
                _clock(_mean([e["onset"] for e in caffeine])),
                f"{_signed(_mean([e['onset'] for e in caffeine]) - _mean([e['onset'] for e in other]), 0)} min"
                if caffeine and other
                else "—",
            ],
            [
                "no afternoon caffeine",
                len(other),
                _clock(_mean([e["onset"] for e in other])),
                "baseline",
            ],
        ],
    }
    return {
        "intent": "support_insight",
        "title": "Where this claim comes from",
        "answer": answer,
        "facts": [
            {
                "label": "Evidence window",
                "value": str(window.get("sampleSize") or len(with_sleep)),
                "sub": f"{window.get('startDate')} → {window.get('endDate')}",
            },
            {"label": "Nights traced", "value": str(len(with_sleep)), "sub": "through Day nodes"},
            {
                "label": "With caffeine",
                "value": str(len(caffeine)),
                "sub": "afternoon",
            },
        ],
        "table": table,
        "queries": [query],
        "nodeIds": [insight["id"]],
    }


def _confounders_experiment(
    conn: relate.Connection, person_id: str, question: str
) -> dict[str, Any]:
    experiment = _experiment_for_question(conn, person_id, question)
    if not experiment:
        return _no_experiment_message(conn, person_id, question, "Confounder check")
    query = _q(
        conn,
        "Context tags attached to each phase",
        """
        MATCH (e:Experiment {id: $eid})-[:HAS_PHASE]->(p:ExperimentPhase)<-[:AFFECTS]-(c:Confounder)
        RETURN p.type AS phase, c.name AS name, c.label AS label
        ORDER BY p.type, c.name
        """,
        {"eid": experiment["id"]},
    )
    grouped: dict[str, list[str]] = {}
    for row in query["rows"]:
        grouped.setdefault(row.get("phase") or "unknown", []).append(row.get("label") or row.get("name"))

    if not grouped:
        answer = (
            f"No Confounder is attached to “{experiment['name']}”. That does not mean none happened — "
            "it means none was tagged, which is itself a reason to keep the result modest."
        )
    else:
        parts = [f"{_pretty_phase(name)}: {_join(sorted(set(values)))}" for name, values in grouped.items()]
        answer = (
            f"In “{experiment['name']}”, the graph attaches context to "
            + "; ".join(parts)
            + ". These are the competing explanations to keep in view before treating the "
            "phase difference as the effect of the behaviour alone."
        )
        answer += (
            "\n\nThey are reasons to slow down interpretation, not reasons to discard the result. "
            "The next experiment can reduce them by avoiding travel or illness windows, or by "
            "recording severity rather than a yes/no tag."
        )

    table = {
        "columns": ["Phase", "Context tags"],
        "rows": [
            [_pretty_phase(phase), _join(sorted(set(values))) or "—"]
            for phase, values in grouped.items()
        ],
    }
    return {
        "intent": "confounders_experiment",
        "title": f"What else was going on · {experiment['name']}",
        "answer": answer,
        "facts": [
            {"label": "Phases", "value": str(len(grouped)), "sub": "with context tags"},
            {
                "label": "Tags",
                "value": str(sum(len(set(values)) for values in grouped.values())),
                "sub": "distinct in this experiment",
            },
        ],
        "table": table if grouped else None,
        "queries": [query],
        "nodeIds": [experiment["id"]],
    }


def _what_next(conn: relate.Connection, person_id: str) -> dict[str, Any]:
    untested = _q(
        conn,
        "Hypotheses that no experiment tests yet",
        """
        MATCH (p:Person {id: $pid})-[:HAS_HYPOTHESIS]->(h:Hypothesis)
        WHERE NOT EXISTS { MATCH (:Experiment)-[:TESTS]->(h) }
        RETURN h.id AS id, h.statement AS statement, h.status AS status,
               h.createdAt AS createdAt
        ORDER BY h.createdAt
        """,
        {"pid": person_id},
    )
    ranked = analytics.what_to_test_next(conn, person_id)
    screen = _q(
        conn,
        "Late-screen nights already logged",
        """
        MATCH (:Day)-[:HAS_HABIT]->(h:HabitEvent {type: 'late_screen'})
        RETURN count(h) AS nights
        """,
    )
    nights = (screen["rows"] or [{}])[0].get("nights") or 0

    if not ranked:
        return _empty(
            "Next experiment",
            "Every current hypothesis already has an experiment attached. The graph needs a new "
            "question before it can recommend one.",
            [untested, screen],
        )

    top = ranked[0]
    statement = top.get("statement") or ""
    lowered = statement.lower()
    if "screen" in lowered:
        behaviour = "No screens after 22:00"
    elif "walk" in lowered:
        behaviour = "Walk for 20–40 minutes after 19:00"
    elif "caffeine" in lowered:
        behaviour = "No caffeine after 14:00"
    else:
        behaviour = statement

    reasons = top.get("reasons") or []
    answer = f"The strongest untested candidate is: “{statement}”\n\n"
    if reasons:
        answer += f"It ranks first because {_join(reasons)}. "
    answer += (
        f"A practical design: a 7-day baseline, then a 14-day intervention — {behaviour} — "
        "with sleep onset as the primary outcome and next-day energy as the secondary. Keep "
        "stress, travel, illness and late exercise as context tags so the result is honest."
    )
    table = {
        "columns": ["Hypothesis", "Status", "Why it ranks here"],
        "rows": [
            [item.get("statement"), item.get("status"), "; ".join(item.get("reasons") or []) or "—"]
            for item in ranked[:4]
        ],
    }
    return {
        "intent": "what_next",
        "title": "What the graph suggests testing next",
        "answer": answer,
        "facts": [
            {"label": "Untested", "value": str(len(ranked)), "sub": "hypotheses"},
            {"label": "Late-screen nights", "value": str(nights), "sub": "already logged"},
            {"label": "Suggested run", "value": "7 + 14", "sub": "baseline + intervention days"},
        ],
        "table": table,
        "queries": [untested, screen],
        "nodeIds": [top.get("id")] if top.get("id") else [],
    }


def _empty(
    title: str, message: str, queries: list[dict] | None = None
) -> dict[str, Any]:
    return {
        "intent": "empty",
        "title": title,
        "answer": message,
        "facts": [],
        "table": None,
        "queries": queries or [],
        "nodeIds": [],
    }


# --------------------------------------------------------------------------
# optional LLM layer
# --------------------------------------------------------------------------


SYSTEM_PROMPT = (
    "You are the explanation layer of WellLoop, a personal wellness experiment app built on "
    "a local Neo4j Relate graph. You receive a JSON object with a deterministic answer that "
    "was already computed from the graph. Rewrite it in calm, plain English for the person "
    "who logged the data. Use only the numbers in the JSON. Do not add advice, diagnoses, "
    "causes, or new facts. Do not claim causation. Keep it to 2-4 short sentences and do not "
    "mention JSON. If the answer is empty, say so plainly."
)


def _explain(context: dict[str, Any], settings: Any) -> dict[str, Any]:
    """Rewrite the deterministic answer with the configured OpenCode model."""
    from . import ai

    info = ai.status(settings, probe=True)
    if not info.get("available"):
        return {
            "used": False,
            "provider": info.get("provider", "none"),
            "model": info.get("model", ""),
            "reason": info.get("reason") or "OpenCode model unavailable",
        }
    out = ai.complete(SYSTEM_PROMPT, json.dumps(context, ensure_ascii=False), settings)
    if out.get("used"):
        return {
            "used": True,
            "provider": out.get("provider", info.get("provider", "")),
            "model": out.get("model", info.get("model", "")),
            "text": out.get("text", ""),
        }
    return {
        "used": False,
        "provider": out.get("provider", info.get("provider", "")),
        "model": out.get("model", info.get("model", "")),
        "reason": out.get("reason") or "OpenCode returned no text",
    }


# --------------------------------------------------------------------------
# entry point
# --------------------------------------------------------------------------


def answer(
    conn: relate.Connection,
    person_id: str,
    question: str,
    intent: str | None = None,
    settings: Any = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    question = (question or "").strip()
    chosen = route(question, intent)

    if chosen == "why_day":
        result = _why_day(conn, person_id, question)
    elif chosen == "phase_change":
        result = _phase_change(conn, person_id, question)
    elif chosen == "support_insight":
        result = _support_insight(conn, person_id)
    elif chosen == "confounders_experiment":
        result = _confounders_experiment(conn, person_id, question)
    elif chosen == "what_next":
        result = _what_next(conn, person_id)
    elif chosen == "habit_sleep":
        result = _habit_sleep(conn, person_id)
    elif chosen == "mood_energy":
        result = _mood_energy(conn, person_id)
    else:
        result = _habit_sleep(conn, person_id)

    result["question"] = question
    result["intentLabel"] = INTENT_LABELS.get(result["intent"], "Investigation")
    result["ms"] = round((time.perf_counter() - started) * 1000, 2)

    if settings is not None:
        result["llm"] = _explain(
            {
                "question": question,
                "intent": result["intent"],
                "deterministic_answer": result["answer"],
                "facts": result["facts"],
                "table": result["table"],
            },
            settings,
        )
    else:
        result["llm"] = {
            "used": False,
            "provider": "none",
            "model": "",
            "reason": "no OpenCode model configured",
        }
    return result
