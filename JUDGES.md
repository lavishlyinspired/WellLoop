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
  - **Ask the Graph:** press a suggested question (for example *Which habits
    are connected to my sleep?*). You get a plain-language answer, evidence
    cards, the exact Cypher, the row count and timing, and **Highlight in
    graph**.
  - Run the presets **Node labels**, **Caffeine → next-day sleep** and
    **Evidence lineage**.
  - Click **Highlight in graph** and then a result row: the app dims the rest
    of the graph and highlights the nodes the query returned.
  - The console shows the exact Cypher, the rows and the query time. The
    Cypher is editable, **Run** re-executes it, and **Ask in English** can
    generate a query from a question (with a labelled curated fallback when no
    model is configured).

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
         -[:INCLUDES_DAY]->(d:Day)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
   RETURN p.type AS phase, count(DISTINCT d) AS days, avg(s.onsetMin) AS meanOnset"
```

The **Ask the Graph** card in the app runs this same phase traversal, plus the
following night's mood and the check-ins, and shows the exact text it ran.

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

1. Open **Journal**: one dense row per `Day` node, filtered by phase, habit,
   sleep/check-in/context, with an expandable detail row and **Open in graph**.
2. Open **Experiments** and press **New experiment** (a modal).
3. Create a small test; the plan is locked before the data.
4. Press **Daily check-in** on the experiment to record what happened.
5. Press **Evaluate now**. The result card explains sleep, next-day energy,
   adherence, other factors and an overall conclusion in plain language.
6. Open the **Graph** page, click the **Insight** or **ExperimentResult** node,
   then press **Evidence path** to highlight the claim's lineage.
7. Open **Relate**, press **Ask the Graph**, and ask *What should I test next?*
   The answer compares the tested hypotheses with the open one and suggests a
   design — and shows the Cypher behind it.
8. Run the same traversals by hand in the console, with rows and timing.
9. Press **Import** and then **Load the bundled 10-day sample**. The Journal,
   Evidence and graph all update from the same store. To use your own data,
   download the [CSV](web/samples/import-sample.csv) or
   [JSON](web/import-template.json) template and import it.

## Where to look, per judging criterion

| Criterion | Where to look |
|---|---|
| **Relate and connected context (30)** | **Relate** page: **Ask the Graph** (answer + exact Cypher + timing + graph highlight), plus presets for labels, next-day sleep, phase comparison, evidence lineage, confounders, untested hypotheses, full-text search and provenance. The README's *Where Relate does the work* table names the code for each. |
| Functionality and completeness (25) | The whole loop works: pattern → experiment → locked plan → check-ins → evaluation → evidence path, plus a filterable Journal, CSV/JSON import and a PDF/CSV/Markdown report. `make test` (12 tests) and `make verify` (content-reproducible store). |
| Usefulness (20) | A person with weeks of sleep and habit data who wants to test one behaviour without becoming an analyst. The result is honest about sample size, missing days and confounders; CSV/JSON import brings their own days into the same graph. |
| Documentation and reproducibility (15) | This page, the [README](README.md), [START_HERE.md](START_HERE.md), a committed `.rl` store, one-command setup, CI, and a zero-install 3D export. |
| Creativity (10) | An N-of-1 experiment engine as a graph, and **Ask the Graph**: six question intents that each run a real traversal and return their evidence. The plan, phases, check-ins, result and evidence path are all nodes and edges. |

## Honest limits

- Wellness, not a diagnosis or treatment. The app never turns an association
  into a causal claim.
- Synthetic demo data; no real person is in the store.
- Relate is single-process, one graph per store, with no built-in auth or
  encryption. The demo is local and single-user by design.
- The graph is deterministic and seeded; it is not a live wearable integration.
