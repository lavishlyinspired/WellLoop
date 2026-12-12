"""Retrieval tool: nearest habit events by embedding similarity."""
from __future__ import annotations

from typing import Any

from .. import analytics, embeddings
from . import ToolSpec, connection, register


def semantic_search(store: Any, person_id: str, args: dict) -> dict:
    query = str(args.get("q") or "")
    limit = int(args.get("limit") or 5)
    hits = analytics.semantic_search(connection(store), query, limit=limit)
    provider = embeddings.choose()
    return {
        "query": query,
        "provider": provider.name,
        "count": len(hits),
        "hits": hits,
        "note": "similarity is wording-based unless a pretrained provider is configured",
    }


register(
    ToolSpec(
        name="semantic_search",
        version="1.0.0",
        access="read",
        description=(
            "Find habit events whose wording is closest to a query, using the "
            "offline hashed-trigram embedding (or a configured pretrained model)."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "q": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 10},
            },
            "required": ["q"],
            "additionalProperties": False,
        },
        handler=semantic_search,
    )
)
