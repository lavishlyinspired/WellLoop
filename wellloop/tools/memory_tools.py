"""Longitudinal memory tools: what has already been investigated."""
from __future__ import annotations

from typing import Any

from .. import memory
from . import ToolSpec, connection, register


def recall_investigations(store: Any, person_id: str, args: dict) -> dict:
    conn = connection(store)
    question = str(args.get("question") or "")
    limit = int(args.get("limit") or 3)
    if question:
        rows = memory.search(conn, person_id, question, limit=limit)
        mode = "keyword-overlap"
    else:
        rows = memory.recent(conn, person_id, limit=limit)
        mode = "recent"
    return {"mode": mode, "count": len(rows), "investigations": rows}


register(
    ToolSpec(
        name="recall_investigations",
        version="1.0.0",
        access="read",
        description=(
            "Previously stored investigations, matched by keyword overlap with the "
            "current question (or the most recent ones when no question is given)."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 5},
            },
            "additionalProperties": False,
        },
        handler=recall_investigations,
    )
)
