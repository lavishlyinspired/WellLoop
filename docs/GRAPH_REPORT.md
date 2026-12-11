# WellLoop graph report

_Generated from `examples/demo.rl` by `scripts/graph_report.py`. Synthetic data._

## Store

- Path: `/Users/akash/KG_Projects/WellLoop/examples/demo.rl`
- Person: `demo-person`
- Nodes: 449
- Relationships: 1063

## Nodes

| Label | Count |
|---|---:|
| HabitEvent | 103 |
| Day | 90 |
| SleepSession | 87 |
| MoodEntry | 84 |
| CheckIn | 48 |
| CoverageWindow | 9 |
| ActivitySession | 4 |
| Confounder | 4 |
| ExperimentPhase | 4 |
| Hypothesis | 3 |
| EvidenceWindow | 3 |
| Experiment | 2 |
| AnalysisPlan | 2 |
| Insight | 2 |
| Person | 1 |
| DataSource | 1 |
| ImportRun | 1 |
| ExperimentResult | 1 |

## Relationships

| Type | Count |
|---|---:|
| FROM_SOURCE | 278 |
| CONTAINS | 124 |
| HAS_HABIT | 103 |
| HAS_DAY | 90 |
| NEXT_DAY | 89 |
| HAS_SLEEP | 87 |
| HAS_MOOD | 84 |
| INCLUDES_DAY | 48 |
| FOR_DAY | 48 |
| FOR_EXPERIMENT | 48 |
| OCCURS_ON | 19 |
| COVERS | 9 |
| AFFECTS | 7 |
| HAS_ACTIVITY | 4 |
| HAS_PHASE | 4 |
| HAS_HYPOTHESIS | 3 |
| SUPPORTED_BY | 3 |
| HAS_EXPERIMENT | 2 |
| HAS_INSIGHT | 2 |
| TESTS | 2 |
| HAS_ANALYSIS_PLAN | 2 |
| GENERATED_FROM | 2 |
| DERIVED_FROM | 2 |
| HAS_RESULT | 1 |
| EVALUATES | 1 |
| RELATES_TO | 1 |

## The demo question

> Why has my energy been lower, and what could I test?

### Association

On days with afternoon caffeine, sleep onset was 45 minutes later on average (n=31 vs 55), and next-day energy was lower by 0.6 points. This is an association in your own data, not proof that caffeine caused the difference.

- Window: 2026-09-12 to 2026-12-10
- Caffeine days: 33 (31 with a sleep outcome)
- No-caffeine days: 57 (55 with a sleep outcome)
- Onset difference: 44.6 min (95% CI 30.9 to 58.8)
- Energy difference: -0.64 points

### The experiment it led to

Sleep onset moved 41 minutes earlier during the intervention (baseline 112 min after 22:00, intervention 71 min; 95% CI -67 to -15). Next-day energy changed by +0.6 points. Adherence was 88%. Confounders in the intervention window: high_stress, illness, late_exercise.

- Status: **evaluated**
- Baseline n: 14, intervention n: 18
- Adherence: 88%
- Confounders in the intervention window: high_stress, illness, late_exercise

### Evidence path

One walk from the insight to the days and observations behind it:

```cypher
MATCH (i:Insight {id: 'insight-caffeine-sleep-energy'})
      -[:SUPPORTED_BY]->(w:EvidenceWindow)
      -[:CONTAINS]->(d:Day)
OPTIONAL MATCH (d)-[:HAS_HABIT]->(h:HabitEvent)
OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
OPTIONAL MATCH (d)-[:NEXT_DAY]->(:Day)-[:HAS_MOOD]->(m:MoodEntry)
RETURN d.date, h.type, s.onsetMin, m.energy
```

- Evidence days: 90

### What to test next

- **Screen time after 22:00 may be associated with later sleep onset.** (score 2; you logged 32 late-screen nights; it has never been tested)

## Why this is a graph

```mermaid
flowchart LR
  P((Person)) -->|HAS_DAY| D((Day))
  D -->|NEXT_DAY| D2((Next day))
  D -->|HAS_HABIT| H((HabitEvent))
  D -->|HAS_MOOD| M((MoodEntry))
  D2 -->|HAS_SLEEP| S((SleepSession))
  E((Experiment)) -->|HAS_PHASE| PH((Phase))
  PH -->|INCLUDES_DAY| D
  R((Result)) -->|DERIVED_FROM| W((EvidenceWindow))
  W -->|CONTAINS| D
  I((Insight)) -->|SUPPORTED_BY| W
```

The same `Day` takes part in the habit path, the sleep path, the experiment
window and the evidence window. That shared node is the context.
