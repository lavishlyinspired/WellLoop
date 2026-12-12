# Devpost submission — paste-ready

**Title:** WellLoop — a personal wellness experiment OS on one embedded graph

**Tagline:** Connect sleep, habits and energy in one local Relate graph, turn a
pattern into a measurable N-of-1 experiment, and evaluate it with the evidence
path attached.

**Repo:** <https://github.com/lavishlyinspired/WellLoop>

**Demo video:** `artifacts/wellloop-demo.mp4` (70 s, narrated — the current cut
from `scripts/record_demo.py` with a neural male voice; replace it with a
personal take if you prefer.
The timings in [`DEMO_SCRIPT.md`](DEMO_SCRIPT.md) describe a longer 90 s
version).

---

## Inspiration

A person has weeks of sleep, habit and energy data and keeps asking *why* their
energy is low. A dashboard shows a chart; it cannot say what connects to what.
The person does not want to become a data analyst, and does not want another
cloud account holding their health history. They want to test one small
behaviour change and get an honest answer, including "not enough data".

WellLoop is built around that question. It is not a wearable dashboard, not a
medical device, and not a chatbot floating above the data.

## What it does

WellLoop answers one question end to end:

> On days with afternoon caffeine, sleep onset was **45 minutes later** and
> next-day energy was **lower**. That is an association in 90 days of my own
> data, not proof. Want to test it?

Then it defines a 14-day baseline and a 20-day intervention, locks the analysis
plan before the intervention, records daily adherence and confounders, and
evaluates the change. In the seeded demo the stored result is **41 minutes
earlier sleep onset**, likely range −67 to −15 minutes, **88% adherence**, with
high stress, illness and late exercise flagged in the window. The evaluator is
allowed to say **inconclusive** when the data cannot support a conclusion.

The loop is: **understand → discover → experiment → evaluate → decide what to
test next**.

**Ask the Graph** makes the loop investigable. On the Relate page, a question
such as *"Why was my sleep worse on 2026-12-07?"* is routed to real, read-only
Cypher. You get a plain-language answer, evidence cards, the **exact query**,
its row count and milliseconds, and a button that highlights the same nodes in
the inline graph. Six intents cover one night, habit ↔ sleep, phase comparison,
evidence lineage, confounders and the next experiment. No API key is required;
an LLM, if configured, only rewrites the computed result.

## What connects to what

- A `Person` has `Day` nodes; each `Day` points to the next with `NEXT_DAY`.
- A `Day` has `HabitEvent`, `MoodEntry`, `ActivitySession` and, as the wake-up
  day, a `SleepSession`.
- An `Experiment` has baseline and intervention `ExperimentPhase` nodes, each
  including the `Day` nodes in that phase.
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

## How we use Relate, and why

**Mode: single file (`examples/demo.rl`).**

**Why this mode:** one person's daily aggregates fit comfortably in memory. One
file is portable, inspectable, easy to back up and easy to delete. A judge can
run `relate query` against it without starting our app. A directory store or an
in-memory store would add no value for this product.

**What the graph models:** the person's daily context, the experiment
lifecycle, and the evidence chain from a claim back to the observations behind
it.

Relate capabilities used:

- Cypher 25 traversals, including `NEXT_DAY`, phase membership and evidence
  lineage.
- Uniqueness constraints and indexes for idempotent import.
- A full-text index over habit labels and notes.
- A 256-dimension vector index over habit text. The embedding is offline hashed
  trigrams, not a pretrained model; the UI shows the cosine score and states
  that limit.
- `shortestPath` for “what connects these two?” and for the inline graph
  highlight behind **Ask the Graph**.
- CSV and JSON import into the same graph, with a bundled 10-day sample, so a
  judge can bring their own days without preparing a file.
- Transactions for atomic-style sample rebuilds (one process owns the store).
- Read-only MCP (`relate serve --mcp --read-only`) and a small domain tool
  surface in `wellloop/mcp/server.py`.
