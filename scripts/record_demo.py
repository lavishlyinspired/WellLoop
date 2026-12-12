"""Record a narrated WellLoop demo.

One command starts a throwaway server on a temporary copy of the synthetic
store, synthesises a calm voice-over with a neural male voice (`edge-tts`,
falling back to macOS `say`), drives the current UI, burns in captions, and
muxes video + audio into one MP4.

    python scripts/record_demo.py

Output: artifacts/wellloop-demo.mp4 (gitignored).
Requires: ffmpeg, the Playwright browser used by the tests, and optionally
`edge-tts` plus network access for the neural voice.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

VOICE = "en-US-AndrewNeural"
SAY_VOICE = "Daniel"
RATE = "-4%"
PITCH = "-2Hz"
LEAD = 1.0
GAP = 0.55
TAIL = 1.2

SCENES = [
    (
        "today",
        "This is Well Loop. Ninety days of my sleep, habits and self-reported energy, "
        "in one local Relate graph.",
    ),
    (
        "evidence",
        "It finds a pattern in my own data. On days with afternoon caffeine, sleep onset "
        "is forty-five minutes later. That is an association, not proof.",
    ),
    (
        "experiments",
        "So I test it. A fourteen-day baseline, a twenty-day intervention, and a plan "
        "locked before the data. The stored result is forty-one minutes earlier, with "
        "eighty-eight percent adherence, and every confounder flagged.",
    ),
    (
        "journal",
        "The Journal is one row per day. Filter by phase, habit or context, expand a day, "
        "and open it in the graph.",
    ),
    (
        "relate",
        "Ask the Graph turns a question into real Cypher. The answer, the evidence, the "
        "exact query and its timing are on one screen. One click highlights the same nodes.",
    ),
    (
        "graph",
        "The graph is the product. Date on the x axis, outcome on y, phase on z, with the "
        "experiment, insight and evidence window connected above.",
    ),
    (
        "close",
        "Relate is the database, and the reason this works. One file, read-only queries, "
        "no cloud, and every number traceable.",
    ),
]

# How early each screen change starts before its narration line.
SCENE_LEADS = [0.0, 0.45, 0.45, 0.45, 1.4, 2.4, 0.0]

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
    "opacity:0", "transition:opacity .3s ease"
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
  }, 100);
})();
"""


def wait_for_health(url: str, timeout: float = 45.0) -> None:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url + "/api/health", timeout=2) as response:
                if response.status == 200:
                    return
        except Exception as error:  # noqa: BLE001
            last = error
            time.sleep(0.4)
    raise RuntimeError(f"server did not become healthy at {url}: {last}")


def _to_wav(source: Path, target: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(source),
            "-ar",
            "22050",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(target),
        ],
        check=True,
    )


def _say_fallback(text: str, target: Path) -> None:
    subprocess.run(
        [
            "say",
            "-v",
            SAY_VOICE,
            "-r",
            "168",
            "-o",
            str(target),
            "--data-format=LEI16@22050",
            text,
        ],
        check=True,
    )


