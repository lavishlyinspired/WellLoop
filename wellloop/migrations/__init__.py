"""Additive, versioned schema migrations.

Rules (from the 2.0 plan):

- a version is recorded in ``(:SchemaVersion {id: 'wellloop'})``;
- migrations are additive and re-runnable (``IF NOT EXISTS`` everywhere);
- a backup is taken before the first migration on a file;
- node and relationship counts are compared before and after;
- the committed demo store stays reproducible because the migration only adds
  constraint declarations, never data.

The app applies pending migrations on startup. Nothing here touches data, so a
store created by any earlier version keeps every id, relationship and property.
"""
from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any

from ..store import split_statements

SCHEMA_VERSION = 2
SCHEMA_ID = "wellloop"
MIGRATIONS: list[tuple[int, str]] = [(2, "0002_investigations.cypher")]
HERE = Path(__file__).resolve().parent


def _rows(conn: Any, cypher: str, params: dict | None = None) -> list[dict]:
    result = conn.execute(cypher, params or {})
    if isinstance(result, list):
        return result
    fetched = result.fetchall() if hasattr(result, "fetchall") else list(result)
    return [dict(row) for row in fetched]


def fingerprint(conn: Any) -> dict:
    """Counts of user data only; schema bookkeeping nodes are excluded."""
    totals = _rows(
        conn,
        "MATCH (n) WHERE NOT n:SchemaVersion RETURN count(n) AS nodes",
    )[0]
    rels = _rows(conn, "MATCH ()-[r]->() RETURN count(r) AS relationships")[0]
    labels = _rows(
        conn,
        "MATCH (n) WHERE NOT n:SchemaVersion RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label",
    )
    return {
        "nodes": totals["nodes"],
        "relationships": rels["relationships"],
        "labels": {row["label"]: row["n"] for row in labels},
    }


def current_version(conn: Any) -> int:
    rows = _rows(conn, "MATCH (s:SchemaVersion {id: $id}) RETURN s.version AS version", {"id": SCHEMA_ID})
    return int(rows[0]["version"]) if rows and rows[0]["version"] is not None else 1


def backup(path: Path) -> Path | None:
    """Copy the store once before the first migration. Never overwrite a backup."""
    path = Path(path)
    if not path.exists():
        return None
    target = path.with_name(f"{path.name}.v1-backup")
    if target.exists():
        return target
    shutil.copy2(path, target)
    return target


def apply(conn: Any, store_path: Path | None = None) -> dict:
    """Apply pending migrations. Safe to call on every start."""
    from_version = current_version(conn)
    if from_version >= SCHEMA_VERSION:
        return {"from": from_version, "to": from_version, "applied": [], "skipped": True}

    backup_path = backup(store_path) if store_path else None
    before = fingerprint(conn)
    applied: list[int] = []

    for version, filename in sorted(MIGRATIONS):
        if version <= from_version:
            continue
        text = (HERE / filename).read_text(encoding="utf-8")
        for statement in split_statements(text):
            conn.execute(statement)
        applied.append(version)

    conn.execute(
        """
        MERGE (s:SchemaVersion {id: $id})
        SET s.version = $version, s.updatedAt = $at
        """,
        {"id": SCHEMA_ID, "version": SCHEMA_VERSION, "at": time.strftime("%Y-%m-%dT%H:%M:%S")},
    )
    after = fingerprint(conn)

    lost_labels = {
        label: (before["labels"].get(label, 0), after["labels"].get(label, 0))
        for label in before["labels"]
        if after["labels"].get(label, 0) < before["labels"].get(label, 0)
    }
    if before["nodes"] != after["nodes"] or before["relationships"] != after["relationships"]:
        raise RuntimeError(
            "migration changed existing data: "
            f"nodes {before['nodes']}->{after['nodes']}, "
            f"relationships {before['relationships']}->{after['relationships']}"
        )

    return {
        "from": from_version,
        "to": SCHEMA_VERSION,
        "applied": applied,
        "policy": "additive only; ids, relationships and properties untouched",
        "before": before,
        "after": after,
        "backup": str(backup_path) if backup_path else None,
        "lostLabels": lost_labels,
    }
