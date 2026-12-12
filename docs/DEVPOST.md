# Devpost submission — paste-ready

**Title:** WellLoop — a personal wellness experiment OS on one embedded graph

**Tagline:** Connect sleep, habits and energy in one local Relate graph, turn a
pattern into a measurable N-of-1 experiment, and evaluate it with the evidence
path attached.

**Repo:** <https://github.com/lavishlyinspired/WellLoop>  
**Live app:** <https://wellloop.graphowl.app/> · **Ask the Graph:** <https://wellloop.graphowl.app/#relate>  
**Demo video:** <https://youtu.be/4HCnAL-tGCc> — 70 s, narrated  
**3D graph, no install:** <https://lavishlyinspired.github.io/WellLoop/demo/wellloop-3d.html>

---

## Inspiration

I had weeks of my own sleep, habit and energy data and kept asking *why* my
energy was low. A dashboard showed a chart; it could not say what connected to
what. I did not want to become a data analyst, and I did not want another cloud
account holding my health history. I wanted to test one small behaviour change
and get an honest answer — including "not enough data".

WellLoop is built around that question. It is not a wearable dashboard, not a
medical device, and not a chatbot floating above the data.

## What it does

WellLoop runs one loop end to end on a single embedded Relate `.rl` file:

1. **Discover.** On days with afternoon caffeine, sleep onset was **45 minutes
   later** and next-day energy was lower. That is an association in 90 days of
   data, not proof.
2. **Experiment.** It defines a **14-day baseline** and a **20-day
   intervention**, locks the analysis plan before the data, and records daily
   adherence and confounders.
3. **Evaluate.** The stored result is **41 minutes earlier sleep onset** (95%
   percentile-bootstrap interval **−67 to −15 minutes**), **88% adherence**,
   with high stress, illness and late exercise flagged. The evaluator can return
   **inconclusive** when the data cannot support a conclusion.
4. **Explain.** **Ask the Graph** turns a question into real read-only Cypher and
   shows the answer, the evidence, the exact query, its rows and timing, and a
   button that highlights the same nodes in the graph. Six intents cover one
   night, habit ↔ sleep, phase comparison, evidence lineage, confounders and what
   to test next.

The loop is: **understand → discover → experiment → evaluate → decide what to
test next**.

## How we built it

- **Neo4j Relate** — one embedded `.rl` file, Cypher traversals, indexes,
  `shortestPath`, and a 256-dimension hashed-trigram vector index for semantic
  search.
- **Python** — deterministic analytics, percentile bootstrap confidence
  intervals, and the experiment lifecycle.
- **FastAPI + JavaScript** — API, dashboard, and a 3D graph explorer.
- **MCP** — read-only graph access for AI agents.

The central modelling decision is temporal: a sleep session belongs to the
**wake-up day**, so "caffeine today → sleep tonight → energy tomorrow" is a real
two-hop path:

`(:Day)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(:SleepSession)`

Evidence is a path too:

`(:Insight)-[:SUPPORTED_BY]->(:EvidenceWindow)-[:CONTAINS]->(:Day)`

The LLM is optional and deterministic-first: it only rewrites a result already
computed from the graph and statistics. It never generates the evidence.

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

- Cypher traversals, including `NEXT_DAY`, phase membership and evidence
  lineage.
- Uniqueness constraints and indexes for idempotent import.
- A full-text index over habit labels and notes.
- A 256-dimension vector index over habit text. The embedding is offline hashed
  trigrams, not a pretrained model; the UI shows the cosine score and states
  that limit.
- `shortestPath` for "what connects these two?" and for the inline graph
  highlight behind **Ask the Graph**.
- CSV and JSON import into the same graph, with a bundled 10-day sample, so a
  judge can bring their own days without preparing a file.
- Transactions for atomic-style sample rebuilds (one process owns the store).
- Read-only MCP (`relate serve --mcp --read-only`) and a small domain tool
  surface in `wellloop/mcp/server.py`.
