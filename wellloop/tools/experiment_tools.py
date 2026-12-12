"""Experiment tools: rank what to test next and draft a proposal.

Nothing here writes. ``design_experiment`` returns a proposal that a human must
approve before the app creates anything.
"""
from __future__ import annotations

from typing import Any

from .. import approvals, analytics
from . import ToolSpec, connection, register


def _outcome_for(text: str) -> str:
    lowered = text.lower()
    if "energy" in lowered or "tired" in lowered or "fatigue" in lowered:
        return "energy"
    if "sleep" in lowered or "caffeine" in lowered or "insomnia" in lowered:
        return "sleep_onset_min"
    return "energy"


def _behaviour_for(text: str) -> str:
    lowered = text.lower()
    if "caffeine" in lowered or "coffee" in lowered:
        return "no caffeine after 14:00"
    if "walk" in lowered:
        return "a 20-40 minute walk after 19:00"
    if "screen" in lowered:
        return "no screens after 22:00"
    return "one small change to the habit named in the hypothesis"


def recommend_next_experiment(store: Any, person_id: str, args: dict) -> dict:
    limit = int(args.get("limit") or 3)
    rows = analytics.what_to_test_next(connection(store), person_id)
    ranked = []
    for row in rows[:limit]:
        statement = str(row.get("statement") or row.get("id") or "hypothesis")
        ranked.append(
            {
                "id": row.get("id"),
                "statement": statement,
                "status": row.get("status"),
                "outcome": _outcome_for(statement),
                "behaviour": _behaviour_for(statement),
                "why": row.get("reason") or row.get("source") or "untested in this graph",
            }
        )
    return {
        "candidates": ranked,
        "count": len(ranked),
        "note": "a hypothesis is not evidence; each candidate still needs a locked plan",
    }


def design_experiment(store: Any, person_id: str, args: dict) -> dict:
    hypothesis = str(args.get("hypothesis") or "").strip()
    behaviour = str(args.get("behaviour") or "").strip() or _behaviour_for(hypothesis)
    outcome = _outcome_for(hypothesis)
    baseline = int(args.get("baseline_days") or 14)
    intervention = int(args.get("intervention_days") or 21)
    name = hypothesis[:80] or behaviour[:80]
    design = {
        "name": name,
        "hypothesis": hypothesis,
        "behaviour": behaviour,
        "baselineDays": baseline,
        "interventionDays": intervention,
        "primaryOutcome": outcome,
        "secondaryOutcome": "energy",
        "confounders": [],
    }
    proposal = approvals.create(connection(store), person_id, design)
    return {
        "kind": "proposal",
        "proposalId": proposal.get("id"),
        "status": proposal.get("status"),
        "requiresApproval": True,
        "created": False,
        "design": design,
        "guards": [
            "at least 5 logged nights per phase",
            "confounders recorded on the day they happen",
            "the analysis plan is locked before the first intervention day",
        ],
        "note": (
            "A pending proposal is saved. Nothing is created until a person approves it; "
            "approval creates the experiment and writes an audit event."
        ),
    }


register(
    ToolSpec(
        name="recommend_next_experiment",
        version="1.0.0",
        access="read",
        description=(
            "Rank untested hypotheses already in the graph, with the outcome and "
            "behaviour a test would need."
        ),
        input_schema={
            "type": "object",
            "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 5}},
            "additionalProperties": False,
        },
        handler=recommend_next_experiment,
    )
)

register(
    ToolSpec(
        name="design_experiment",
        version="1.0.0",
        access="proposal",
        description=(
            "Draft a two-phase experiment proposal for a hypothesis. Returns a plan "
            "only; never creates the experiment."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "hypothesis": {"type": "string"},
                "behaviour": {"type": "string"},
                "baseline_days": {"type": "integer", "minimum": 7, "maximum": 60},
                "intervention_days": {"type": "integer", "minimum": 7, "maximum": 90},
            },
            "required": ["hypothesis"],
            "additionalProperties": False,
        },
        handler=design_experiment,
    )
)
