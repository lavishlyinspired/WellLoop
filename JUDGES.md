# For judges: WellLoop in 1, 5 or 15 minutes

WellLoop is a personal wellness experiment OS on one embedded Relate graph. It
connects sleep, habits and self-reported energy, finds a pattern worth testing,
runs a small N-of-1 experiment, and stores the result and its evidence path in
the same file.

Everything below uses the committed synthetic store
[`examples/demo.rl`](examples/demo.rl) (449 nodes, 1,063 relationships, no real
person). The repo is public, Apache-2.0, and tagged `relate` and
`relate-neo4j-hackathon`.

## 1 minute: see the graph and the database

- **Zero install:** open the static 3D export at
  <https://lavishlyinspired.github.io/WellLoop/> (or
  [`docs/demo/wellloop-3d.html`](docs/demo/wellloop-3d.html)). It is one HTML
  file with the sample graph and the renderer inlined. Click a node for its
  properties and relationships; toggle Layers.
- **The app:** run `make setup && make demo`, open
  <http://127.0.0.1:8000>, then go to **Relate**.
  - Run the presets **Node labels**, **Caffeine → next-day sleep** and
    **Evidence lineage**.
  - Click **Highlight in graph** and then a result row: the app dims the rest
    of the graph and highlights the nodes the query returned.
  - The console shows the exact Cypher, the rows and the query time.

## 5 minutes: Relate from the command line

Needs the `relate` CLI (1.5 or later) and Python 3.12. From the repo root:

```bash
make setup
relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS nodes ORDER BY nodes DESC"
```

**1. Caffeine today → sleep tonight → energy tomorrow.** One walk over three
relationship types:

```bash
relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (d:Day)-[:HAS_HABIT]->(h:HabitEvent {type:'afternoon_caffeine'}),
         (d)-[:NEXT_DAY]->(n:Day)-[:HAS_SLEEP]->(s:SleepSession)
   RETURN d.date AS day, h.time AS caffeine, s.onsetTime AS nextSleep,
          s.onsetMin AS onsetMin ORDER BY d.date LIMIT 10"
```

**2. Phase comparison in one query.**

```bash
relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (e:Experiment {id:'exp-caffeine-2pm'})-[:HAS_PHASE]->(p:ExperimentPhase)
         -[:INCLUDES_DAY]->(d:Day)-[:HAS_SLEEP]->(s:SleepSession)
   RETURN p.type AS phase, count(s) AS nights, avg(s.onsetMin) AS meanOnset"
```

**3. Every number traceable.** An insight, its evidence window, and the days
inside it:

```bash
relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (i:Insight {id:'insight-caffeine-sleep-energy'})
         -[:SUPPORTED_BY]->(w:EvidenceWindow)-[:CONTAINS]->(d:Day)
   RETURN w.id AS window, count(d) AS days"
```

**4. What should I test next?** An untested hypothesis, found by traversal:

```bash
relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (h:Hypothesis {status:'untested'})
   RETURN h.id AS id, h.statement AS statement"
```

**5. Full-text search through Relate's `FULLTEXT INDEX`.**

```bash
relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (h:HabitEvent)
   SEARCH h IN (FULLTEXT INDEX habit_text FOR 'coffee' LIMIT 5) SCORE AS score
   RETURN h.label AS label, h.notes AS notes, score ORDER BY score DESC"
```

The app uses the same index through `/api/search`; the top-bar search calls it
and labels the results **Relate FULLTEXT**.

**6. Ask it with an AI, read-only.** The repo includes a small MCP server with
domain tools, plus Relate's own read-only MCP mode:

```bash
relate serve --mcp stdio --database examples/demo.rl --read-only
```

## 15 minutes: the full experiment loop

1. Open **Experiments** and press **New experiment** (a modal).
2. Create a small test; the plan is locked before the data.
3. Press **Daily check-in** on the experiment to record what happened.
4. Press **Evaluate now**. The result card explains sleep, next-day energy,
   adherence, other factors and an overall conclusion in plain language.
5. Open the **Graph** page, click the **Insight** or **ExperimentResult** node,
   then press **Evidence path** to highlight the claim's lineage.
6. Open **Relate** to run the same traversals as Cypher, with rows and timing.

## Where to look, per judging criterion

| Criterion | Where to look |
|---|---|
| **Relate and connected context (30)** | **Relate** page: presets for labels, next-day sleep, phase comparison, evidence lineage, confounders, untested hypotheses, full-text search, provenance. Highlight results in the graph and click a row to open its node. The README's *Where Relate does the work* table names the code for each. |
| Functionality and completeness (25) | The whole loop works: pattern → experiment → locked plan → check-ins → evaluation → evidence path. `make test` (8 tests) and `make verify` (content-reproducible store). |
| Usefulness (20) | A person with weeks of sleep and habit data who wants to test one behaviour without becoming an analyst. The result is honest about sample size, missing days and confounders. |
| Documentation and reproducibility (15) | This page, the [README](README.md), [START_HERE.md](START_HERE.md), a committed `.rl` store, one-command setup, CI, and a zero-install 3D export. |
| Creativity (10) | An N-of-1 experiment engine as a graph: the plan, phases, check-ins, result and evidence path are all nodes and edges, not rows in a table. |

## Honest limits

- Wellness, not a diagnosis or treatment. The app never turns an association
  into a causal claim.
- Synthetic demo data; no real person is in the store.
- Relate is single-process, one graph per store, with no built-in auth or
  encryption. The demo is local and single-user by design.
- The graph is deterministic and seeded; it is not a live wearable integration.
