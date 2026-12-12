"""Canonical fingerprints for a Relate graph.

Relate names its internal Parquet segments with random hashes, so rebuilding a
store from the same inputs does not produce the same bytes. The graph *content*
is deterministic, though, and that is what this module hashes: every node and
relationship, sorted, with properties serialised stably.

Use it to verify that `examples/demo.rl` matches a fresh build of the seed
generator (see `scripts/verify_sample.py`).
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from typing import Any

import relate


def _stable(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def _node_key(labels: list[str], props: dict) -> str:
    if props.get("id") is not None:
        return str(props["id"])
    return _stable({"labels": sorted(labels), "props": props})


BOOKKEEPING_LABELS = ("SchemaVersion",)


def graph_fingerprint(conn: relate.Connection) -> dict[str, Any]:
    """Return a stable hash, counts and label histogram for the whole graph.

    Bookkeeping nodes written by the migration runner are excluded: they record
    which migrations have been applied, not the demo data, so opening a store
    must not change its fingerprint.
    """
    where = " AND ".join(f"NOT n:{label}" for label in BOOKKEEPING_LABELS)
    node_rows = [
        dict(row)
        for row in conn.execute(
            f"MATCH (n) WHERE {where} "
            "RETURN labels(n) AS labels, properties(n) AS props"
        ).fetchall()
    ]

    nodes: list[dict] = []
    labels_seen: Counter[str] = Counter()
    for row in node_rows:
        labels = sorted(row["labels"] or [])
        props = row["props"] or {}
        labels_seen[",".join(labels) or "Node"] += 1
        nodes.append(
            {
                "key": _node_key(labels, props),
                "labels": labels,
                "props": props,
            }
        )

    rel_rows = [
        dict(row)
        for row in conn.execute(
            """
            MATCH (a)-[r]->(b)
            WHERE NOT a:SchemaVersion AND NOT b:SchemaVersion
            RETURN labels(a) AS al, properties(a) AS ap,
                   labels(b) AS bl, properties(b) AS bp,
                   type(r) AS type, properties(r) AS props
            """
        ).fetchall()
    ]
    relationships = [
        {
            "source": _node_key(sorted(row["al"] or []), row["ap"] or {}),
            "target": _node_key(sorted(row["bl"] or []), row["bp"] or {}),
            "type": row["type"],
            "props": row["props"] or {},
        }
        for row in rel_rows
    ]

    nodes.sort(key=lambda n: (n["key"], _stable(n["labels"]), _stable(n["props"])))
    relationships.sort(
        key=lambda r: (r["source"], r["type"], r["target"], _stable(r["props"]))
    )

    payload = {"nodes": nodes, "relationships": relationships}
    digest = hashlib.sha256(_stable(payload).encode("utf-8")).hexdigest()
    return {
        "sha256": digest,
        "nodes": len(nodes),
        "relationships": len(relationships),
        "labels": dict(sorted(labels_seen.items())),
    }