def say_lines(out_dir: Path) -> list[Path]:
    """Synthesise each scene with a neural male voice; fall back to macOS `say`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    try:
        import edge_tts  # type: ignore
    except Exception:  # noqa: BLE001
        edge_tts = None

    for index, (_, text) in enumerate(SCENES):
        mp3 = out_dir / f"scene-{index:02d}.mp3"
        wav = out_dir / f"scene-{index:02d}.wav"
        done = False
        if edge_tts is not None:
            try:
                async def synth() -> None:
                    communicate = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
                    await communicate.save(str(mp3))

                asyncio.run(synth())
                _to_wav(mp3, wav)
                done = True
            except Exception as error:  # noqa: BLE001
                print(f"edge-tts failed for scene {index}: {error}; using say")
        if not done:
            _say_fallback(text, wav)
        paths.append(wav)
    return paths


def duration(path: Path) -> float:
    with wave.open(str(path)) as handle:
        return handle.getnframes() / handle.getframerate()


def build_narration(paths: list[Path], out: Path) -> tuple[float, list[float], float]:
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(paths[0])) as first:
        channels = first.getnchannels()
        width = first.getsampwidth()
        rate = first.getframerate()
    # Pad whole frames only. A pad whose byte count is not a multiple of the
    # frame size shifts every following sample by a byte and turns the stream
    # into full-scale garbage, so round down in frames, not bytes.
    frame = channels * width
    silence = b"\x00" * (int(rate * LEAD) * frame)
    gap = b"\x00" * (int(rate * GAP) * frame)
    starts: list[float] = []
    cursor = LEAD
    with wave.open(str(out), "wb") as target:
        target.setnchannels(channels)
        target.setsampwidth(width)
        target.setframerate(rate)
        target.writeframes(silence)
        for path in paths:
            length = duration(path)
            starts.append(cursor)
            with wave.open(str(path)) as source:
                target.writeframes(source.readframes(source.getnframes()))
            target.writeframes(gap)
            cursor += length + GAP
    return cursor, starts, duration(out)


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


def sleep_until(start: float, target: float) -> None:
    delay = target - (time.time() - start)
    if delay > 0:
        time.sleep(delay)


def record(url: str, raw_dir: Path, starts: list[float], total: float) -> tuple[Path, float]:
    from playwright.sync_api import sync_playwright

    raw_dir.mkdir(parents=True, exist_ok=True)
    for stale in raw_dir.glob("*.webm"):
        stale.unlink()

    cues = [(max(0.0, starts[i] - 0.15), SCENES[i][1]) for i in range(len(SCENES))]

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=str(raw_dir),
            record_video_size={"width": 1280, "height": 720},
        )
        page = context.new_page()
        video_clock = time.time()
        page.goto(url + "/#today", wait_until="networkidle")
        page.wait_for_timeout(1200)
        inject_captions(page, cues)
        start = time.time()
        lead_video = max(0.0, start - video_clock - 0.15)

        sleep_until(start, max(0.0, starts[0] - SCENE_LEADS[0]))
        # 0 — Today is already open.

        sleep_until(start, max(0.0, starts[1] - SCENE_LEADS[1]))
        page.click('[data-page="evidence"]')
        page.wait_for_timeout(500)

        sleep_until(start, max(0.0, starts[2] - SCENE_LEADS[2]))
        page.click('[data-page="experiments"]')
        page.wait_for_timeout(500)

        sleep_until(start, max(0.0, starts[3] - SCENE_LEADS[3]))
        page.click('[data-page="journal"]')
        page.wait_for_timeout(500)

        sleep_until(start, max(0.0, starts[4] - SCENE_LEADS[4]))
        page.click('[data-page="relate"]')
        page.wait_for_timeout(900)
        try:
            page.wait_for_selector(".ask-chip", timeout=6000)
            page.locator(".ask-chip").nth(1).click()
            page.wait_for_selector(".ask-answer", timeout=10000)
            page.wait_for_timeout(500)
            page.eval_on_selector(
                ".ask-answer", "el => el.scrollIntoView({block:'center'})"
            )
        except Exception:  # noqa: BLE001 - the scene still records
            pass

        sleep_until(start, max(0.0, starts[5] - SCENE_LEADS[5]))
        page.click('[data-page="graph"]')
        page.wait_for_timeout(2400)
        try:
            label = page.locator(".wl3d-label", has_text="Avoid caffeine after 2 PM").first
            label.click(timeout=3000)
            page.wait_for_timeout(500)
        except Exception:  # noqa: BLE001
            pass

        sleep_until(start, starts[6])
        page.wait_for_timeout(300)
        sleep_until(start, total + TAIL)

        context.close()
        browser.close()

    videos = sorted(raw_dir.glob("*.webm"), key=lambda item: item.stat().st_mtime)
    if not videos:
        raise RuntimeError("Playwright did not produce a video")
    return videos[-1], lead_video


def to_mp4(webm: Path, audio: Path, out: Path, lead_video: float) -> None:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is required to write the MP4; the WebM is at " + str(webm))
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-ss",
            f"{lead_video:.2f}",
            "-i",
            str(webm),
            "-i",
            str(audio),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "20",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000",
            "-shortest",
            "-movflags",
            "+faststart",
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

    server = None
    temp_dir = None
    try:
        audio_dir = ROOT / "artifacts" / "audio"
        narration = audio_dir / "narration.wav"
        paths = say_lines(audio_dir)
        total, starts, audio_length = build_narration(paths, narration)
        print(f"narration: {audio_length:.1f}s across {len(paths)} scenes")

        if args.serve:
            temp_dir = Path(tempfile.mkdtemp(prefix="wellloop-rec-"))
            db = args.db or (temp_dir / "demo.rl")
            if args.db and Path(args.db).exists():
                shutil.copy(args.db, db)
            env = dict(os.environ, WELLLOOP_DB=str(db))
            server = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "wellloop.api:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8123",
                ],
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            wait_for_health(args.url)

        webm, lead_video = record(args.url, ROOT / "artifacts" / "video-raw", starts, total)
        to_mp4(webm, narration, args.out, lead_video)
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
