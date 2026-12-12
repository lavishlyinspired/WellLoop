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

from wellloop.graph_export import export_payload  # noqa: E402

SAMPLE = ROOT / "examples" / "demo.rl"
SCHEMA = ROOT / "wellloop" / "schema.cypher"
OUT = ROOT / "docs" / "try" / "sample-graph.json"


def export(db: Path) -> dict:
    conn = relate.connect(str(db), read_only=True)
    try:
        return export_payload(
            lambda cypher: [dict(row) for row in conn.execute(cypher).fetchall()],
            "examples/demo.rl (synthetic, no real person)",
            SCHEMA.read_text(encoding="utf-8"),
        )
    finally:
        conn.close()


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
