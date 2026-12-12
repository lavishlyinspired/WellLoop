# 90-second demo script

Record the graph-first app at <http://127.0.0.1:8000> after `make demo`.

**Current recorded cut:** `artifacts/wellloop-demo.mp4` is 70 s with narration
from `scripts/record_demo.py` (a neural male voice via `edge-tts`, with macOS
`say` as an offline fallback; Playwright + ffmpeg). The table
below is the 90-second expansion if you want a slower take.

The UI is a calm dashboard with six pages: Today, Journal, Evidence,
Experiments, Graph and Relate (plus a Run page for the WASM playground). The 3D
timeline lives on its own full-screen Graph page, so the dashboard stays
readable and the graph gets the whole canvas.

The strongest 20 seconds are **Ask the Graph**: make sure the video shows a
question, the answer, the exact Cypher and the graph highlight.

| Time | Screen | Narration |
|---|---|---|
| 0–5s | Today page | "I have 90 days of my own sleep, habits and energy in one local Relate graph." |
| 5–15s | Evidence page | "On caffeine days, sleep onset was 45 minutes later and next-day energy was lower. That is an association in my own data, not proof. Here is the window, the sample size and the missing days." |
| 15–27s | Experiments page | "I turn it into an experiment: a 14-day baseline, a 20-day intervention, a plan locked before the data. The stored result is 41 minutes earlier, 88% adherence, with confounders flagged. Below it, the graph says what has been tested and what to test next." |
| 27–37s | Graph page | "The graph is the product. Date on x, outcome on y, phase on z, with the experiment and evidence band above. Orbit, zoom and filter labels." |
| 37–57s | Relate → Ask the Graph | "Ask a question — why was my sleep worse on this night? The app routes it to real Cypher, computes the answer in Python, and shows the exact query, its rows and timing. One click highlights the same nodes in the graph." |
| 57–69s | Journal page | "Every Day node is one row. Filter by phase, habit or context, expand a day, and open it in the graph." |
| 69–81s | Relate console | "The console runs the same read-only Cypher against the same file. Here is caffeine today → sleep tomorrow, with the rows and query time." |
| 81–90s | Relate page / header | "Every number is traceable. The graph is one file, and Relate runs inside the app." |

Keep the mouse moving slowly. The story is the loop and the graph, not a tour of
every card.

## Optional automatic draft

`scripts/record_demo.py` can record a captioned draft from the same flow
(`make video`), but it is optional and not required for the current submission.
