# Agent design — investigation workflow (2.0)

This documents `WellLoop_2.0_Agentic_Wellness_Intelligence_Plan.md` as built:
the LangGraph investigation slice (phase 1) plus the graph v2 migration, durable
memory, the approval gate, evidence dimensions, semantic retrieval, MCP
mutations and the dedicated surface (phases 2–9).

The old fixed question→intent path is no longer the only way in: free text runs
the agent, while the curated intents remain deterministic, cacheable fast paths.

## What runs

```
START → understand_question → load_person_context → plan_investigation
      → validate_plan → execute_selected_tools → assess_evidence
      → (insufficient?) ── retry once with a wider window
      → compose_grounded_answer → persist_investigation_summary → END
```

Implemented as a `StateGraph` in `wellloop/agents/graph.py`. If `langgraph` is
not installed, the same node functions run through `run_sequential()` with the
same routing rules, so the feature degrades instead of breaking.

Budgets are enforced in code, not by asking the model nicely:

| Limit | Value |
|---|---|
| Tool calls per investigation | 8 (caller can lower it) |
| Revision loops | 1 |
| Wall-clock budget for tool execution | 8000 ms (`max_ms`) |
| Rows returned by `query_graph` | 50 |
| Planner steps accepted | 6 |

`execute_selected_tools` stops starting new tools once `max_ms` is spent and
records the remaining steps as `skipped: budget`.

## State

`wellloop/agents/state.py` holds references and summaries, never a copy of the
person's data: `question`, `person_id`, `outcome`, `window_days`, `context`,
`plan`, `notes`, `steps`, `trace`, `assessment`, `evidence`, `loops`,
`insufficient`, `answer`, `investigation_id`, `memoryStored`.

`AgentContext` carries the store, person id, provider and budgets.

## Tools

Registered in `wellloop/tools/` with a version, access class, JSON-schema
subset, row budget and handler. `GET /api/agent/tools` returns the catalog
(12 tools).

| Tool | Access | Backing |
|---|---|---|
| `inspect_person_context` | read | day range, coverage, habits |
| `compare_baseline` | read | recent vs previous period for energy / onset / duration |
| `discover_patterns` | read | `analytics.association` (bootstrap intervals) |
| `inspect_confounders` | read | confounders by day, or per experiment phase |
| `trace_evidence` | read | `Insight → EvidenceWindow → Day` |
| `inspect_temporal_context` | read | one day + prev/next, wake-up-day convention |
| `query_graph` | read | validated single-statement Cypher, no `CALL` |
| `assess_evidence` | read | the five evidence dimensions below |
| `recommend_next_experiment` | read | untested hypotheses from `analytics.what_to_test_next` |
| `recall_investigations` | read | `(:Person)-[:INVESTIGATED]->(:Investigation)` from memory |
| `semantic_search` | read | embedding similarity over habit text |
| `design_experiment` | **proposal** | writes an `ExperimentProposal`; never an experiment |

Access classes are `read`, `proposal` and `write`. No tool is `write`: the only
write paths are (a) a proposal that a person approves and (b) the app's own
endpoints. `design_experiment` returns `requiresApproval: true` with a
`proposalId`.

`query_graph` is defence in depth, not a security boundary: it rejects `CALL`,
requires a single `MATCH|WITH|RETURN` statement, blocks
`CREATE/MERGE/SET/DELETE/...` through `ai.validate_read_only`, and caps `LIMIT`.

### Planning triggers

`_draft_plan` adds steps on keyword triggers, so the plan is deterministic when
no model is configured:

| Trigger | Extra step |
|---|---|
| "before" / "previously" / "last time" / "what did we…" | `recall_investigations` |
| "similar" / "about" / "habits like" / "wording" | `semantic_search` |
| "test" / "experiment" / "try" / "next" | `design_experiment` (proposal) |

## Graph v2 and the migration

`wellloop/migrations/` holds additive, versioned migrations. `SCHEMA_VERSION = 2`
and the runner:

- records the version in `(:SchemaVersion {id: 'wellloop'})`;
- uses `IF NOT EXISTS` so it is re-runnable;
- copies the store once to `<store>.v1-backup` before the first migration and
  never overwrites an existing backup;
- compares node, relationship and per-label counts before and after, and aborts
  if existing data changed.

Migration 0002 adds uniqueness constraints for `Investigation`,
`ExperimentProposal`, `AuditEvent` and `SchemaVersion`. It adds **no data**, so
the committed demo store stays content-reproducible. The fingerprint helpers in
`wellloop/canonical.py`, `wellloop/migrations` and `wellloop/graph_export.py`
all exclude `SchemaVersion`, so opening a store never changes what the demo
shows or what `scripts/verify_sample.py` verifies.

The app applies pending migrations in the FastAPI `lifespan`, before serving
requests.

## Durable memory

`wellloop/memory/` writes one `(:Investigation)` node per investigation and
relates it with `(:Person)-[:INVESTIGATED]->(:Investigation)`. Properties are
`question`, `summary`, `outcome`, `windowDays`, `framework`, `claimCount`,
`insufficient`, `tools` and `createdAt`.

