"""Export a Relate store as the JSON payload the browser WASM page loads.

The WebAssembly build cannot open a ``.rl`` file, so the page creates the schema
and inserts every node and relationship with batched ``UNWIND ... CREATE``. This
module is shared by ``scripts/build_try_demo.py`` (which writes the committed
snapshot) and by the ``/api/run/graph`` endpoint (which serves the live store).
"""
from __future__ import annotations

from typing import Any, Callable

from .store import SCHEMA_PATH, split_statements

Executor = Callable[[str], list[dict[str, Any]]]

NODES_QUERY = (
    "MATCH (n) WHERE NOT n:SchemaVersion "
    "RETURN id(n) AS id, labels(n) AS labels, properties(n) AS props "
    "ORDER BY id(n)"
)
EDGES_QUERY = (
    "MATCH (a)-[r]->(b) RETURN id(a) AS a, id(b) AS b, type(r) AS type, "
    "properties(r) AS props ORDER BY id(r)"
)


def _whole_floats(props: dict) -> list[str]:
    return sorted(key for key, value in props.items() if isinstance(value, float) and value.is_integer())


def export_payload(
    execute: Executor,
    source_label: str,
    schema_text: str | None = None,
) -> dict:
    """Build the payload from any executor returning rows as dicts."""
    schema = split_statements(schema_text) if schema_text is not None else split_statements(
        SCHEMA_PATH.read_text(encoding="utf-8")
    )

    nodes: list[list] = []
    relationships: list[list] = []
    floats: dict[str, list] = {"nodes": [], "relationships": []}
    ids: dict[int, int] = {}

    for row in execute(NODES_QUERY):
        index = ids[int(row["id"])] = len(ids)
        nodes.append([index, sorted(row["labels"]), row["props"]])
        floats["nodes"] += [[index, key] for key in _whole_floats(row["props"])]

    for row in execute(EDGES_QUERY):
        start = ids.get(int(row["a"]))
        end = ids.get(int(row["b"]))
        if start is None or end is None:
            continue
        relationships.append([start, end, row["type"], row["props"]])
        floats["relationships"] += [
            [start, end, row["type"], key] for key in _whole_floats(row["props"])
        ]

    return {
        "source": source_label,
        "schema": schema,
        "nodeCount": len(nodes),
        "relationshipCount": len(relationships),
        "nodes": nodes,
        "relationships": relationships,
        "floats": floats,
    }
