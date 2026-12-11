"""Export the committed WellLoop store for the browser "try it" page.

The page in ``docs/try/`` runs Relate's WebAssembly build in the browser. The
WASM build cannot open a ``.rl`` file, so this script reads the synthetic sample
store and writes every node, relationship, property and the schema statements as
compact JSON. The page creates the schema and loads the data with batched
``UNWIND ... CREATE``.

The store is copied to a temporary folder first and opened read-only there, so
the committed file is never touched.

    python scripts/build_try_demo.py
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import relate  # noqa: E402

from wellloop.store import split_statements  # noqa: E402

SAMPLE = ROOT / "examples" / "demo.rl"
SCHEMA = ROOT / "wellloop" / "schema.cypher"
OUT = ROOT / "docs" / "try" / "sample-graph.json"


def _whole_floats(props: dict) -> list[str]:
    return sorted(key for key, value in props.items() if isinstance(value, float) and value.is_integer())


def export(db: Path) -> dict:
    conn = relate.connect(str(db), read_only=True)
    nodes: list[list] = []
    relationships: list[list] = []
    floats = {"nodes": [], "relationships": []}
    ids: dict[int, int] = {}
    for row in conn.execute(
        "MATCH (n) RETURN id(n) AS id, labels(n) AS labels, properties(n) AS props ORDER BY id(n)"
    ):
        index = ids[int(row["id"])] = len(ids)
        nodes.append([index, sorted(row["labels"]), row["props"]])
        floats["nodes"] += [[index, key] for key in _whole_floats(row["props"])]
    for row in conn.execute(
        "MATCH (a)-[r]->(b) RETURN id(a) AS a, id(b) AS b, type(r) AS type, "
        "properties(r) AS props ORDER BY id(r)"
    ):
        start, end = ids[int(row["a"])], ids[int(row["b"])]
        relationships.append([start, end, row["type"], row["props"]])
        floats["relationships"] += [[start, end, row["type"], key] for key in _whole_floats(row["props"])]
    conn.close()
    return {
        "source": "examples/demo.rl (synthetic, no real person)",
        "schema": split_statements(SCHEMA.read_text()),
        "nodeCount": len(nodes),
        "relationshipCount": len(relationships),
        "nodes": nodes,
        "relationships": relationships,
        "floats": floats,
    }


def main() -> int:
    if not SAMPLE.exists():
        raise SystemExit(f"store not found: {SAMPLE} (run `make sample` first)")
    with tempfile.TemporaryDirectory(prefix="wellloop-try-") as tmp:
        db = Path(tmp) / "demo.rl"
        shutil.copy(SAMPLE, db)
        data = export(db)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    size_kb = OUT.stat().st_size / 1024
    print(
        f"wrote {OUT.relative_to(ROOT)} "
        f"({data['nodeCount']} nodes, {data['relationshipCount']} relationships, {size_kb:.0f} KB)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
