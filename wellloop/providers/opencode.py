"""OpenCode adapter for the agent: plan refinement and prose only.

Both calls are optional. On any failure they return None and the deterministic
path continues, which is the same contract the rest of WellLoop uses.
"""
from __future__ import annotations

import json
import re
from typing import Any

from .. import ai
from .base import Provider

PLAN_SYSTEM = (
    "You are a planning function inside a personal wellness app. You receive a "
    "question, the person's data coverage, the available read-only tools and a "
    "draft plan. Reply with JSON only: "
    '{"steps":[{"tool":"<name>","args":{},"why":"<short>"}],"note":"<short>"}. '
    "Use only the listed tools. Never invent numbers, dates or data. Keep at most "
    "6 steps. Prefer fewer steps when the draft is already sufficient."
)

ANSWER_SYSTEM = (
    "You rewrite a deterministic wellness analysis for one person. Use ONLY the "
    "numbers and dates in the JSON you are given, keeping every number identical. "
    "Never diagnose, never claim causation, never invent data. Write at most 110 "
    "words, plain prose, no lists, no markdown."
)


def _json_block(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text or "", re.DOTALL)
    if not match:
        return None
    try:
        payload = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


class OpenCodeProvider:
    name = "opencode"

    def __init__(self, settings: Any = None):
        self.settings = settings

    def refine_plan(
        self, question: str, context: dict, catalog: list[dict], draft: list[dict]
    ) -> dict | None:
        prompt = json.dumps(
            {
                "question": question,
                "coverage": context.get("coverage"),
                "windowDays": context.get("windowDays"),
                "tools": [
                    {"name": item["name"], "access": item["access"], "description": item["description"]}
                    for item in catalog
                ],
                "draft": draft,
            },
            ensure_ascii=False,
        )
        result = ai.complete(system=PLAN_SYSTEM, prompt=prompt, settings=self.settings)
        if not result.get("used"):
            return None
        payload = _json_block(result.get("text", ""))
        if not payload or not isinstance(payload.get("steps"), list):
            return None

        allowed = {item["name"] for item in catalog}
        steps = []
        for raw in payload["steps"][:6]:
            if not isinstance(raw, dict):
                continue
            tool = str(raw.get("tool") or "")
            if tool not in allowed:
                continue
            args = raw.get("args") if isinstance(raw.get("args"), dict) else {}
            steps.append({"tool": tool, "args": args, "why": str(raw.get("why") or "")[:120]})
        if not steps:
            return None
        return {"steps": steps, "note": str(payload.get("note") or "")[:200]}

    def rewrite_answer(self, answer: dict) -> str | None:
        payload = {
            "title": answer.get("title"),
            "summary": answer.get("summary"),
            "claims": [
                {"text": claim.get("text"), "kind": claim.get("kind"), "n": claim.get("n")}
                for claim in answer.get("claims", [])
            ],
            "limits": answer.get("limits"),
            "next": answer.get("next"),
        }
        result = ai.complete(
            system=ANSWER_SYSTEM,
            prompt=json.dumps(payload, ensure_ascii=False),
            settings=self.settings,
        )
        if not result.get("used"):
            return None
        text = str(result.get("text") or "").strip()
        return text[:1200] or None
