# Experiments

## Lifecycle

```text
not_started
  → baseline_in_progress
  → intervention_in_progress
  → ready_for_evaluation
  → evaluated | inconclusive
  → archived / stopped
```

The demo contains:

- `exp-caffeine-2pm` — completed and evaluated.
- `exp-evening-walk` — active in the intervention phase.

## Design

An experiment captures:

- name and hypothesis;
- target behaviour;
- baseline and intervention durations;
- primary and secondary outcomes;
- a minimum complete-day threshold (`minN`);
- a locked analysis plan;
- daily adherence check-ins;
- confounders.

The analysis plan is written as an `AnalysisPlan` node with `lockedAt` before
the intervention starts. The result is linked back to it with `EVALUATES`.
This is a pre-registration, not a post-hoc narrative.

## Adherence

`CheckIn` has three states:

- `done` — the behaviour happened.
- `skipped` — the behaviour did not happen.
- `unknown` — no reliable answer (for example, a missing day).

`adherenceRate` is `done / (done + skipped)`. `unknown` counts are reported
but do not inflate adherence.

## Evaluation

For each phase, the evaluator reads the days included in that phase and the
**next day's** sleep onset and energy:

```cypher
(p:ExperimentPhase)-[:INCLUDES_DAY]->(d:Day)
(d)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
(d)-[:NEXT_DAY]->(:Day)-[:HAS_MOOD]->(m:MoodEntry)
```

It reports:

- complete days per phase (`n`);
- missing days;
- adherence;
- confounders in the intervention window;
- the difference in the outcome unit;
- a percentile bootstrap 95% interval;
- a plain-language result.

## Guardrails

- Fewer than `minN` complete nights in either phase → `inconclusive`.
- Adherence below 60% → `inconclusive`.
- A 95% interval that includes no change → `inconclusive`.
- Missing days are excluded, never scored as zero.
- Observational patterns never use causal language.

## API

```text
GET  /api/experiments
GET  /api/experiments/{id}
POST /api/experiments
POST /api/experiments/{id}/checkins
POST /api/experiments/{id}/evaluate
GET  /api/export/experiment/{id}.md
```

The Experiment Studio uses the same endpoints.

## Why a graph

The experiment is not a row with a result column. It is a subgraph:

```text
Experiment → Phase → Day → Sleep/Habit/Mood
     ↑          ↑
  Plan        CheckIn
     ↓
  Result → EvidenceWindow → Day
     ↓
  Insight → Hypothesis
```

That is what makes "which days support this?", "what changed?", and "what
should I test next?" one traversal.
