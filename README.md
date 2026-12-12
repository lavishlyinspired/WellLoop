# WellLoop

[![tests](https://github.com/lavishlyinspired/WellLoop/actions/workflows/tests.yml/badge.svg)](https://github.com/lavishlyinspired/WellLoop/actions/workflows/tests.yml)

**A personal wellness experiment OS on one embedded Relate graph.**

WellLoop connects sleep, habits and self-reported energy in a local graph,
finds a pattern worth investigating, helps you define a measurable experiment,
and evaluates the result with the evidence path attached.

Not a wearable dashboard. Not a medical device. Not a chatbot floating above
your data.

## Demo

[![WellLoop demo: Ask the Graph, the answer, the evidence and the exact Cypher](docs/images/demo-preview.gif)](https://youtu.be/4HCnAL-tGCc)

**▶ [Watch the 70-second narrated demo](https://youtu.be/4HCnAL-tGCc)**.
Captions are burned in; the voice-over is a neural male voice (Microsoft `en-US-AndrewNeural`
via `edge-tts`), with macOS `say` as an offline fallback.

Choose a path:

| Time | What to do |
|---|---|
| **30 seconds** | Open the [zero-install 3D graph](https://lavishlyinspired.github.io/WellLoop/demo/wellloop-3d.html). Click a Day, a habit or the experiment. |
| **Hosted** | <https://wellloop.graphowl.app/> — the full server on one embedded `.rl` (synthetic data). |
| **2 minutes** | [Query the sample graph in your browser](https://wellloop.graphowl.app/#run) (Relate WASM), or run `make setup && make demo` and use **Ask the Graph**. |
| **5 minutes** | [`START_HERE.md`](START_HERE.md): copy-paste `relate query` commands against the committed `.rl`, then `make verify`. |
| **10 minutes** | [`JUDGES.md`](JUDGES.md): the 1/5/15-minute paths and the rubric map. |

> **For judges — 1 minute.** [`JUDGES.md`](JUDGES.md) has the 1 / 5 / 15-minute
> paths and a rubric map. Open the live 3D graph at
> <https://lavishlyinspired.github.io/WellLoop/> (or the committed
> [`docs/demo/wellloop-3d.html`](docs/demo/wellloop-3d.html)): one self-contained
> file, no install, no server. Then `make setup && make demo` and open
> <http://127.0.0.1:8000>, go to **Relate**, and press a suggested question
> under **Ask the Graph**: the answer, the exact Cypher and its timing appear,
> and the same nodes can be highlighted in the graph. Then try a preset and
> press **Highlight in graph**. **5 minutes:** [`START_HERE.md`](START_HERE.md)
> has copy-paste `relate query` commands against the committed store. The
> assessment and improvement plan is in [`HACKATHON_PLAN.md`](HACKATHON_PLAN.md);
> the paste-ready Devpost write-up is in [`docs/DEVPOST.md`](docs/DEVPOST.md).

```mermaid
flowchart LR
  P((Person)) -->|HAS_DAY| D((Day))
  D -->|NEXT_DAY| N((Next day))
  D -->|HAS_HABIT| H((HabitEvent))
  D -->|HAS_MOOD| M((MoodEntry))
  N -->|HAS_SLEEP| S((SleepSession))
  E((Experiment)) -->|HAS_PHASE| PH((Phase))
  PH -->|INCLUDES_DAY| D
  R((ExperimentResult)) -->|DERIVED_FROM| W((EvidenceWindow))
  W -->|CONTAINS| D
  I((Insight)) -->|SUPPORTED_BY| W
  E -->|TESTS| HY((Hypothesis))
  I -->|GENERATED_FROM| HY
```

## Use case

A person has weeks of sleep and habit data and keeps asking *why* their energy
is low. A dashboard shows a chart; it cannot say what connects to what. This
person wants to test one small behaviour change without becoming a data
analyst, and wants the result to be honest about sample size, missing days and
confounders.

WellLoop answers one question end to end:

> On days with afternoon caffeine, sleep onset was **45 minutes later** and
> next-day energy was **lower**. That is an association, not proof. Want to
> test it?

Then it runs a 14-day baseline and a 20-day intervention, evaluates the
change, and stores the result and its evidence path in the graph.

## Screenshots

| Today | Journal |
|---|---|
| ![Today tab: sleep, habits, energy and data provenance](docs/images/today.png) | ![Journal: a dense filterable table, one row per Day node](docs/images/journal.png) |

| Evidence | Experiments page |
|---|---|
| ![Evidence tab: association, window, sample size, confounders](docs/images/evidence.png) | ![Experiments page: phases, adherence, result, confounders](docs/images/experiment.png) |

| Relate console | Live graph inside Relate |
|---|---|
| ![Editable Cypher with a Run button, Ask in English and live results](docs/images/console.png) | ![Clicking a query row opens the graph canvas beside the console](docs/images/relate-inline.png) |

| Ask the Graph |
|---|
| ![Question, evidence cards, exact Cypher and timing](docs/images/ask.png) |

| Dedicated 3D graph | In-app Run page (Relate WASM) |
|---|---|
| ![3D timeline graph with the node inspector](docs/images/graph-orbit.png) | ![Run page: query the same store in Relate WebAssembly](docs/images/run.png) |

| PDF experiment report | Zero-install static export |
|---|---|
| ![PDF report with charts, the phase table and day-by-day evidence](docs/images/report.png) | ![Static 3D export with no server](docs/images/static-3d.png) |

The graph, the console and the Run page all read the same committed store. The
[3D export](https://lavishlyinspired.github.io/WellLoop/demo/wellloop-3d.html)
opens with no install and no server; the
[Run page](https://wellloop.graphowl.app/#run) runs Relate's
WebAssembly build in the browser.

Every experiment can be downloaded as a **PDF report** with a sleep-onset chart,
the phase table and day-by-day evidence, plus Markdown, CSV and JSON. The app
previews the PDF in a modal before you download it, and explains what to do with
it (share it with a clinician or coach, keep it as a dated record, or open the
CSV in a spreadsheet).

## What connects to what

- A `Person` has `Day` nodes; each `Day` points to the next with `NEXT_DAY`.
- A `Day` has `HabitEvent`, `MoodEntry`, `ActivitySession` and (as the wake-up
  day) a `SleepSession`.
- An `Experiment` has baseline and intervention `ExperimentPhase` nodes, each
  including `Day` nodes.
- A `CheckIn` connects a day to an experiment with `done`, `skipped` or
  `unknown`.
- A `Confounder` occurs on a day and affects a phase.
- An `ExperimentResult` derives from `EvidenceWindow` nodes, which contain the
  days they used.
- An `Insight` is supported by an evidence window and generated from a
  hypothesis.

The temporal rule is explicit: **a sleep session belongs to the wake-up day**,
so "caffeine today → sleep tonight → energy tomorrow" is a real path:
`(:Day)-[:NEXT_DAY]->(:Day)`.

## How it works

![How WellLoop works — a request-path spine (Check-in / Ask → FastAPI → LangGraph agent → Relate DB cylinder icon → Evidence) sits above a board where Capture writes nodes into one Relate file, read-only surfaces query that same file, and Experiment and Evidence sit underneath; labelled arrows mark where writes and reads cross the boundary](docs/images/how-it-works.png)

The board has two layers. The **spine across the top** is the request path: a
surface calls FastAPI, the service hands the question to the LangGraph agent,
and the agent queries one **Relate store** — the cylinder icon marks the
database, `examples/demo.rl`. The labelled arrows on that spine show what
crosses each hop (HTTP, tool calls, Cypher, rows).

Underneath, the board reads left to right: **Capture** writes nodes into the
single Relate file; the **read-only surfaces** query that same file with arrows
marked `write` and `read only`; and **Reason**, **Experiment** and **Evidence**
show what happens to a question once it reaches the graph. None of the
read-only surfaces can write.

The board is generated from [`docs/diagrams/how-it-works.html`](docs/diagrams/how-it-works.html),
which is the editable source for this image.

## How it uses Relate

**Mode: single file (`examples/demo.rl`).**

**Why this mode:** one person's daily aggregates fit comfortably in memory;
one file is portable, inspectable, easy to back up and easy to delete; and a
judge can run `relate query` against it without starting our app. A directory
store or in-memory store would add no value for this product.

**What the graph models:** the person's daily context, the experiment
lifecycle, and the evidence chain from a claim back to the observations behind
it.

Relate capabilities used:

- Cypher 25 traversals, including `NEXT_DAY`, phase membership and evidence
  lineage.
- Uniqueness constraints and indexes for idempotent import.
- A full-text index over habit labels and notes.
- A 256-dimension `VECTOR INDEX` over habit text. The embedding is **hashed
  character trigrams**, offline and deterministic — not a pretrained semantic
  model. It finds shared wording (“walk” ↔ “evening walk”); the UI shows the
  cosine score and says what the embedding is, so it is not oversold.
- `shortestPath` for “what connects these two?” and for the graph highlight
  behind **Ask the Graph**.
- Transactions for atomic-style sample rebuilds (one process owns the store).
- Read-only MCP (`relate serve --mcp --read-only`) and a small domain tool
  surface in `wellloop/mcp/server.py`.
- Single-file `.rl` persistence.

Relate limits that shaped the design: single-process, one graph per store,
working set in memory, no built-in auth or encryption. The demo is
single-user, local and synthetic; encryption and multi-user hosting are
explicitly out of scope.

### Where Relate does the work

| What the person gets | What Relate does | Where |
|---|---|---|
| Caffeine today → sleep tonight → energy tomorrow | `(:Day)-[:NEXT_DAY]->(:Day)` traversal | `wellloop/schema.cypher`, `wellloop/analytics.py` |
| Phase comparison in one query | `Experiment → Phase → Day → Sleep/Mood` traversal | `wellloop/analytics.py` |
| Every number traceable | `Insight → EvidenceWindow → Day` lineage | `wellloop/analytics.py` |
| "What should I test next?" | untested `Hypothesis` traversal | `wellloop/analytics.py` |
| Confounders that touch a window | `Confounder → Day` and `Confounder → Phase` | `wellloop/seed.py` |
| Missing data that is not zero | `CoverageWindow` nodes | `wellloop/seed.py` |
| Fast lookup and search | constraints, indexes, full-text `SEARCH` | `wellloop/schema.cypher` |
| An AI can read, never rewrite | `relate serve --mcp --read-only` plus domain tools | `wellloop/mcp/server.py` |
| A full-screen graph from the same truth | one `MATCH` returns nodes and edges | `/api/graph`, `web/graph3d.js` |
| Query it live in the app | whitelisted read-only Cypher presets with real rows and timing | `/api/relate/query/{id}`, `wellloop/relate_queries.py` |
| Ask a question and get evidence | intent routing + real Cypher + Python statistics + exact query and timing | `/api/ask`, `wellloop/ask.py` |

## Agentic investigation (2.0)

Ask can run an open-ended investigation instead of only the curated intents.
The workflow is a bounded LangGraph state machine:

```
understand_question → load_person_context → plan_investigation → validate_plan
→ execute_selected_tools → assess_evidence → (retry once if thin)
→ compose_grounded_answer → persist_investigation_summary
```

```bash
curl -s -X POST localhost:8000/api/agent/investigate -H 'content-type: application/json' \
  -d '{"question":"Why has my energy been declining?"}' \
  | jq '{framework, windowDays, steps: [.steps[].tool], summary: .answer.summary}'
```

**Orchestration at a glance** — what the agent is allowed to do, and where each
piece lives:

| Stage | Behaviour | Code |
|---|---|---|
| Plan | deterministic triggers add recall / semantic / experiment steps; a model may refine but never add a number | `wellloop/agents/nodes.py` |
| Tools | 12 versioned tools across `read` and `proposal`; no `write` tool exists | `wellloop/tools/`, `GET /api/agent/tools` |
| Budgets | 8 tool calls, 1 revision loop, 8 s wall clock, 50 rows per query, 6 planner steps | `wellloop/agents/graph.py` |
| Grounding | every claim keeps `kind`, tool, `n` and source dates; the summary is computed, not written freely | `wellloop/agents/nodes.py` |
| Memory | each investigation is written to `(:Investigation)` and cited on later questions | `wellloop/memory/` |
| Approval | experiment design creates a pending proposal; only a person can approve it | `wellloop/approvals.py` |
| Evidence | five named quality dimensions instead of one score | `wellloop/evidence/quality.py` |
| Retrieval | offline hashed-trigram embeddings, optional pretrained provider | `wellloop/embeddings/` |
| Schema | additive v2 migration, applied on startup, backed up once | `wellloop/migrations/` |
| MCP | propose is safe; approve is gated behind `WELLLOOP_MCP_WRITES=1` | `wellloop/mcp/server.py` |

No tool can write. `design_experiment` returns `requiresApproval: true`, and
nothing is created until the proposal is approved in the UI (or through the
gated MCP tool). In the UI there is one **Ask** box: free text runs the agent,
while the suggestion chips keep their curated, deterministic fast paths.
[`docs/AGENT_DESIGN.md`](docs/AGENT_DESIGN.md) covers the state machine, tools,
budgets, migration and approval gate in full.

## Quick start

```bash
make setup          # uv venv + install Python deps
make demo           # rebuild the synthetic store, then serve the app
```

Open <http://127.0.0.1:8000>.

No `uv`? The same two steps with the standard library (this uses the committed
store as-is, without rebuilding it):

```bash
python3 -m venv .venv && .venv/bin/pip install -e "[dev,mcp]"
.venv/bin/python -m uvicorn wellloop.api:app --host 127.0.0.1 --port 8000
```

### See the graph without installing anything

Open the live page at
<https://lavishlyinspired.github.io/WellLoop/> or
[`docs/demo/wellloop-3d.html`](docs/demo/wellloop-3d.html) directly in a
browser. It is one self-contained HTML file with the committed store's graph,
the 3D library and the renderer inlined. WebGL is the only requirement.
Rebuild it after changing the store with `make graph3d`.

Configuration is optional; the app has working defaults. Copy
`.env.example` to `.env` only if you want to override them.

The `relate` CLI is only needed for the direct queries in
[`START_HERE.md`](START_HERE.md):

```bash
curl -sSfL https://relatedb.ai/install.sh | bash
relate --version    # 1.6 or later
```

No API key is required. The demo works without any model.

### Demo video

`make video` records a captioned walkthrough to `artifacts/wellloop-demo.mp4`.
It starts a throwaway server on a temporary copy of the store, drives the pages
and the dedicated graph view, and needs `.[video]` plus `ffmpeg`. The shot list
is [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md).

## The loop

1. **Understand** — daily sleep, habits, energy and data gaps in one context.
2. **Discover** — a deterministic association with a window, sample size,
   bootstrap interval and limitations.
3. **Experiment** — baseline and intervention phases, a locked analysis plan,
   daily adherence and confounders.
4. **Evaluate** — a difference in the outcome unit, `n`, missing days,
   adherence and confounders. The evaluator is allowed to say
   **inconclusive**.
5. **Improve** — untested hypotheses ranked for the next test.

The seeded graph contains a completed caffeine experiment and an active
evening-walk experiment. The analytics are deterministic and run in Python;
the language model, if used, only explains results.

## Ask the Graph

The Relate page opens with a question box. A question is routed to one of six
curated intents, and each intent runs real, read-only Cypher against the same
committed store. The answer is always **question → graph retrieval → Python
statistics → plain-language answer**, with the evidence attached:

| Ask | What the graph returns |
|---|---|
| Why was my sleep worse on *2026-12-07*? | That `Day`, its `SleepSession`, habits, activity, confounders, the previous day, the next day's mood, and a 90-day baseline |
| Which habits are connected to my sleep? | Every day in the window, grouped into with/without each habit, with mean onset and energy |
| What changed between baseline and intervention? | Each phase, its included days, the following night's sleep and next-day energy, and check-ins |
| Which observations support this insight? | `Insight → EvidenceWindow → Day`, aggregated back into the two groups |
| Which confounders overlap this experiment? | `Confounder → Phase` for the experiment |
| What should I test next? | Untested `Hypothesis` nodes, ranked, with a suggested design |

Every result shows the **plain-language answer**, its **evidence cards**, the
**exact Cypher** (one or more queries), **row count and milliseconds**, and a
button that highlights the same nodes in the inline graph. Nothing is
hardcoded: change the store, and the answer changes.

The **Relate console** is live too. Pick a preset, or type a question under
**Ask in English**; an OpenCode model proposes one read-only query, the backend
validates it, fills the editor, and runs it when you press **Run**. You can edit
the Cypher yourself (`Ctrl`/`Cmd`+`Enter` also runs it). If no model is
available, the console falls back to a curated query and labels the fallback.
The read-only guard rejects `CREATE`, `MERGE`, `SET`, `DELETE`, `DROP`, `LOAD`
and multiple statements before anything reaches the store.

### The LLM layer is optional

With no key, all of the above still works. The answer, the numbers, the Cypher
and the graph highlight are computed locally. If you add a key, the model
receives only the deterministic result JSON (aggregates and facts, not the raw
store) and rewrites it in prose; that rewrite appears in a separate block and
never replaces the computed answer.

```bash
# optional — the demo and all tests pass without a model
# Local OpenCode server (recommended; no key inside the app):
#   opencode serve --port 4096
OPENCODE_BASE_URL=http://127.0.0.1:4096
OPENCODE_PROVIDER=opencode
OPENCODE_MODEL=deepseek-v4.1-flash-free
OPENCODE_TIMEOUT=120
# or the Console API (needs a valid Go key):
# OPENCODE_BASE_URL=https://opencode.ai/inference/go
# opencodeapi=oc_sk_...
```

Both **Ask the graph** and the **Cypher console** use OpenCode. With a local
server the model rewrites the deterministic answer in prose and can generate a
read-only query; without one, the app returns the computed answer and a curated
query and says the model was unavailable. Retired keys get a 401 and the app
shows that reason rather than hiding it. See [`.env.example`](.env.example).

## Bring your own days

Import is a first-class path, not a screenshot. Press **Import** on the Relate
page (or the import icon in the right rail), then either pick a file or press
**Load the bundled 10-day sample** and watch the Journal, Evidence and graph
update from the same store.

- **CSV:** `date` is required; optional columns are `sleep_onset_time`,
  `sleep_duration_min`, `sleep_quality`, `energy`, `mood`, `stress`, `habits`
  and `activity`. Habits and activity are separated by `;`; a habit may be
  `type:Label@HH:MM`.
- **JSON:** the shape in [`web/import-template.json`](web/import-template.json).
- Rows merge by day id, so importing the same file twice does not duplicate
  days. The importer is in [`wellloop/importing.py`](wellloop/importing.py).

The sample files are
[`web/samples/import-sample.csv`](web/samples/import-sample.csv) and
[`web/samples/import-sample.json`](web/samples/import-sample.json).

## The graph is the product

The app is a calm wellness dashboard whose intelligence is a graph. The graph
is not buried in a corner: it has its own full-screen page (Graph in the nav),
and every card that mentions a pattern links straight into it.

The Graph page uses time as a spatial axis:

- **x** — calendar date, all 90 days, with week labels.
- **y** — the outcome (sleep onset or energy), habits above, check-ins below.
- **z** — experiment phase: baseline behind, intervention in front.
- The experiment, evidence window, insight and hypothesis sit in a separate
  cluster above the timeline, connected by `HAS_PHASE`, `HAS_RESULT`,
  `DERIVED_FROM`, `SUPPORTED_BY`, `GENERATED_FROM` and `TESTS`.
- Confounders are visible where they occur, so an outlier is explained rather
  than silently averaged away.

Explore it with orbit, zoom, top view, label decluttering and label-group
filters. Click any node to open an inspector with its properties and every
relationship, and search across days, habits and experiments. The Relate
console runs whitelisted read-only Cypher presets against the same store and
shows the exact query, the rows and the timing.

It is generated from the same `/api/graph` query and the same `.rl` store, so
it cannot drift from the data. The 2D evidence timeline on the Evidence page is
the fallback, and `docs/demo/wellloop-3d.html` is the zero-install snapshot.

## Architecture

```text
Web UI (vanilla JS: calm dashboard + dedicated 3D graph page + Relate console)
        │ HTTP
        ▼
FastAPI (single process owns the store)
        │
        ├── deterministic analytics + guardrails
        ├── experiment lifecycle
        └── read-only MCP domain tools
        │
        ▼
Neo4j Relate  ──  examples/demo.rl
```

One process owns the store. Clients and MCP servers do not open the same
`.rl` concurrently; Relate is single-process by design.

## Where the data lives

- Persistent store: [`examples/demo.rl`](examples/demo.rl) — one file, about
  1 MB, 449 nodes and 1,063 relationships.
- Rebuild it: `make sample`.
- Verify the committed content is reproducible: `make verify` (Relate's
  internal Parquet segments get random names, so this compares a canonical
  graph fingerprint, not file bytes).
- Graph report: [`docs/GRAPH_REPORT.md`](docs/GRAPH_REPORT.md).
- Static 3D export: [`docs/demo/wellloop-3d.html`](docs/demo/wellloop-3d.html)
  (`make graph3d`).

The store is synthetic, committed, and inspectable with the `relate` CLI.
Nothing here needs a server, an account or a model.

## Project structure

```text
wellloop/
├── START_HERE.md
├── README.md
├── pyproject.toml
├── Makefile
├── .github/workflows/tests.yml
├── examples/demo.rl
├── fixtures/synthetic/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── GRAPH_SCHEMA.md
│   ├── EXPERIMENTS.md
│   ├── PRIVACY.md
│   ├── DEMO_SCRIPT.md
│   ├── DEVPOST.md
│   ├── GRAPH_REPORT.md
│   ├── index.html             # GitHub Pages redirect to the 3D export
│   ├── demo/wellloop-3d.html
│   └── images/
├── scripts/
│   ├── build_sample.py
│   ├── graph_report.py
│   ├── verify_sample.py
│   ├── export_3d.py
│   └── record_demo.py
├── wellloop/
│   ├── schema.cypher
│   ├── store.py
│   ├── seed.py
│   ├── canonical.py
│   ├── analytics.py
│   ├── experiments.py
│   ├── api.py
│   └── mcp/server.py
├── web/
│   ├── index.html
│   ├── app.js
│   ├── graph.js
│   ├── graph3d.js
│   └── vendor/3d-force-graph.min.js
└── tests/
```

## Analytics and honesty

- Group comparison with a percentile bootstrap 95% interval (2,000 resamples).
- Minimum complete days per phase; otherwise `inconclusive`.
- Adherence threshold; low adherence cannot produce a confident result.
- Missing days are excluded, never scored as zero.
- Confounders in the intervention window are reported with the result.
- No causal language for observational patterns.
- The analysis plan is locked before the intervention starts.

## Tests

```bash
make test
```

The suite checks the seeded shape, the planted association, the evaluated
experiment, evidence lineage, the next-experiment query, graph payload and an
API smoke test. The same suite runs on every push in
[GitHub Actions](.github/workflows/tests.yml), which also runs `make verify` to
confirm the committed store matches a fresh seed build.

## Privacy

- Synthetic data only in this repository.
- Personal data stays in one local `.rl` file.
- No cloud call is required for the core loop.
- No encryption, authentication or RBAC is claimed. Those are
  application-layer work and are documented as future work.

See [`docs/PRIVACY.md`](docs/PRIVACY.md).

## Inspiration and attribution

An earlier local-first health-graph submission (Apache-2.0) is a strong reference
for patterns such as a committed sample store, a read-only MCP surface and
evidence provenance. WellLoop uses a different domain, schema, queries, UI
metaphor and experiment loop; no code, schema or content from that project is
copied. See `docs/ARCHITECTURE.md` for the boundary.

## License

Apache-2.0. See [`LICENSE`](LICENSE).

## GitHub topics

The public repository should carry `relate` (required by the hackathon) and
`relate-neo4j-hackathon` (recommended).
