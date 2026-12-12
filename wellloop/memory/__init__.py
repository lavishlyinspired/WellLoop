"""Longitudinal memory: what the assistant has already investigated.

Stored in the additive ``Investigation`` node (schema v2) rather than in process
state, so a question asked yesterday can still cite yesterday's answer.
"""
from __future__ import annotations

import json
import re
import time
import uuid
from typing import Any


def _rows(conn: Any, cypher: str, params: dict | None = None) -> list[dict]:
    result = conn.execute(cypher, params or {})
    if isinstance(result, list):
        return result
    fetched = result.fetchall() if hasattr(result, "fetchall") else list(result)
    return [dict(row) for row in fetched]


def record(conn: Any, person_id: str, result: dict) -> str | None:
    """Persist one investigation. Returns the id, or None if the schema is absent."""
    investigation_id = result.get("investigationId") or uuid.uuid4().hex[:12]
    answer = result.get("answer") or {}
    try:
        _rows(
            conn,
            """
            MERGE (i:Investigation {id: $id})
            SET i.question = $question,
                i.summary = $summary,
                i.outcome = $outcome,
                i.windowDays = $window,
                i.framework = $framework,
                i.claimCount = $claims,
                i.insufficient = $insufficient,
                i.tools = $tools,
                i.createdAt = $at
            WITH i
            MATCH (p:Person {id: $pid})
            MERGE (p)-[:INVESTIGATED]->(i)
            """,
            {
                "id": investigation_id,
                "pid": person_id,
                "question": result.get("question") or "",
                "summary": answer.get("summary") or "",
                "outcome": result.get("outcome") or "",
                "window": int(result.get("windowDays") or 0),
                "framework": result.get("framework") or "",
                "claims": len(answer.get("claims") or []),
                "insufficient": bool(answer.get("insufficient")),
                "tools": [step.get("tool") for step in result.get("steps") or []],
                "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            },
        )
    except Exception as error:  # noqa: BLE001 - memory must never break an answer
        import logging

        logging.getLogger(__name__).warning("investigation not stored: %s", error)
        return None
    return investigation_id


def recent(conn: Any, person_id: str, limit: int = 5) -> list[dict]:
    try:
        rows = _rows(
            conn,
            """
            MATCH (p:Person {id: $pid})-[:INVESTIGATED]->(i:Investigation)
            RETURN i.id AS id, i.question AS question, i.summary AS summary,
                   i.outcome AS outcome, i.windowDays AS windowDays,
                   i.framework AS framework, i.claimCount AS claimCount,
                   i.insufficient AS insufficient, i.tools AS tools,
                   i.createdAt AS createdAt
            ORDER BY i.createdAt DESC
            LIMIT $limit
            """,
            {"pid": person_id, "limit": int(limit)},
        )
    except Exception:  # noqa: BLE001
        return []
    return rows


def _tokens(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z]{4,}", (text or "").lower())}


def search(conn: Any, person_id: str, question: str, limit: int = 3) -> list[dict]:
    """Keyword overlap over recent investigations; an honest, offline retriever."""
    wanted = _tokens(question)
    scored = []
    for item in recent(conn, person_id, limit=40):
        overlap = len(wanted & _tokens(f"{item.get('question')} {item.get('summary')}"))
        if overlap:
            scored.append((overlap, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        {
            "id": item["id"],
            "question": item["question"],
            "summary": item["summary"],
            "outcome": item["outcome"],
            "createdAt": item["createdAt"],
            "overlap": overlap,
        }
        for overlap, item in scored[:limit]
    ]


def store_proposal_payload(design: dict) -> str:
    return json.dumps(design, ensure_ascii=False, separators=(",", ":"))
