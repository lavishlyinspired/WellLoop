"""Typed state for the investigation workflow.

The state holds references, tool outcomes and summaries — not a copy of the
person's data. Tool payloads are trimmed before they land here.
"""
from __future__ import annotations

from typing import Any, TypedDict


class InvestigationState(TypedDict, total=False):
    question: str
    person_id: str
    outcome: str
    window_days: int
    context: dict[str, Any]
    plan: list[dict[str, Any]]
    notes: list[str]
    steps: list[dict[str, Any]]
    trace: list[dict[str, Any]]
    assessment: dict[str, Any]
    evidence: list[dict[str, Any]]
    loops: int
    insufficient: bool
    answer: dict[str, Any]
    investigation_id: str
    memoryStored: bool


class AgentContext(TypedDict):
    store: Any
    person_id: str
    provider: Any
    max_steps: int
    max_loops: int