- Single-file `.rl` persistence.

The same store powers the dashboard, the dedicated 3D graph page, the read-only
Cypher console with nine presets, the inline graph, semantic search and **Ask the
Graph**. The graph page is generated from the same `/api/graph` query, so it
cannot drift from the data.

## Challenges we ran into

- **Temporal direction.** The same habit and sleep can look correlated in both
  directions; the wake-up-day rule had to be enforced everywhere.
- **Association vs. intervention.** A locked plan, baseline/intervention phases
  and adherence thresholds are what separate an observation from a result.
- **Missing data and confounders.** Missing days are excluded rather than zeroed,
  adherence is thresholded, and confounders are reported instead of silently
  averaged away.
- **Making evidence visible.** Exact Cypher and the evidence path are in the UI,
  not hidden behind a chart.
- **Relate constraints.** Connections are thread-affine and single-process, so
  every FastAPI endpoint is `async` and graph work stays on the event-loop
  thread.

## Accomplishments we're proud of

- One complete **discover → experiment → evaluate** loop, not a collection of
  screens.
- Evidence lineage from an insight back to the days behind it.
- **Ask the Graph** with real Cypher, timing, and graph highlighting.
- A 3D graph explorer and a read-only Cypher console over the same store.
- The core works with **no external LLM API**.
- A judge can see the graph with no install and no server.

## What we learned

Graph databases earn their place when the question is about **paths and
provenance**, not rows. "Which days support this claim?", "which confounder
touches this phase?", and "what should I test next?" are traversals. A relational
schema can store the same rows, but the evidence path stops being the shape of
the data.

We also learned that AI is most useful here as an explainer of computed evidence,
not as a source of it.

## What's next

- Import from Apple Health, Google Health Connect and wearables.
- User-owned, encrypted personal graphs.
- Agents for hypothesis generation and experiment design.
- Adaptive N-of-1 experiments and richer longitudinal analysis.
- Nutrition, stress and mood intelligence.

## Try it

- Live app: <https://wellloop.graphowl.app/>
- Ask the Graph + live graph: <https://wellloop.graphowl.app/#relate>
- Repo: <https://github.com/lavishlyinspired/WellLoop>
- 70-second demo: <https://youtu.be/4HCnAL-tGCc>
- Standalone 3D graph: <https://lavishlyinspired.github.io/WellLoop/demo/wellloop-3d.html>

Local, from the repo:

```bash
make setup
make demo          # rebuild the synthetic store, then serve http://127.0.0.1:8000
```

## Where the data lives

[`examples/demo.rl`](../examples/demo.rl) — one synthetic single-file store,
about **1 MB**, **449 nodes** and **1,063 relationships**. Rebuild it with
`make sample`.

## Built with

Neo4j Relate (`relate-db`), Cypher, Python, FastAPI, uvicorn, JavaScript,
3d-force-graph, MCP, pytest, Playwright, ffmpeg.

## Honest limits

- Synthetic data only. No real person is in this repository.
- Single user, single process. Relate is not a multi-tenant server.
- No encryption, authentication or RBAC is claimed.
- The association is observational, not causal.
- Wellness self-observation, not diagnosis or treatment.

---

## Optional LaTeX

Devpost supports LaTeX. One line is enough:

```latex
\Delta = \bar{x}_{\text{intervention}} - \bar{x}_{\text{baseline}},
\qquad \text{95\% CI via percentile bootstrap (2,000 resamples)}
```

## Submission checklist

- [x] Project description (this file)
- [x] Public GitHub repo
- [x] GitHub topic `relate` (plus `relate-neo4j-hackathon`)
- [x] Persistent Relate store: `examples/demo.rl`
- [x] Working code with Relate actually running
- [x] Live app: <https://wellloop.graphowl.app/>
- [x] Demo video: <https://youtu.be/4HCnAL-tGCc>
- [ ] Submit on <https://relate.devpost.com/> before the deadline
