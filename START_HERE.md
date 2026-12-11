# Start here

WellLoop is a personal wellness experiment OS on one embedded Relate graph.
The demo asks a question, shows the evidence path, creates a structured
experiment, and evaluates it without pretending a correlation is proof.

Everything below uses **synthetic data** and a committed single-file store:
`examples/demo.rl`.

## 1 minute

```bash
make setup
make demo
```

Open <http://127.0.0.1:8000>.

No install at all? Open the live
[demo](https://lavishlyinspired.github.io/WellLoop/) or
[`docs/demo/wellloop-3d.html`](docs/demo/wellloop-3d.html)
straight from the repository. It is one self-contained file with the committed
graph, the 3D library and the renderer inlined; double-click it and rotate the
whole 90-day graph. Rebuild it with `make graph3d`.

1. The **Today** tab shows the demo person's sleep, habits, energy and data gaps.
2. The **Evidence** tab shows the association: afternoon caffeine → later
   sleep onset → lower next-day energy, with the evidence window and `n`.
3. The **Experiments** page shows the stored experiment result:
   **41 minutes earlier sleep onset** during the intervention, adherence 88%,
   with confounders flagged.
4. The **Relate** tab opens with **Ask the Graph**. Press *Which habits are
   connected to my sleep?* to get the answer, the evidence table, the exact
   Cypher and its timing.

No account, no cloud, no server to configure. The graph is a file.

## 5 minutes

Ask the CLI:

```bash
.venv/bin/python -m wellloop.cli demo
```

Query the store directly with Relate:

```bash
relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (i:Insight {id:'insight-caffeine-sleep-energy'})
        -[:SUPPORTED_BY]->(w:EvidenceWindow)
        -[:CONTAINS]->(d:Day)
   RETURN count(DISTINCT d) AS days, w.sampleSize AS n"
```

```
+------+----+
| days | n  |
+------+----+
| 90   | 86 |
+------+----+
```

Compare the phases in one traversal:

```bash
relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (e:Experiment {id:'exp-caffeine-2pm'})
        -[:HAS_PHASE]->(p:ExperimentPhase)
        -[:INCLUDES_DAY]->(d:Day)
        -[:NEXT_DAY]->(:Day)-[:HAS_MOOD]->(m:MoodEntry)
   RETURN p.type AS phase, count(d) AS days, round(avg(m.energy), 2) AS energy
   ORDER BY phase"
```

```
+----------------+------+--------+
| phase          | days | energy |
+----------------+------+--------+
| "baseline"     | 13   | 6.05   |
| "intervention" | 19   | 6.63   |
+----------------+------+--------+
```

Read the stored result:

```bash
relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (e:Experiment {id:'exp-caffeine-2pm'})-[:HAS_RESULT]->(r:ExperimentResult)
   RETURN r.status AS status, round(r.deltaOnsetMin,1) AS deltaOnset,
          round(r.ciLow,1) AS ciLow, round(r.ciHigh,1) AS ciHigh,
          round(r.adherenceRate,2) AS adherence"
```

```
+-------------+------------+-------+--------+-----------+
| status      | deltaOnset | ciLow | ciHigh | adherence |
+-------------+------------+-------+--------+-----------+
| "evaluated" | -40.8      | -67.0 | -15.0  | 0.88      |
+-------------+------------+-------+--------+-----------+
```

Run the tests:

```bash
make test
```

The same suite runs on every push in
[GitHub Actions](.github/workflows/tests.yml), which also runs `make verify` to
confirm the committed store's canonical fingerprint matches a fresh seed build
(Relate's internal Parquet segment names are random, so file bytes differ even
when the content is identical).

## 15 minutes

1. Open **Experiments**.
2. Create a new experiment with the form. The start date defaults inside the
   seeded store, so the phases have real days.
3. Save a check-in.
4. Press **Evaluate now**. If the data cannot support a conclusion, the card
   says `inconclusive` and explains why.
5. Open **Graph** for the full-screen 3D timeline. Orbit, zoom and use **Top**.
   Click any node to open its properties and relationships; search for a day,
   habit or experiment.
6. Open **Relate**. Press **Ask the Graph** and ask *What changed between
   baseline and intervention?* — the answer, the exact Cypher and the timing
   are all on screen. Then use the console to run the read-only presets against
   the same `.rl` file.
7. Open **Journal** to filter the same `Day` nodes by phase, habit or context
   and expand a row into the day's detail.

Optional assistant surfaces:

```bash
# Relate's built-in read-only MCP server (stop the web server first)
relate serve --mcp stdio --database examples/demo.rl --read-only

# Or WellLoop's domain tools
.venv/bin/python -m wellloop.mcp.server
```

Relate is single-process, so only one process can hold `examples/demo.rl` at a
time. For a read-only snapshot beside a running app, clone the store first:
`relate clone examples/demo.rl /tmp/wellloop-ro.rl`.

## Relate is the product

| What the person gets | What Relate does | Where |
|---|---|---|
| A whole personal history in one portable file | Single-file `.rl` store; no server | `examples/demo.rl` |
| "Caffeine today → sleep tonight → energy tomorrow" | `(:Day)-[:NEXT_DAY]->(:Day)` traversal | `wellloop/schema.cypher`, `wellloop/analytics.py` |
| Phase comparison in one query | `Experiment → Phase → Day → Sleep/Mood` traversal | `wellloop/analytics.py` |
| Every number traceable | `Insight → EvidenceWindow → Day → Observation` | `wellloop/analytics.py` |
| "What should I test next?" | untested `Hypothesis` traversal | `wellloop/analytics.py` |
| Confounders that touch a window | `Confounder → Day` and `Confounder → Phase` | `wellloop/seed.py` |
| Missing data that is not zero | `CoverageWindow` nodes | `wellloop/seed.py` |
| Fast lookup and search | constraints, indexes, full-text `SEARCH` | `wellloop/schema.cypher` |
| Ask a question, get evidence | intent routing + real Cypher + Python statistics | `/api/ask`, `wellloop/ask.py` |
| An AI can read, not rewrite | `relate serve --mcp --read-only` plus domain tools | `wellloop/mcp/server.py` |
| A full-screen graph from the same truth | one `MATCH` returns nodes and edges | `/api/graph`, `web/graph3d.js` |
| Query it live | whitelisted read-only Cypher presets, with rows and timing | `/api/relate/query/{id}`, `wellloop/relate_queries.py` |

**Mode:** single file (`.rl`).

**Why:** one person's daily aggregates fit in memory; one file is easy to
inspect, copy, back up and delete; and judges can run Relate against it without
asking us anything. A directory or in-memory store would add no value here.

## Where the data lives

- Store: `examples/demo.rl`
- Rebuild: `make sample`
- Verify the committed content is reproducible: `make verify`
- Graph report: `docs/GRAPH_REPORT.md`

## Honest limits

- Synthetic data only. No real person is in this repository.
- Single user, single process. Relate is not a multi-tenant server.
- No encryption, authentication or RBAC. Those are application-layer work.
- The association is observational, not causal.
- The demo is wellness self-observation, not diagnosis or treatment.
- 3D needs WebGL; the 2D evidence timeline is the fallback, and the static
  `docs/demo/wellloop-3d.html` export is the no-server fallback.
- The view is generated from the same store; it is not a second source of
  truth.

## How this maps to the judging rubric

| Criterion | Where to look |
|---|---|
| Creativity | N-of-1 experiments as a graph, a pre-registered analysis plan, and **Ask the Graph** (six question intents over real traversals) |
| Relate and connected context | **Ask the Graph** with exact Cypher and timing, temporal traversal, evidence lineage, phase comparison, committed `.rl`, inline graph highlight, one-command demo |
| Functionality and completeness | question → evidence → experiment → evaluation works end to end |
| Usefulness | a person who wants to learn from their own sleep, habits and energy |
| Documentation and reproducibility | this file, `README.md`, `make demo`, seeded store, tests |
