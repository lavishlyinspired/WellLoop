# WellLoop — Relate Hackathon assessment and improvement plan

This document records the official judging criteria, a comparison with the
the reference submission / the reference submission reference submission, the gaps in WellLoop, and the
prioritised plan we are implementing.

Last reviewed against <https://relate.devpost.com/> and
<https://relate.devpost.com/rules>.

## 1. Official evaluation criteria

| Criterion | Points | What judges score |
|---|---:|---|
| **Relate and connected context** | **30** | How effectively Relate's graph relationships support the main use case, **including how easily judges can follow instructions, run it, and explore it with Relate working as described** |
| Functionality and completeness | 25 | How much of the core use case works |
| Usefulness | 20 | Clear real problem, clear user, clearly shown |
| Documentation and reproducibility | 15 | README explains it and how to try it |
| Creativity | 10 | Fresh idea or inventive use of Relate |

Hard requirements:

- Public GitHub repo tagged **`relate`** (required) and
  `relate-neo4j-hackathon` (recommended).
- A **persistent Relate store** a judge can inspect.
- **Working code** with Relate actually running.
- A **demo video, 1–2 minutes**.
- A README that directly answers **"how are you using Relate, and why?"**
  (mode, why that mode, what the graph models).

Status: repo/topics/store/licence/README are in place. The demo video is the
remaining hard requirement.

## 2. What the the reference submission / the reference submission reference does

`Health-Integration-Hub/the reference submission` is a placeholder that points at
`the reference submission`. The patterns worth borrowing (not their schema,
copy, assets or medical framing):

- **`JUDGES.md` with explicit 1 / 5 / 15-minute paths**, then a table mapping
  each criterion to where to look.
- **Relate is visibly the database**: a "Where Relate does the work" table in
  which every row names the exact source file.
- **Several Relate surfaces**: CLI, Python, Swift/Kotlin/C#, a **WebAssembly
  "try it" page**, and **MCP**.
- **Relate-native features**: `FULLTEXT INDEX` + `SEARCH … SCORE`, a
  `VECTOR INDEX`, constraints/indexes, transactions, `MERGE` idempotency,
  provenance traversals, read-only MCP snapshots.
- **A browser query playground** that runs the sample graph with Relate WASM.
- **Real-data credibility** and an explicit "Honest limits" section.

WellLoop should not copy their domain or content, but the **judge experience**
is exactly what the 30-point criterion rewards.

## 3. WellLoop audit

> **Status note.** The table below is the original audit snapshot. Every P0
> item except the demo video, and every P1/P2 item, is now implemented on
> `main` — see section 4. The remaining risk is the submission video, not the
> code.

| Criterion | WellLoop has | Gap |
|---|---|---|
| **Relate / connected context (30)** | Single-file `.rl`, real Cypher traversals (`NEXT_DAY`, phases, evidence lineage), constraints/indexes, `FULLTEXT habit_text`, read-only MCP, 25 presets, console with rows + timing, 3D graph, committed store | Relate is one page among five; the console is not the default judge path; query results do not highlight in the graph; the header search is client-side, so the full-text index is hidden; no path/"what connects these two?" explorer; no WASM try page |
| Functionality (25) | Full loop: pattern → experiment → evaluate → evidence | Demo video missing |
| Usefulness (20) | Clear N-of-1 story, honest limitations, calm UI | Synthetic data only; no bring-your-own-data path; privacy story is thin |
| Docs/repro (15) | One-command setup, committed store, `START_HERE.md`, reproducible sample, CI | No single `JUDGES.md` with 1/5/15-minute paths and a rubric map; judge path starts at the 3D export, not the Relate console |
| Creativity (10) | N-of-1 experiment engine as a graph | Relate usage is conventional; no vector index, no browser query playground, no novel traversal demo |

## 4. Implementation plan

### P0 — directly raises the 30-point Relate score

- [x] **Relate console as the first judge stop.** Add "Query the graph"
      entry points on Today/Evidence and surface the console.
