# Devpost Project Media — image gallery

Devpost accepts up to **15 images**, JPG/PNG/GIF, **5 MB max each**, best at **3:2**.
Everything below already satisfies that.

**Ready to upload:** `artifacts/devpost-media/final/*.jpg` — 1800×1200 (3:2), JPEG q88,
282–385 KB each. These are real screenshots of the running app on the seeded demo
store (`examples/demo.rl`, 449 nodes / 1063 relationships), captured at 2× DPR and
downscaled — nothing is mocked or composited.

## Upload order

Devpost shows the gallery in upload order, and the project card uses whichever
image you set as the thumbnail.

| # | File | What it proves | Suggested thumbnail |
|---|------|----------------|---------------------|
| 1 | `05-ask-the-graph.jpg` | Question → computed answer, the exact Cypher, its row count and timing, plus the rewritten summary | **yes — use this** |
| 2 | `03-evidence.jpg` | The evidence window: 86 nights, habit table, +45 min caffeine signal, confounder tags | |
| 3 | `04-experiments.jpg` | 14-day baseline vs 20-day intervention, −41 min, 88 % adherence, plan locked | |
| 4 | `07-graph-3d.jpg` | The 3D timeline: date on x, outcome on y, phase on z, experiment nodes above | |
| 5 | `06-graph-highlight.jpg` | One click highlights the 12 nodes behind an answer | |
| 6 | `02-journal.jpg` | Every day is one row; filters by phase, habit, context | |
| 7 | `01-today.jpg` | The calm daily entry point, values read from the graph | |
| 8 | `08-run.jpg` | The WASM playground (query without a server) | |

Order rationale: lead with the differentiator (a question becomes real Cypher and
a computed answer), then the evidence and experiment loop, then the graph, then
the supporting pages. If you only upload three, use 1, 2, 4.

## How to upload

1. Devpost → your project → **Edit project** → **Project media**.
2. Drag the eight files in the table order; they upload in the order they finish,
   so check the order afterwards and reorder if needed.
3. Set the project thumbnail to `05-ask-the-graph.jpg`.
4. Save, then open the public project page in a signed-out window and check the
   thumbnail crop is not cutting the Cypher block.

## Regenerating

The server must be running on `127.0.0.1:8000` against the seeded store
(`uvicorn wellloop.api:app`, **not** `make demo`, which resets the store).

```bash
.venv/bin/python artifacts/youtube-upload/gallery.py          # 3000x2000 PNG masters
for f in artifacts/devpost-media/*.png; do
  b=$(basename "$f" .png)
  sips -s format jpeg -s formatOptions 88 -z 1200 1800 \
    "$f" --out "artifacts/devpost-media/final/$b.jpg"
done
```

The 2× PNG masters stay in `artifacts/devpost-media/` (gitignored) so a later crop
or a 4:3 variant can be produced without re-running the app.

## Optional extras (not currently included)

- `docs/demo/youtube-thumbnail.jpg` — the designed YouTube thumbnail (1280×720, 16:9;
  needs a 3:2 reframe before Devpost).
- `docs/images/graph-orbit.png`, `docs/images/static-3d.png` — older 1440×900
  captures; only use them if you need a 9th or 10th slot.
