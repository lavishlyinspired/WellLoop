from __future__ import annotations

import shutil
import threading
from pathlib import Path

import relate

SCHEMA_PATH = Path(__file__).with_name("schema.cypher")


def split_statements(text: str) -> list[str]:
    """Split a Cypher file on semicolons, dropping // comments and blanks."""
    cleaned: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        cleaned.append(line)
    statements: list[str] = []
    for chunk in "\n".join(cleaned).split(";"):
        statement = chunk.strip()
        if statement:
            statements.append(statement)
    return statements


def reset_store(path: Path) -> None:
    """Remove a store and any sidecar files so a sample build is reproducible."""
    path = Path(path)
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)
    for suffix in ("-wal", "-shm"):
        Path(str(path) + suffix).unlink(missing_ok=True)


def connect(path: Path) -> relate.Connection:
    path = Path(path)
    if path.parent != Path("."):
        path.parent.mkdir(parents=True, exist_ok=True)
    return relate.connect(str(path))


def apply_schema(conn: relate.Connection, schema_path: Path = SCHEMA_PATH) -> None:
    for statement in split_statements(schema_path.read_text()):
        conn.execute(statement)


def open_store(path: Path) -> relate.Connection:
    conn = connect(path)
    apply_schema(conn)
    return conn


class Store:
    """One process owns the store; every statement goes through this lock."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.RLock()
        self._conn = open_store(self.path)

    def execute(self, query: str, params: dict | None = None) -> list[dict]:
        with self._lock:
            return [dict(row) for row in self._conn.execute(query, params or {}).fetchall()]

    def execute_one(self, query: str, params: dict | None = None) -> dict | None:
        rows = self.execute(query, params)
        return rows[0] if rows else None

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
