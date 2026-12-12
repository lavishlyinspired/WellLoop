from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from wellloop.seed import build_demo  # noqa: E402
from wellloop.store import Store, open_store  # noqa: E402


@pytest.fixture(scope="session")
def demo_store_path(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("agent-demo") / "demo.rl"
    build_demo(path, reset=True)
    return path


@pytest.fixture
def store(demo_store_path: Path):
    instance = Store(demo_store_path)
    yield instance
    instance.close()


@pytest.fixture
def migrated_store(demo_store_path: Path):
    """A store with the v2 additive schema applied (idempotent)."""
    from wellloop import migrations

    instance = Store(demo_store_path)
    migrations.apply(instance._conn, demo_store_path)
    yield instance
    instance.close()


@pytest.fixture
def empty_conn(tmp_path: Path):
    connection = open_store(tmp_path / "empty.rl")
    yield connection
    connection.close()