- `record()` is called by `persist_investigation_summary`; failures are logged
  and never break an answer, so a store that has not been migrated still works.
- `recent()` returns the newest investigations for a person.
- `search()` does keyword overlap as a cheap fallback next to `semantic_search`.

Answers now cite prior investigations ("you asked this before…") when
`recall_investigations` ran.

## Approval gate

`wellloop/approvals.py` is the human-in-the-loop boundary:

| Operation | Effect |
|---|---|
| `create()` | writes `(:ExperimentProposal {status: 'pending'})`, backfills `startDate` from `min(d.date)` |
| `approve()` | creates the experiment through `experiments.create_experiment`; **idempotent** — approving twice returns the same experiment |
| `reject()` | marks the proposal rejected without creating anything |
| `audit()` | writes `(:AuditEvent)` for created / approved / rejected decisions |

The agent can propose, but only a person can approve. In the UI the proposal
appears as a box with **Approve** and **Not now** buttons; nothing is created
until Approve is pressed.

## Evidence intelligence

`wellloop/evidence/quality.py` replaces a single opaque score with five named
dimensions: `sample`, `missingness`, `recency`, `confounders` and `effect`.
Each level comes with a stated reason, and the limits list those reasons. An
effect whose bootstrap interval spans zero is reported as `uncertain`, so the
answer can say the direction is not settled instead of overclaiming.

## Semantic retrieval

`wellloop/embeddings/` provides:

- `HashedTrigramProvider` — the default. 256-dimension hashed character
  trigrams, offline and deterministic. It finds shared wording ("walk" ↔
  "evening walk") without a model download.
- `PretrainedProvider` — optional, selected with `WELLLOOP_EMBEDDINGS=pretrained`.

`semantic_search` returns matches with a cosine score, and the UI states which
embedding produced it, so the result is not oversold.

## MCP mutations

`wellloop/mcp/server.py` exposes:

- `propose_experiment` — safe by default; writes a pending proposal only.
- `approve_proposal` — a mutation gated behind `WELLLOOP_MCP_WRITES=1`.

Without that environment variable the approval tool refuses, so an MCP client
cannot create an experiment by itself.

## Grounding rules

- Every claim carries a `kind` (`observation`, `association`, `context`,
  `hypothesis`), the tool that produced it, `n`, and source dates when they exist.
- The summary is computed from those claims, not written freely: for
  "Why has my energy been declining?" it answers *"has not moved meaningfully …
  the graph does not support a decline"* when the delta is inside the noise band
  (0.3 points for energy, 5 minutes for onset).
- Limits always include sample size, missingness and "an association is not
  proof of cause".
- With no data the answer is `insufficient` and says so.
- The model, when enabled, may only rewrite prose for an answer that already
  exists, and is told to keep every number identical.

## Providers

`wellloop/providers/base.py` defines the interface; `DeterministicProvider` is
the default and returns nothing (rules only). `wellloop/providers/opencode.py`
implements plan refinement and prose rewriting through `wellloop.ai.complete`.
Both calls return `None` on any failure, so the deterministic path continues.
Model-authored plans are filtered through `validate_plan`: unknown tools, write
tools and over-budget steps are dropped.

## API

```bash
curl -s localhost:8000/api/agent/tools | jq
curl -s -X POST localhost:8000/api/agent/investigate \
  -H 'content-type: application/json' \
  -d '{"question":"Why has my energy been declining?"}' \
  | jq '{framework, windowDays, steps: [.steps[].tool], summary: .answer.summary}'
curl -s localhost:8000/api/agent/proposals | jq
curl -s -X POST localhost:8000/api/agent/proposals/<id>/approve | jq
```

| Endpoint | Purpose |
|---|---|
| `GET /api/agent/tools` | tool contracts |
| `POST /api/agent/investigate` | run the workflow |
| `GET /api/agent/proposals` | list pending proposals |
| `POST /api/agent/proposals` | create a proposal explicitly |
| `GET /api/agent/proposals/{id}` | one proposal |
| `POST /api/agent/proposals/{id}/approve` | create the experiment (idempotent) |
| `POST /api/agent/proposals/{id}/reject` | decline without creating |

The response includes `framework` (`langgraph` or `sequential`), every executed
tool with its timing, the claims, the limits, the assessment, the proposal (if
any) and the budget used.

The web UI has **one Ask surface**: free text runs the agent, and the suggestion
chips below the box keep their curated, deterministic fast paths. Both render
into the same result area, so there is no separate "investigate" mode. `#ask`
deep-links to it.

## Tests

```bash
python -m pytest -q
```

53 tests cover the tool contracts, the acceptance question, the honest "no
decline" answer, the read-only guarantee, empty stores, the step budget, unknown
model-proposed tools, the migration's additivity, memory round-trips, the
approval gate's idempotency, evidence dimensions and embedding similarity.

## What remains

Phases 2–9 are implemented as described above. The remaining work is hardening
rather than new capability: a full Cypher parser/allowlist for `query_graph`
(today it is keyword defence), a checkpointer for resumable investigations, and
lesson-carrying memory beyond keyword/semantic recall.
