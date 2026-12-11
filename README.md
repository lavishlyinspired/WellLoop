# WellLoop

**A personal wellness experiment OS on one embedded Relate graph.**

WellLoop connects sleep, habits and self-reported energy in a local graph,
finds a pattern worth investigating, helps you define a measurable experiment,
and evaluates the result with the evidence path attached.

Not a wearable dashboard. Not a medical device. Not a chatbot floating above
your data.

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
- Transactions for atomic-style sample rebuilds (one process owns the store).
- Read-only MCP (`relate serve --mcp --read-only`) and a small domain tool
  surface in `wellloop/mcp/server.py`.
- Single-file `.rl` persistence.

Relate limits that shaped the design: single-process, one graph per store,
working set in memory, no built-in auth or encryption. The demo is
single-user, local and synthetic; encryption and multi-user hosting are
explicitly out of scope.

## Quick start

```bash
make setup          # uv venv + install Python deps
make demo           # rebuild the synthetic store, then serve the app
```

Open <http://127.0.0.1:8000>.

Configuration is optional; the app has working defaults. Copy
`.env.example` to `.env` only if you want to override them.

The `relate` CLI is only needed for the direct queries in
[`START_HERE.md`](START_HERE.md):

```bash
curl -sSfL https://relatedb.ai/install.sh | bash
relate --version    # 1.6 or later
```

No API key is required. The demo works without any model.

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

## 3D experiment ribbon

The 3D view is **not** a generic force graph. It uses time as a spatial axis:

- **x** — calendar date.
- **y** — the outcome (sleep onset or energy).
- **z** — experiment phase: baseline behind, intervention in front.
- Days are nodes; habits, sleep and energy are satellites; evidence windows
  and confounders are visible.

It is generated from the same `/api/graph` query and the same `.rl` store, so
it cannot drift from the data. The 2D evidence timeline on the Evidence tab is
the fallback.

## Architecture

```text
Web UI (vanilla JS, 2D SVG + 3D ribbon)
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

## Project structure

```text
wellloop/
├── START_HERE.md
├── README.md
├── examples/demo.rl
├── fixtures/synthetic/
├── scripts/
│   ├── build_sample.py
│   └── graph_report.py
├── wellloop/
│   ├── schema.cypher
│   ├── store.py
│   ├── seed.py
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
├── docs/
│   ├── ARCHITECTURE.md
│   ├── GRAPH_SCHEMA.md
│   ├── EXPERIMENTS.md
│   ├── PRIVACY.md
│   └── GRAPH_REPORT.md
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
API smoke test.

## Privacy

- Synthetic data only in this repository.
- Personal data stays in one local `.rl` file.
- No cloud call is required for the core loop.
- No encryption, authentication or RBAC is claimed. Those are
  application-layer work and are documented as future work.

See [`docs/PRIVACY.md`](docs/PRIVACY.md).

## Inspiration and attribution

The local-first health graph work of **the reference submission / the reference submission** (Apache-2.0)
is a strong reference for patterns such as a committed sample store, a
read-only MCP surface and evidence provenance. WellLoop uses a different
domain, schema, queries, UI metaphor and experiment loop; no code, schema or
content from that project is copied. See `docs/ARCHITECTURE.md` for the
boundary.

## License

Apache-2.0. See [`LICENSE`](LICENSE).

## GitHub topics

The public repository should carry `relate` (required by the hackathon) and
`relate-neo4j-hackathon` (recommended).
