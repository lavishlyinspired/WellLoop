"""Export a self-contained 3D graph page from a Relate store.

The result is one HTML file with the 3D library, the graph data and the
renderer inlined, so a judge can open it with a double-click and rotate the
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
  :root { color-scheme: dark; }
  html, body { margin: 0; height: 100%; background: #0b1220; }
  body {
    font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
    color: #e2e8f0;
    overflow: hidden;
  }
  #graph { position: absolute; inset: 0; }
  .hud {
    position: absolute;
    top: 16px;
    left: 16px;
    z-index: 2;
    max-width: 34rem;
    padding: 12px 14px;
    border-radius: 10px;
    background: rgba(11, 18, 32, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.28);
    backdrop-filter: blur(6px);
  }
  .hud h1 { margin: 0 0 4px; font-size: 15px; letter-spacing: 0.01em; }
  .hud p { margin: 0; font-size: 12px; line-height: 1.5; color: #94a3b8; }
  .hud b { color: #5eead4; font-weight: 600; }
  .swatch {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    display: inline-block;
  }
  .graph3d-legend {
    position: absolute;
    left: 12px;
    bottom: 12px;
    z-index: 2;
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    max-width: calc(100% - 24px);
    font-size: 11px;
    color: #e2e8f0;
    background: rgba(11, 18, 32, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.3);
    padding: 8px 10px;
    border-radius: 8px;
    backdrop-filter: blur(4px);
  }
  .graph3d-legend span { display: inline-flex; align-items: center; gap: 5px; }
  .fallback {
    position: absolute;
    inset: 0;
    display: grid;
    place-items: center;
    padding: 2rem;
    text-align: center;
    color: #94a3b8;
  }
</style>
</head>
<body>
<div id="graph"></div>
<div class="hud">
  <h1>WellLoop — one person's wellness graph</h1>
  <p><b>__NODES__ nodes</b> · <b>__LINKS__ relationships</b> shown from <code>__STORE__</code>
  (__TOTAL_NODES__ nodes, __TOTAL_LINKS__ relationships in the store).
  Drag to rotate, scroll to zoom, hover a node for its value.
  x = date, y = outcome (sleep onset or energy), z = baseline (−) to intervention (+).</p>
</div>
<script>__VENDOR__</script>
<script>window.__WELLLOOP_GRAPH__ = __DATA__;</script>
<script>__RENDER__</script>
<script>
  (function () {
    var el = document.getElementById("graph");
    if (window.WellLoop3D) {
      window.WellLoop3D.render(el, window.__WELLLOOP_GRAPH__);
    } else {
      el.innerHTML = '<div class="fallback">The 3D renderer did not load.</div>';
    }
  })();
</script>
</body>
</html>
"""


def json_for_script(payload: dict) -> str:
    """Encode JSON so no value can close the surrounding script tag."""
    text = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def build_html(payload: dict, store_label: str, totals: dict) -> str:
    meta = payload.get("meta", {})
    html = TEMPLATE
    html = html.replace("__NODES__", f"{meta.get('nodeCount', 0):,}")
    html = html.replace("__LINKS__", f"{meta.get('linkCount', 0):,}")
    html = html.replace("__TOTAL_NODES__", f"{totals.get('nodes', 0):,}")
    html = html.replace("__TOTAL_LINKS__", f"{totals.get('links', 0):,}")
    html = html.replace("__STORE__", store_label)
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
        totals = {
            "nodes": dict(conn.execute("MATCH (n) RETURN count(*) AS n").fetchone())["n"],
            "links": dict(conn.execute("MATCH ()-[r]->() RETURN count(r) AS n").fetchone())["n"],
        }
    finally:
        conn.close()

    if not payload["nodes"]:
        raise SystemExit(f"store has no nodes: {args.db}")

    label = args.db.resolve().relative_to(ROOT).as_posix() if args.db.resolve().is_relative_to(ROOT) else args.db.name
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build_html(payload, label, totals))

    size_kb = args.out.stat().st_size / 1024
    print(
        f"wrote {args.out.relative_to(ROOT) if args.out.resolve().is_relative_to(ROOT) else args.out} "
        f"({payload['meta']['nodeCount']} nodes, {payload['meta']['linkCount']} relationships, {size_kb:.0f} KB)"
    )


if __name__ == "__main__":
    main()