- [x] **Highlight in graph + clickable result rows.** Every preset can dim the
      rest of the graph and highlight the returned nodes; clicking a row opens
      that node's popover. Show Cypher, rows and milliseconds.
- [x] **Relate-backed search.** Wire the header search to `/api/search`, which
      uses the `habit_text` full-text index, and show a "Relate FULLTEXT" badge
      alongside the client-side node search.
- [x] **Evidence-path action.** From any Insight/ExperimentResult popover,
      highlight `Insight → EvidenceWindow → Day → Sleep/Mood/Habit` (or the
      result equivalent) in the graph.
- [x] **`JUDGES.md`** with 1 / 5 / 15-minute paths and a rubric map.
- [ ] **Demo video, 1–2 minutes** (required). Script: `docs/DEMO_SCRIPT.md`.

### P1 — creativity and inventive Relate use

- [x] **`VECTOR INDEX` over habit/confounder text** with offline embeddings and
      a semantic-search demo (“late workout” → “evening walk”, “run”). Implemented
      as a deterministic 256-dim hashed-trigram embedding; the UI states that
      limit and shows the cosine score next to each hit.
- [x] **Path explorer (“what connects these two?”)** using `shortestPath`,
      highlighted in the graph, with the Cypher and timing. Also surfaced as
      **Ask the Graph** with six curated intents.
- [x] **Browser “Run queries” page** running the sample store with Relate
      WebAssembly (ideal) or a clearly-labelled static playground. Live at
      `/#run` (assets in `docs/try/`, served at `/run/`).
- [x] **Make MCP visible**: exact `relate serve --mcp --read-only` command,
      a Claude Desktop config snippet, and sample questions.

### P2 — polish

- [x] **Schema map** on the Relate page: label bubbles and relationship-type
      edges with counts, clickable to filter the graph.
- [x] **Privacy/limits card** in-app: single-file, local, synthetic, no
      auth/encryption, single process.
- [x] **Bring-your-own-data** import (JSON template; CSV is exported) so the
      product is not demo-only.
- [x] **Rubric map** in `JUDGES.md` and on the landing page, linking each
      criterion to the section/file that answers it.
- [x] **Copy Cypher** affordance on the Relate console, plus JSON/CSV export
      for an evaluated experiment.

## 5. Concrete Relate queries to expose

```cypher
// Full-text search over habit labels and notes
CALL db.index.fulltext.queryNodes('habit_text', $q)
YIELD node, score
RETURN node.id, node.label, node.notes, score
ORDER BY score DESC LIMIT 10
```

```cypher
// Evidence path
MATCH p=(i:Insight {id:$id})-[:SUPPORTED_BY]->(:EvidenceWindow)
        -[:CONTAINS]->(:Day)-[:HAS_SLEEP|HAS_MOOD|HAS_HABIT]->()
RETURN p LIMIT 1
```

```cypher
// Shortest path between two days
MATCH p=shortestPath((a:Day {date:$from})-[:NEXT_DAY*..30]-(b:Day {date:$to}))
RETURN p
```

```cypher
// Confounder reach
MATCH (c:Confounder)-[:OCCURS_ON|AFFECTS]->(x)
RETURN c.name, labels(x)[0] AS kind, count(*) AS touches
```

```cypher
// Vector search (P1)
CALL db.index.vector.queryNodes('habit_semantic', 5, $embedding)
YIELD node, score
RETURN node.id, node.label, score
```

## 6. Suggested judge path

1. **1 minute:** open the app, go to **Relate**, run three presets
   (`labels`, `next-day`, `evidence-lineage`), highlight the results, then open
   the **Graph** page and click a node.
2. **5 minutes:** run the copy-paste `relate query` commands against
   `examples/demo.rl`, then `make setup && make demo`.
3. **15 minutes:** create an experiment, check in, evaluate, and follow the
   evidence path.

## 7. Bottom line

WellLoop is strong on the idea, the domain and the complete loop. The risk is
that the 30-point Relate criterion rewards *visible, runnable* Relate use, and
the consumer UI currently hides it. The P0 set above makes Relate the
first-class thing a judge can see and run.
