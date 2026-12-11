# Graph schema

## Nodes

| Label | Purpose | Key properties |
|---|---|---|
| `Person` | The demo person | `id`, `displayName`, `timezone`, `createdAt` |
| `Day` | One calendar day, attributed to the wake-up day | `id`, `date`, `dayIndex`, `weekday`, `phase` |
| `SleepSession` | The night that ended on this day | `id`, `startAt`, `endAt`, `onsetMin`, `onsetTime`, `durationMin`, `quality` |
| `HabitEvent` | A habit or routine event | `id`, `type`, `label`, `time`, `value`, `notes` |
| `MoodEntry` | Morning energy, stress and mood | `id`, `energy`, `stress`, `mood`, `recordedAt`, `lateEntry` |
| `ActivitySession` | Exercise or activity | `id`, `type`, `startAt`, `durationMin`, `intensity`, `late` |
| `CheckIn` | Adherence for a day in an experiment | `id`, `status`, `adherence`, `notes`, `recordedAt` |
| `Confounder` | Travel, illness, late exercise, high stress | `name`, `label`, `kind` |
| `CoverageWindow` | A known data gap | `id`, `metric`, `state`, `date` |
| `Hypothesis` | A proposed relationship | `id`, `statement`, `createdAt`, `status` |
| `Experiment` | A structured N-of-1 experiment | `id`, `name`, `status`, `behaviour`, `startDate`, `endDate`, `primaryOutcome`, `secondaryOutcome`, `lockedAt` |
| `ExperimentPhase` | Baseline or intervention | `id`, `type`, `startDate`, `endDate` |
| `AnalysisPlan` | Frozen design before the intervention | `id`, `targetBehaviour`, `primaryOutcome`, `secondaryOutcome`, `minN`, `lockedAt` |
| `ExperimentResult` | Evaluation output | `id`, `status`, `summary`, `evaluatedAt`, `nBaseline`, `nIntervention`, `deltaOnsetMin`, `ciLow`, `ciHigh`, `deltaEnergy`, `adherenceRate`, `confounders` |
| `EvidenceWindow` | The window a claim used | `id`, `startDate`, `endDate`, `sampleSize`, `phase`, `missingDays` |
| `Insight` | A claim with an evidence path | `id`, `type`, `claimType`, `summary`, `createdAt`, `status` |
| `DataSource` | Provenance | `id`, `name`, `version` |
| `ImportRun` | Import metadata | `id`, `source`, `rows`, `at` |

## Relationships

| Relationship | From → To |
|---|---|
| `HAS_DAY` | `Person → Day` |
| `NEXT_DAY` | `Day → Day` |
| `HAS_SLEEP` | `Day → SleepSession` |
| `HAS_HABIT` | `Day → HabitEvent` |
| `HAS_MOOD` | `Day → MoodEntry` |
| `HAS_ACTIVITY` | `Day → ActivitySession` |
| `FOR_DAY` | `CheckIn → Day` |
| `FOR_EXPERIMENT` | `CheckIn → Experiment` |
| `OCCURS_ON` | `Confounder → Day` |
| `AFFECTS` | `Confounder → ExperimentPhase` |
| `COVERS` | `CoverageWindow → Day` |
| `HAS_HYPOTHESIS` | `Person → Hypothesis` |
| `HAS_EXPERIMENT` | `Person → Experiment` |
| `TESTS` | `Experiment → Hypothesis` |
| `HAS_PHASE` | `Experiment → ExperimentPhase` |
| `INCLUDES_DAY` | `ExperimentPhase → Day` |
| `HAS_ANALYSIS_PLAN` | `Experiment → AnalysisPlan` |
| `HAS_RESULT` | `Experiment → ExperimentResult` |
| `EVALUATES` | `ExperimentResult → AnalysisPlan` |
| `DERIVED_FROM` | `ExperimentResult → EvidenceWindow` |
| `CONTAINS` | `EvidenceWindow → Day` |
| `HAS_INSIGHT` | `Person → Insight` |
| `GENERATED_FROM` | `Insight → Hypothesis` |
| `SUPPORTED_BY` | `Insight → EvidenceWindow` |
| `RELATES_TO` | `Insight → ExperimentResult` |
| `FROM_SOURCE` | Observation/session/habit → `DataSource` |

## Temporal semantics

- `Day.date` is the wake-up day.
- `SleepSession.onsetMin` is minutes after 22:00. It can exceed 120 for a
  post-midnight onset.
- `MoodEntry.recordedAt` records when the entry was made; `lateEntry` flags a
  late entry. Do not collapse `observed` and `recorded` time.
- A habit on `D` is linked to the sleep that ended on `D+1` via `NEXT_DAY`.

## Example queries

Evidence lineage:

```cypher
MATCH (i:Insight {id: 'insight-caffeine-sleep-energy'})
      -[:SUPPORTED_BY]->(w:EvidenceWindow)
      -[:CONTAINS]->(d:Day)
RETURN count(DISTINCT d) AS days, w.sampleSize AS n
```

Phase comparison:

```cypher
MATCH (e:Experiment {id: 'exp-caffeine-2pm'})
      -[:HAS_PHASE]->(p:ExperimentPhase)
      -[:INCLUDES_DAY]->(d:Day)
      -[:NEXT_DAY]->(:Day)-[:HAS_MOOD]->(m:MoodEntry)
RETURN p.type AS phase, count(d) AS days, avg(m.energy) AS energy
ORDER BY phase
```

Untested hypotheses:

```cypher
MATCH (h:Hypothesis)
WHERE NOT EXISTS { MATCH (:Experiment)-[:TESTS]->(h) }
RETURN h.statement
```

## Constraints and indexes

See `wellloop/schema.cypher`:

- uniqueness on every entity `id`,
- a unique `Confounder.name`,
- indexes on `Day.personId`, `Day.dayIndex`, `Day.date`,
  `HabitEvent.type` and `Experiment.status`,
- a full-text index on `HabitEvent.label` and `HabitEvent.notes`.
