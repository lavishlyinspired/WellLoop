"""Record the 90-second WellLoop demo as a captioned screen recording.

One command starts a throwaway server on a temporary copy of the synthetic
store, drives the three tabs and the 3D ribbon, burns in captions, and writes
an MP4. Nothing in the committed store is touched.

    pip install ".[video]"
    python scripts/record_demo.py

Output: artifacts/wellloop-demo.mp4 (gitignored).
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CAPTION_JS = """
(() => {
  const cues = JSON.parse(document.getElementById("wl-cues").textContent);
  const bar = document.createElement("div");
  bar.id = "wl-caption";
  bar.style.cssText = [
    "position:fixed", "left:0", "right:0", "bottom:0", "z-index:2147483647",
    "padding:20px 34px 22px", "box-sizing:border-box",
    "font:600 21px/1.35 ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif",
    "color:#f8fafc", "text-align:center",
    "background:linear-gradient(180deg, rgba(11,18,32,0) 0%, rgba(11,18,32,0.92) 32%)",
    "opacity:0", "transition:opacity .35s ease"
  ].join(";");
  bar.setAttribute("aria-live", "polite");
  document.body.appendChild(bar);
  const start = performance.now();
  let current = -1;
  setInterval(() => {
    const t = (performance.now() - start) / 1000;
    let idx = 0;
    for (let i = 0; i < cues.length; i++) if (t >= cues[i][0]) idx = i;
    if (idx !== current) {
      current = idx;
      bar.textContent = cues[idx][1];
      bar.style.opacity = "1";
    }
  }, 120);
})();
"""


def wait_for_health(url: str, timeout: float = 40.0) -> None:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url + "/api/health", timeout=2) as response:
                if response.status == 200:
                    return
        except Exception as error:  # noqa: BLE001 - retry until the server is up
            last = error
            time.sleep(0.4)
    raise RuntimeError(f"server did not become healthy at {url}: {last}")


def sleep_until(start: float, target: float) -> None:
    delay = target - (time.time() - start)
    if delay > 0:
        time.sleep(delay)


def inject_captions(page, cues: list[tuple[float, str]]) -> None:
    import json

    page.evaluate(
        """(cues) => {
            const tag = document.createElement("script");
            tag.type = "application/json";
            tag.id = "wl-cues";
            tag.textContent = cues;
            document.body.appendChild(tag);
        }""",
        json.dumps(cues),
    )
    page.add_script_tag(content=CAPTION_JS)


def record(url: str, raw_dir: Path, cues: list[tuple[float, str]]) -> Path:
    from playwright.sync_api import sync_playwright

    raw_dir.mkdir(parents=True, exist_ok=True)
    for stale in raw_dir.glob("*.webm"):
        stale.unlink()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=str(raw_dir),
            record_video_size={"width": 1280, "height": 720},
        )
        page = context.new_page()
        page.goto(url, wait_until="load")
        page.wait_for_selector("#graph-root canvas", timeout=30000)
        inject_captions(page, cues)

        start = time.time()

        sleep_until(start, 6.0)
        page.click('.rail-btn[data-panel="evidence"]')

        sleep_until(start, 14.0)
        page.eval_on_selector("#timeline", "el => el.scrollIntoView({behavior:'smooth', block:'center'})")

        sleep_until(start, 22.0)
        page.click('.rail-btn[data-panel="experiment"]')

        sleep_until(start, 30.0)
        page.eval_on_selector(
            "#experiment-detail",
            "el => el.scrollIntoView({behavior:'smooth', block:'start'})",
        )

        sleep_until(start, 36.0)
        page.click('.rail-btn[data-panel="graph"]')
        page.wait_for_timeout(900)
        box = page.eval_on_selector(
            "#graph-root canvas",
            "el => { const r = el.getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; }",
        )
        cx, cy = box["x"] + box["w"] * 0.5, box["y"] + box["h"] * 0.55
        page.mouse.move(cx, cy)
        page.mouse.down()
        page.mouse.move(cx - 150, cy - 60, steps=30)
        page.mouse.up()

        sleep_until(start, 52.0)
        page.fill("#graph-search", "coffee")
        page.wait_for_timeout(450)
        page.click(".search-hit")

        sleep_until(start, 62.0)
        page.click("#console-toggle")
        page.wait_for_timeout(900)
        page.click('.query-item[data-query="next-day"]')

        sleep_until(start, 72.0)
        page.click("#console-close")
        page.click('.rail-btn[data-panel="schema"]')

        sleep_until(start, 80.0)
        context.close()
        browser.close()

    videos = sorted(raw_dir.glob("*.webm"))
    if not videos:
        raise RuntimeError("Playwright did not produce a video")
    return videos[0]


def to_mp4(webm: Path, out: Path) -> None:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is required to write the MP4; the WebM is at " + str(webm))
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-ss", "0.6",
            "-i", str(webm),
            "-vf", "scale=1280:720",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
            "-movflags", "+faststart",
            str(out),
        ],
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8123")
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts" / "wellloop-demo.mp4")
    parser.add_argument("--serve", action="store_true", default=True)
    parser.add_argument("--no-serve", dest="serve", action="store_false")
    parser.add_argument("--db", type=Path, default=None)
    args = parser.parse_args()

    cues = [
        (0.0, "90 days of sleep, habits and energy — one local Relate graph."),
        (6.2, "On caffeine days, sleep onset was 45 minutes later, and next-day energy was lower."),
        (14.2, "An association in my own data, not proof. Window, sample size and missing days are explicit."),
        (22.2, "I turn it into an experiment: a 14-day baseline, a 20-day intervention, a plan locked before the data."),
        (30.2, "The stored result: 41 minutes earlier, 88% adherence, and every confounder flagged."),
        (36.5, "The graph is the product. Date on x, outcome on y, phase on z, with the evidence cluster above."),
        (52.5, "Search any day or habit. Click a node to see its properties and every relationship."),
        (62.5, "The Relate console runs read-only Cypher against the same file — rows and timing included."),
        (72.5, "Every number is traceable. One file, embedded Relate, no cloud."),
    ]

    server = None
    temp_dir = None
    try:
        if args.serve:
            temp_dir = Path(tempfile.mkdtemp(prefix="wellloop-rec-"))
            db = args.db or (temp_dir / "demo.rl")
            if args.db and Path(args.db).exists():
                shutil.copy(args.db, db)
            env = dict(os.environ, WELLLOOP_DB=str(db))
            server = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "wellloop.api:app", "--host", "127.0.0.1", "--port", "8123"],
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            wait_for_health(args.url)

        webm = record(args.url, ROOT / "artifacts" / "video-raw", cues)
        to_mp4(webm, args.out)
        print(f"wrote {args.out} ({args.out.stat().st_size / 1_000_000:.1f} MB)")
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=8)
            except subprocess.TimeoutExpired:
                server.kill()
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
