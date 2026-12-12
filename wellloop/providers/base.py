"""Model provider interface for the investigation agent.

The agent must work without a model. A provider may *refine* a plan or *rewrite*
prose, but it never supplies numbers, never sees the whole store, and cannot
introduce a tool that is not in the catalog.
"""
from __future__ import annotations

from typing import Any, Protocol


class Provider(Protocol):
    name: str

    def refine_plan(
        self, question: str, context: dict, catalog: list[dict], draft: list[dict]
    ) -> dict | None:
        """Return {"steps": [...], "note": str} or None to keep the draft."""

    def rewrite_answer(self, answer: dict) -> str | None:
        """Return prose for an already-computed answer, or None."""


class DeterministicProvider:
    """No model. The planner's rules are the whole story."""

    name = "deterministic"

    def refine_plan(
        self, question: str, context: dict, catalog: list[dict], draft: list[dict]
    ) -> dict | None:
        return None

    def rewrite_answer(self, answer: dict) -> str | None:
        return None