- Single-file `.rl` persistence.
- A calm dashboard (Today, Journal, Evidence, Experiments) plus a dedicated
  full-screen Graph page with a node inspector and label filters, a read-only
  Cypher console with nine presets (`labels`, `relationships`, `next-day`,
  `phase-comparison`, `evidence-lineage`, `confounders`, `untested`, `fulltext`,
  `provenance`), an inline graph, semantic search and **Ask the Graph**. The
  console accepts a plain-English question, generates one read-only query (with
  a curated fallback), lets you edit it, and has a **Run** button. It shows the
  exact query, the rows and the timing; the Journal is a dense, filterable table
  over the same `Day` nodes.

The graph page is generated from the same `/api/graph` query and the same store,
so it cannot drift from the data.

## Try it

```bash
make setup
make demo          # rebuild the synthetic store, then serve http://127.0.0.1:8000
```

No install at all: open the live
[3D demo](https://lavishlyinspired.github.io/WellLoop/) or
[`docs/demo/wellloop-3d.html`](demo/wellloop-3d.html) — one self-contained file
with the committed graph, the 3D library and the renderer inlined. WebGL is the
only requirement.

Five-minute judge path, including copy-paste `relate query` commands:
[`../START_HERE.md`](../START_HERE.md).

## Where the data lives

[`examples/demo.rl`](../examples/demo.rl) — one synthetic single-file store,
about 430 KB, 449 nodes and 1,063 relationships. Rebuild it with `make sample`.

## Challenges we ran into

- **Thread-affine connections.** Relate connections cannot move between threads,
  so every FastAPI endpoint is `async` and graph work stays on the event-loop
  thread.
- **Single process.** Relate is single-process by design. The app, the tests and
  the report cannot hold the same `.rl` at once; the demo documents
  `relate clone` for a read-only snapshot.
- **Temporal attribution.** Sleep must belong to the wake-up day, not the
  bedtime day, or every next-day question gets the wrong answer.
- **Honesty guardrails.** The evaluator has to refuse to over-claim: minimum
  complete days, adherence thresholds, missing days excluded rather than zeroed,
  and confounders reported instead of silently averaged away.

## What we are proud of

- One complete loop, not a collection of screens.
- **Ask the Graph**: six questions, each with the answer, the exact Cypher, the
  timing and the evidence highlighted in the graph.
- Every number has a path back to the days and observations behind it.
- The evaluator can say **inconclusive**.
- The same store powers the app, the CLI queries, the MCP tools, the dedicated
  graph page, the query console, the vector index and the 3D export.
- A judge can see the graph with no install and no server.

## What we learned

Graph databases earn their place when the question is about **paths and
provenance**, not rows. "Which days support this claim?", "which confounder
touches this phase?" and "what should I test next?" are traversals. A relational
schema can store the same rows, but the evidence path stops being the shape of
the data.

## What's next

- Real ingestion (HealthKit, Health Connect) behind a local import step.
- Matched baseline days by weekday and activity band.
- More outcomes and a formal pre-registration export.
- Application-layer encryption and multi-user storage, which Relate itself does
  not provide.

## Built with

Python, FastAPI, uvicorn, Neo4j Relate (`relate-db`), Cypher 25, JavaScript,
3d-force-graph, pytest, Playwright and ffmpeg (for the demo video).

## Honest limits

- Synthetic data only. No real person is in this repository.
- Single user, single process. Relate is not a multi-tenant server.
- No encryption, authentication or RBAC is claimed.
- The association is observational, not causal.
- Wellness self-observation, not diagnosis or treatment.

---

## Submission checklist

- [x] Project description (this file)
- [x] Public GitHub repo
- [x] GitHub topic `relate` (plus `relate-neo4j-hackathon`)
- [x] Persistent Relate store: `examples/demo.rl`
- [x] Working code with Relate actually running
- [ ] Demo video uploaded to Devpost (file ready at
      `artifacts/wellloop-demo.mp4`)
- [ ] Submit on <https://relate.devpost.com/> before the deadline
