# Agent design — investigation workflow (2.0 Phase 1)

This is the first vertical slice of `WellLoop_2.0_Agentic_Wellness_Intelligence_Plan.md`.
It replaces the fixed question→intent path as the *primary* Ask experience while
keeping the curated intents as deterministic fallbacks.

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
| Rows returned by `query_graph` | 50 |
| Planner steps accepted | 6 |

## State

`wellloop/agents/state.py` holds references and summaries, never a copy of the
person's data: `question`, `outcome`, `window_days`, `context`, `plan`, `steps`,
`trace`, `assessment`, `evidence`, `answer`, `loops`, `investigation_id`.

## Tools

Registered in `wellloop/tools/` with a version, access class, JSON-schema subset,
row budget and handler. `GET /api/agent/tools` returns the catalog.

| Tool | Access | Backing |
|---|---|---|
| `inspect_person_context` | read | day range, coverage, habits |
| `compare_baseline` | read | recent vs previous period for energy / onset / duration |
| `discover_patterns` | read | `analytics.association` (bootstrap intervals) |
| `inspect_confounders` | read | confounders by day, or per experiment phase |
| `trace_evidence` | read | `Insight → EvidenceWindow → Day` |
| `inspect_temporal_context` | read | one day + prev/next, wake-up-day convention |
| `query_graph` | read | validated single-statement Cypher, no `CALL` |
| `assess_evidence` | read | sample size, missingness, window → usable/thin/insufficient |
| `recommend_next_experiment` | read | untested hypotheses from `analytics.what_to_test_next` |
| `design_experiment` | **proposal** | a plan only; `created: false`, `requiresApproval: true` |

No tool has `write` access. The only write path in the product is still the
app's own endpoints, and experiment creation will require an approval interrupt
before it gets a tool.

`query_graph` is defence in depth, not a security boundary: it rejects
`CALL`, requires a single `MATCH|WITH|RETURN` statement, blocks `CREATE/MERGE/
SET/DELETE/...` through `ai.validate_read_only`, and caps `LIMIT`. A full
parser/allowlist is still on the Phase 7 list.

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
  -d '{"question":"Why has my energy been declining?"}' | jq '{framework, windowDays, steps: [.steps[].tool], summary: .answer.summary}'
```

The response includes `framework` (`langgraph` or `sequential`), every executed
tool with its timing, the claims, the limits, the assessment and the budget used.

The web UI has **one Ask surface**: free text runs the agent, and the suggestion
chips below the box keep their curated, deterministic fast paths. Both render
into the same result area, so there is no separate "investigate" mode.

## Persistence

`persist_investigation_summary` keeps the last 50 investigations in process
(`RECENT_INVESTIGATIONS`). Durable storage needs the Phase 2 additive schema
(`InvestigationSummary`, `InvestigationStep`), so nothing is written to the
store yet — the slice stays strictly read-only.

## Tests

```bash
python -m pytest tests/tools tests/agents -q
```

- `tests/tools/test_tool_contracts.py` — schema shape, unknown/required
  arguments, write refusal, row bounds, proposal-only experiment design.
- `tests/agents/test_investigation.py` — the acceptance question, the honest
  "no decline" answer, read-only guarantee, empty-store behaviour, step budget,
  dropping an unknown tool proposed by a model, question parsing.

## Not implemented (later phases)

Phase 2 graph v2 + migration, Phase 3 durable memory, Phase 4 experiment agent
with approval interrupts, Phase 5 evidence intelligence beyond the current
assessment, Phase 6 pretrained embeddings, Phase 7 MCP mutations, Phase 8 the
dedicated Ask WellLoop surface, Phase 9 hardening. The code layout leaves room
for `wellloop/agents/checkpoints.py`, `wellloop/memory/`, `wellloop/evidence/`
and `wellloop/migrations/` without moving existing modules.
