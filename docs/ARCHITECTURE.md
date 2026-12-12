# Architecture

## Shape

```text
Browser
  ├── calm dashboard: Today / Journal / Evidence / Experiments / Relate
  ├── Ask the Graph: question → Cypher → deterministic answer
  ├── dedicated full-screen Graph page (vendored 3d-force-graph)
  ├── node inspector, search, label filters, group toggles
  ├── 2D SVG evidence timeline
  └── read-only Cypher console
        │
        │ HTTP /api/*
        ▼
FastAPI (one process owns the store)
  ├── deterministic analytics + guardrails
  ├── Ask the Graph intent routing and query execution
  ├── plain-English → read-only Cypher (optional OpenCode, validated)
  ├── experiment lifecycle
  ├── graph payload for the views
  ├── whitelisted Relate query presets
  └── optional MCP domain tools
        │
        ▼
Neo4j Relate
  └── examples/demo.rl   (single-file store)
```

## Why one process owns the store

Relate is an embedded, single-process graph database. A directory-backed or
single-file store is used from one process; connections are thread-affine. The
FastAPI process opens the store in its lifespan and keeps every graph call on
that thread. Clients never open the `.rl` file.

This is a feature for the product: one person, one graph, one file. It is a
hard limit for a multi-user hosted service, which WellLoop does not claim to
be.

## Data flow

1. `wellloop/seed.py` generates 90 deterministic synthetic days and writes the
   graph with idempotent `MERGE` statements.
2. `wellloop/analytics.py` reads the graph and computes the association, phase
   comparison and experiment evaluation.
3. The result is written back as `ExperimentResult`, `EvidenceWindow` and
   `Insight` nodes, with `DERIVED_FROM` / `CONTAINS` / `SUPPORTED_BY` edges.
4. The API returns JSON; the web UI renders the same graph in 2D and 3D.
5. `wellloop/ask.py` routes a question to curated Cypher, computes the answer
   in Python, and returns the query text, rows and timing with the answer.
6. The optional MCP server exposes the product's questions, not raw writes.

## Ask the Graph

`wellloop/ask.py` is deliberately small and deterministic:

1. **Route.** Keyword/date routing (or an explicit `intent` from a suggested
   question) selects one of six intents: one night, habit ↔ sleep, phase
   comparison, evidence lineage, confounder check, next experiment.
2. **Retrieve.** Each intent runs one to three parameterised, read-only Cypher
   queries against the same store. The exact text is kept and returned.
3. **Compute.** Python owns every mean, delta, count and baseline. It never
   asks a model to calculate.
4. **Answer.** A template turns those numbers into plain language and evidence
   cards; the query text, row count and milliseconds accompany it.
5. **Explain (optional).** If an LLM key is configured, the model receives only
   the deterministic result JSON and returns a prose rewrite. It is displayed
   separately and cannot replace the computed answer.

Any new intent must run real Cypher, not a text search over a cached blob.

## The vector index is honest

`wellloop/text_embed.py` produces a 256-dimension vector from hashed character
 trigrams of the habit label, type and notes. It is offline and deterministic:
the same text gives the same vector on every machine, so the committed store
is reproducible.

It is **not** a pretrained semantic embedding. It matches shared wording
("walk" and "evening walk" share trigrams), not arbitrary synonyms. The UI
shows the cosine score, labels the card as a vector index, states the
limitation, and links each hit to the nights and mean onset of that habit type.

## Temporal rule

A `SleepSession` belongs to the **wake-up day**. A `MoodEntry` is that day's
morning check-in. A habit on day `D` affects the sleep on `D+1` through
`(:Day)-[:NEXT_DAY]->(:Day)`. The seed, analytics and UI all use this rule.

This avoids the classic same-day join bug where a late coffee is compared with
the sleep that already happened.

## Why a graph

The same `Day` node takes part in:

- the habit path (`Day → HabitEvent`),
- the sleep path (`Day → SleepSession`),
- the experiment window (`Experiment → Phase → Day`),
- the evidence path (`Insight → EvidenceWindow → Day`),
- and the confounder path (`Confounder → Day`).

A relational schema can store these rows, but the questions the product asks
are traversals: "which days support this claim?", "what changed between
phases?", "what should I test next?", "which confounders touched the
intervention?". Those are one walk in a graph and several joins plus
application logic in tables.

## Reference boundary

the reference submission / the reference submission is a reference for patterns only:

- a committed sample `.rl`,
- a judge-facing quick path,
- read-only MCP,
- provenance from a derived result to the observations.

WellLoop does not reuse its clinical vocabulary (LOINC, FHIR, OMOP), schema
labels, sample data, code, screenshots, copy or risk-centred 3D view. Its
domain, labels, queries, UI metaphor and demo story are its own.

## Limits

- Single-process, single-user.
- Whole graph in memory.
- No built-in authentication, RBAC or encryption.
- The association is observational.
- The graph view is a projection of the same store, not a second database.
- The demo is synthetic and not a medical device.
