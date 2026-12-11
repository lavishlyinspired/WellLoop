"""Export a self-contained 3D graph page from a Relate store.

The result is one HTML file with the 3D library, the graph data and the
renderer inlined, so a judge can open it with a double-click and explore the
whole graph with no server, no install and no network.

Usage:
    python scripts/export_3d.py
    python scripts/export_3d.py --db examples/demo.rl --out docs/demo/wellloop-3d.html
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from wellloop import analytics  # noqa: E402
from wellloop.store import connect  # noqa: E402

DEFAULT_DB = ROOT / "examples" / "demo.rl"
DEFAULT_OUT = ROOT / "docs" / "demo" / "wellloop-3d.html"
VENDOR_JS = ROOT / "web" / "vendor" / "3d-force-graph.min.js"
RENDER_JS = ROOT / "web" / "graph3d.js"

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>WellLoop — 3D experiment graph</title>
<style>
  html, body { margin: 0; height: 100%; overflow: hidden;
    background: linear-gradient(160deg,#fbf9ff 0%,#f4effa 55%,#eef3ff 100%); }
  #graph { position: fixed; inset: 0; }
  .wl-back { position: fixed; left: 16px; bottom: 16px; z-index: 20;
    display: inline-flex; align-items: center; gap: 7px;
    padding: 9px 14px; border-radius: 999px; text-decoration: none;
    background: rgba(255,253,253,.94); border: 1px solid #e7e0f0; color: #4a4458;
    font: 700 12px/1 Inter, ui-sans-serif, system-ui, sans-serif;
    box-shadow: 0 12px 30px rgba(68,54,100,.14); backdrop-filter: blur(10px); }
  .wl-back:hover { color: #5a4bb0; border-color: #cfc0f2; }
</style>
</head>
<body>
<div id="graph"></div>
<a class="wl-back" href="../">← Back to WellLoop</a>
<script>__VENDOR__</script>
<script>window.__WELLLOOP_GRAPH__ = __DATA__;</script>
<script>__RENDER__</script>
<script>
  window.__WELLLOOP_VIEW__ = WellLoop3D.render(document.getElementById("graph"), window.__WELLLOOP_GRAPH__, {
    layout: "timeline",
    source: "__SOURCE__"
  });
</script>
</body>
</html>
"""


def json_for_script(payload: dict) -> str:
    """Encode JSON so no value can close the surrounding script tag."""
    text = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def build_html(payload: dict, store_label: str) -> str:
    html = TEMPLATE
    html = html.replace("__SOURCE__", store_label.replace('"', ""))
    html = html.replace("__DATA__", json_for_script(payload))
    html = html.replace("__VENDOR__", VENDOR_JS.read_text())
    html = html.replace("__RENDER__", RENDER_JS.read_text())
    return html


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    if not args.db.exists():
        raise SystemExit(f"store not found: {args.db} (run `make sample` first)")

    conn = connect(args.db)
    try:
        payload = analytics.graph_payload(conn)
    finally:
        conn.close()

    if not payload["nodes"]:
        raise SystemExit(f"store has no nodes: {args.db}")

    resolved = args.db.resolve()
    label = resolved.relative_to(ROOT).as_posix() if resolved.is_relative_to(ROOT) else args.db.name
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build_html(payload, label))

    size_kb = args.out.stat().st_size / 1024
    out_label = (
        args.out.resolve().relative_to(ROOT).as_posix()
        if args.out.resolve().is_relative_to(ROOT)
        else str(args.out)
    )
    print(
        f"wrote {out_label} "
        f"({payload['meta']['nodeCount']} nodes, "
        f"{payload['meta']['linkCount']} relationships, {size_kb:.0f} KB)"
    )


if __name__ == "__main__":
    main()
