# WellLoop --- Personal Wellness Experiment OS

## Neo4j Relate Hackathon: Product, Differentiation, Architecture, MVP and Implementation Blueprint

**Working name:** WellLoop\
**Tagline:** Understand your patterns. Experiment with your habits.
Improve your wellbeing.\
**Product category:** Personal wellness intelligence and experimentation
platform\
**Platforms:** Web (hackathon cut); mobile later\
**Hackathon technology:** Neo4j Relate\
**Primary MVP focus:** Sleep & Energy Intelligence\
**Signature differentiator:** Personal Wellness Experiment Engine

------------------------------------------------------------------------

# 1. Executive Summary

WellLoop is a personal wellness platform that connects a person's
everyday health and lifestyle context---sleep, activity, habits,
nutrition, mood, stress, routines and self-reported energy---into a
connected personal graph.

Instead of merely displaying wearable metrics or generating generic
wellness advice, WellLoop helps a person:

1.  **Understand** their personal patterns using connected longitudinal
    context.
2.  **Discover** relationships between habits, routines and wellness
    outcomes.
3.  **Experiment** with a specific behaviour change using a structured,
    measurable personal experiment.
4.  **Evaluate** whether the change appears to have helped, using the
    person's own data and clearly stated limitations.
5.  **Improve** their routines through an ongoing learning loop.

The product is not a medical diagnosis or treatment system. It is an
everyday wellness intelligence and self-experimentation tool.

The initial MVP deliberately narrows the domain to **sleep and energy**.
It should support daily check-ins, sleep/activity data, habit events,
personal pattern discovery, experiment creation and experiment
evaluation. Nutrition, hydration, stress, recovery and health-record
integrations can be added later.

The core strategic decision is to make the **Personal Experiment
Engine** the product's signature capability. Basic dashboards and
correlations are not sufficiently differentiated: products such as Oura
already provide trends and associations between tagged habits and
biometric data. WellLoop should go beyond passive correlation by helping
a user define a hypothesis, establish a baseline, run an intervention
phase, track adherence and confounders, and evaluate the outcome
transparently.

------------------------------------------------------------------------

# 2. Hackathon Context and Relate Requirements

The project is intended for the Neo4j Relate hackathon.

## 2.1 Hackathon framing

The hackathon theme is **"Context, connected."** The opportunity is to show
how an embedded graph preserves connected context and makes it usable to an
application or an agent.

The official page (checked 11 December 2026) specifies:

-   A public GitHub repository with the topic **`relate`** (required; also add
    `relate-neo4j-hackathon`).
-   A **persistent Relate store** -- a directory or a single `.rl` file --
    that judges can inspect.
-   **Working code** with Relate actually running, or the prompts used.
-   A **README** that answers one question directly: *how are you using
    Relate, and why?* It must name the chosen mode (in memory, directory or
    single file) and the path to the persistent store.
-   A **1--2 minute demo video**.
-   A project description stating the use case and **what connects to what**.

Submissions close **11 December 2026 at 6:00 p.m. PST** (02:00 UTC on
12 December; 07:30 IST on 12 December). Public voting runs to 16 December,
judging 11--16 December, and winners are announced 17 December.

The gallery is large (539 submissions, 1,906 participants) and includes a
polished local-health-graph entry (the reference submission / the reference submission). WellLoop must
compete on focus, runnability and graph-native reasoning, not on surface area.

Official hackathon page: https://relate.devpost.com/

## 2.2 Why Relate belongs at the centre of WellLoop

WellLoop needs to connect context across time and across domains:

-   A person's daily logs
-   Sleep sessions
-   Activity sessions
-   Habit events
-   Mood and energy check-ins
-   Wellness goals
-   Hypotheses
-   Experiments and their phases
-   Evidence windows
-   Experiment outcomes
-   Data sources and provenance

A relational table or isolated metric dashboard can store individual
records, but the graph makes it natural to traverse the relationships
between a person's habits, daily context, observations, experiments and
outcomes.

Relate should be the persistent connected-context layer and source of
truth for the application's graph model. Python services should perform
deterministic statistical calculations, and the language model should
explain results and help the user interact with the system. The model
should not be treated as the authority for numerical evaluation.

## 2.3 How WellLoop maps to the judging rubric

| Criterion | Points | What judges look for | WellLoop's answer |
|---|---:|---|---|
| Creativity | 10 | A fresh idea or an inventive use of Relate | Structured N-of-1 experiments as a graph, not another dashboard |
| Relate and connected context | 30 | Relationships drive the main use case; judges can run and explore it easily | Phase comparison, evidence lineage, temporal paths and "what to test next" are traversals; a committed sample `.rl`, one-command queries, and a zero-install 3D export |
| Functionality and completeness | 25 | How much of the core use case works | One complete loop: question → evidence → experiment → evaluation |
| Usefulness | 20 | A real problem for a clear user | People who want to learn from their own wellness data without becoming analysts |
| Documentation and reproducibility | 15 | The README explains it and lets judges try it | `START_HERE.md` quick paths, a seeded store, exact CLI commands, embedded screenshots, CI that runs the tests, and `make verify` for the store's canonical fingerprint |

The 30-point category explicitly includes *how easily judges can use the
submission, run it, and explore it*. Reproducibility is therefore worth far
more than the separate 15 documentation points. Treat it as a product
feature, not a final step.

------------------------------------------------------------------------

# 3. Product Concept

## 3.1 Product definition

**WellLoop --- Personal Wellness Experiment OS**

WellLoop is a personal wellness intelligence platform that turns
everyday lifestyle data into understandable patterns and structured
personal experiments.

It is designed around the loop:

**Understand → Discover → Experiment → Evaluate → Improve**

### Understand

Build a longitudinal picture of the user's daily context from sleep,
activity, habits, mood and energy.

### Discover

Identify patterns worth investigating, such as whether late caffeine
days tend to coincide with later sleep or lower next-day energy.

### Experiment

Help the user test one manageable behaviour change with a defined
hypothesis, baseline period, intervention period and outcome measure.

### Evaluate

Compare the baseline and intervention periods, account for adherence and
available context, and explain what the data can and cannot support.

### Improve

Use the result to inform the next experiment or routine adjustment.

## 3.2 Intended user

The initial target is a person who wants to understand and improve
everyday wellbeing using their own data, without needing to become a
data analyst.

The product should be useful even if the user does not own a wearable.
Manual check-ins and CSV import must provide a functional path. Wearable
integrations can enrich the experience but should not be a hard
dependency for the MVP.

## 3.3 Product boundaries

WellLoop is a wellness and self-observation product. It must not:

-   Diagnose diseases.
-   Recommend medication or treatment.
-   Present correlations as proof of causation.
-   Tell users to ignore clinical advice.
-   Generate unsupported medical risk scores.
-   Pretend that incomplete or missing data is evidence of a negative
    result.

Where users enter medical information, the application should make the
boundaries especially clear and should avoid turning the MVP into a
clinical decision-support system.

------------------------------------------------------------------------

# 4. Competitive Analysis and Differentiation

## 4.1 the reference submission / the reference submission

The research examined the project **the reference submission: My Local Health
Graph, Not the Cloud's**, associated with the reference submission.

References:

-   GitHub: https://github.com/the reference submission
-   Devpost:
    https://devpost.com/software/the reference submission-my-local-health-graph-not-the-cloud-s
-   Demo: https://the reference submission.mabu.red/try/

The project focuses on a local personal health graph and
medical/clinical intelligence. Its described capabilities include:

-   Connecting laboratory reports and wearable data.
-   Clinical terminology and context such as FHIR, LOINC and OMOP-style
    concepts.
-   Reference ranges and evidence from studies or guidelines.
-   Health-related risk scores.
-   Provenance and evidence traceability.
-   A dashboard and read-only MCP interface for AI interaction.
-   An embedded Relate graph stored locally, including a sample `.rl`
    graph.
-   A local-first privacy approach.

The repository and project description discussed reference ranges,
studies/guidelines, risks and risk scoring. Exact counts differed
between descriptions and should not be repeated as a fixed claim without
checking the latest repository.

The project is described as being in development/TestFlight rather than
as a generally available App Store product.

### What WellLoop should learn from the reference submission

-   A local graph can be a strong Relate use case.
-   A graph should be inspectable, not hidden behind an AI chat
    interface.
-   Provenance matters: users should be able to see which observations
    support an insight.
-   MCP can expose graph-backed context to an AI assistant.
-   Privacy should be an architectural concern, not merely a marketing
    statement.

### How WellLoop differs

  -----------------------------------------------------------------------
  Dimension               the reference submission /            WellLoop
                          the reference submission           
  ----------------------- ----------------------- -----------------------
  Primary domain          Clinical/personal       Everyday wellness
                          health records and      behaviour and
                          medical context         self-experimentation

  Main inputs             Lab reports, wearable   Sleep, activity,
                          data, clinical          habits, mood, stress,
                          terminology and         routines and energy
                          evidence                

  Main question           What does my health     Which everyday
                          data and medical        behaviours may be
                          context indicate?       associated with how I
                                                  feel, and what can I
                                                  test?

  Main output             Health context,         Personal patterns,
                          evidence and            structured experiments
                          risk-oriented insights  and transparent
                                                  outcomes

  Signature workflow      Connect health data and Hypothesise, establish
                          interpret it            baseline, intervene,
                                                  measure and evaluate

  Intended boundary       Health information and  Non-diagnostic everyday
                          clinical context        wellness
  -----------------------------------------------------------------------

The differentiation is not simply "we also use a local graph." The
product distinction is the structured experiment loop.

## 4.2 Oura and wearable dashboards

Oura already offers sleep, readiness, activity, stress and trend views.
Its Discovery Hub can surface associations between tagged
activities/habits and biometric trends. Its documentation describes a
baseline requirement for some insights (for example, at least 14 of the
last 30 days).

This is important competitive evidence: **basic habit-to-biometrics
correlation is not a defensible differentiator by itself.**

WellLoop must go further:

-   Let the user define a specific hypothesis.
-   Capture a baseline period before the intervention.
-   Define an intervention and a measurable outcome.
-   Track adherence rather than assuming the user followed the plan.
-   Record context and potential confounders.
-   Compare baseline and intervention windows.
-   Show sample size, missing data and uncertainty.
-   Preserve experiment history in the graph.
-   Help the user decide what to test next.

Oura references:

-   Trends: https://support.ouraring.com/
-   Discovery Hub: https://ouraring.com/

The exact current Oura feature behaviour and eligibility should be
verified against its live documentation before making detailed
competitive claims.

## 4.3 Apple Health

Apple Health is a data aggregation and permission-controlled
health/fitness platform. HealthKit allows approved applications to
request access to supported health and fitness data with user
authorisation.

WellLoop should treat Apple Health as a possible data source, not as its
product identity. The value of WellLoop is the graph-backed
interpretation and experiment workflow built on top of the data.

Official documentation:

-   HealthKit: https://developer.apple.com/documentation/healthkit
-   HealthKit authorisation:
    https://developer.apple.com/documentation/healthkit/authorizing_access_to_health_data
-   Apple privacy: https://www.apple.com/privacy/

## 4.4 Android Health Connect

Android Health Connect supports a range of health and fitness data
categories, including activity, sleep, nutrition, body measurements,
vitals and wellness-related data. It provides user-controlled
permissions and on-device data handling.

WellLoop can integrate it as an Android data adapter. The application
should request only the data types needed for its current features.

Official documentation:

-   Health Connect:
    https://developer.android.com/health-and-fitness/guides/health-connect
-   Data types:
    https://developer.android.com/health-and-fitness/guides/health-connect/data-types
-   Permissions and policy:
    https://developer.android.com/health-and-fitness/guides/health-connect/develop/get-started

## 4.5 Defensible positioning

**Weak positioning:** "An AI wellness app that finds correlations in
your wearable data."

**Stronger positioning:** "A personal wellness experiment platform that
turns connected daily context into measurable, user-led experiments and
learns from the results."

The differentiating capabilities should be:

1.  A connected longitudinal wellness graph.
2.  A structured personal experiment lifecycle.
3.  Explicit baseline and intervention windows.
4.  Adherence and confounder tracking.
5.  Transparent, evidence-linked evaluation.
6.  A history of what the user tried and what happened.

Do not claim that no other product does any of these things without a
more comprehensive market review. The goal is to make the combination
and execution distinctive.

## 4.6 What to borrow from the reference projects (and what not to)

The two links in the brief point at the same codebase: the
`Health-Integration-Hub/the reference submission` repository is a placeholder that sends
readers to `the reference submission`. It is Apache-2.0 and a direct
competitor in this hackathon. Borrow **patterns**, not code, labels, copy or
visual identity.

### Worth borrowing

-   A judge-facing quick-start file with 1-minute, 5-minute and 15-minute
    paths. Name it `START_HERE.md` rather than `JUDGES.md`; the content
    matters more than the filename.
-   A committed synthetic sample store (`examples/demo.rl`), the fixtures that
    built it and a rebuild script.
-   A README section that maps each feature to the Relate capability it uses
    and the file that implements it. Give the section an original title, for
    example "Relate is the product".
-   Copy-paste `relate query --read-only` commands with expected output.
-   Idempotent import with `MERGE`, `UNWIND` over a list of maps, constraints
    and indexes, and `conn.autocommit = False` for atomic loads.
-   A read-only MCP server (`relate serve --mcp --read-only`) with a small
    number of domain tools on top.
-   Provenance: every derived insight or result links to the observations and
    the evidence window it used.
-   An "honest limits" section and disclosure of AI tooling.
-   A browser/WASM demo if time allows; it removes all installation friction.
-   A graph view generated from the same store, using Relate's own
    `relate.viz` helper or a standard library.

### Do not borrow

-   Clinical vocabulary (LOINC, FHIR, OMOP), lab reports, reference ranges,
    risk scores or guideline text.
-   Their schema labels and relationship names (`Patient`, `Observation`,
    `DiagnosticReport`, `HealthRisk`, `MARKER_OF`, `ScoreResult`, ...).
-   Their sample `.rl`, fixtures, screenshots, diagrams, README prose or query
    text.
-   Their positioning ("my local health graph, not the cloud's"), AES vault,
    QR pairing, multi-runtime code generation, doctor's letter or 3D risk hub.
-   Any code copy-paste without an Apache-2.0 notice. Reimplement the idea
    instead.

If the README mentions inspiration, say it plainly once and then make every
artifact unmistakably WellLoop's: different domain, different labels,
different queries, different visual metaphor and a different demo story.

------------------------------------------------------------------------

# 5. Product Experience and UI

The shipped product is a calm, pastel dashboard with five pages: **Today**,
**Evidence**, **Experiments**, **Graph** and **Relate**. The first three and
Relate are consumer-facing surfaces; **Graph** is a dedicated, full-bleed page
where the knowledge graph gets the entire canvas. Mobile gets the same five
surfaces through a floating bottom bar.

## 5.1 Screen 1 --- My Wellness Today

Purpose: Give the user a concise view of today's wellness context.

Suggested content:

-   Sleep duration and sleep timing.
-   Activity summary.
-   Resting heart rate and HRV, if available and permitted.
-   Self-reported energy.
-   Self-reported stress or mood.
-   Today's relevant habits.
-   Current experiment and today's check-in.
-   Missing-data indicators.

Example layout:

``` text
┌─────────────────────────────────────────────────────┐
│ WellLoop                              Today         │
│ Good morning                                       │
│                                                     │
│  Sleep          Activity         Energy             │
│  7h 20m         6,420 steps      7 / 10             │
│                                                     │
│  Your context                                       │
│  • Slept 35 min later than your usual bedtime       │
│  • Activity was close to your 7-day average         │
│  • Energy check-in is available                     │
│                                                     │
│  Active experiment                                  │
│  Avoid caffeine after 2 PM                          │
│  Day 4 of 14 · Check in                             │
│                                                     │
│  [Complete daily check-in]                          │
└─────────────────────────────────────────────────────┘
```

All values above are illustrative demo values, not real user data.

## 5.2 Screen 2 --- My Wellness Graph

Purpose: Make the connected context visible and explorable.

Example graph concepts:

-   Afternoon caffeine → bedtime.
-   Evening exercise → sleep timing.
-   Sleep duration/quality → next-day energy.
-   Stress context → sleep quality.
-   Experiment → intervention days → observations → result.

The UI should visually distinguish:

-   **Observed facts:** directly recorded data.
-   **Associations:** statistical relationships found in the data.
-   **Hypotheses:** explanations the user wants to test.
-   **Experiment results:** comparisons from a defined experiment.
-   **Unknown or missing context:** information not yet collected.

Do not display a visually compelling graph in a way that implies every
edge is causal.

## 5.3 Screen 3 --- Personal Insights

Purpose: Explain patterns in plain language while keeping evidence
visible.

Example insight:

> On days when you logged afternoon caffeine, your recorded bedtime was
> later on average. This is an association in your current data, not
> proof that caffeine caused the difference.

Every insight should show:

-   The observation window.
-   Number of relevant days.
-   The compared groups or conditions.
-   The metric being compared.
-   Missing-data limitations.
-   Potential confounders, where known.
-   A path to inspect the supporting graph records.

Avoid presenting an insight without its evidence window and sample size.

## 5.4 Screen 4 --- Experiment Studio

Purpose: Create, manage and evaluate a personal wellness experiment.

An experiment should capture:

-   Name.
-   User's hypothesis.
-   Behaviour to change.
-   Baseline duration.
-   Intervention duration.
-   Primary outcome measure.
-   Optional secondary outcome measures.
-   Target adherence.
-   Start and end dates.
-   Relevant context/confounders.
-   Daily check-ins.
-   Evaluation status and result.

Example:

``` text
Experiment: Avoid caffeine after 2 PM

Hypothesis:
If I avoid caffeine after 2 PM, my sleep onset may become earlier
and my next-day energy may improve.

Baseline:
7 days

Intervention:
14 days

Primary outcome:
Sleep onset time

Secondary outcome:
Next-day energy rating

Adherence:
Did I avoid caffeine after 2 PM today? Yes / No

Potential confounders:
Travel, illness, unusually high stress, late exercise.

Evaluation:
Compare baseline and intervention windows, show adherence,
sample size, missing days and uncertainty.
```

This is an illustrative experiment, not medical advice.

## 5.5 The graph is the product -- a dedicated time landscape

The dashboard is the friendly face; the graph is the intelligence underneath.
Rather than squeezing the graph into a side panel, it gets its own full-screen
**Graph** page: the dashboard cards stay readable, and a judge can switch to a
view where Relate fills the whole window. Every card that mentions a pattern
links into the graph.

Recommended metaphor: **time as a spatial axis.**

-   **x-axis:** calendar date, all 90 days, with periodic date labels.
-   **y-axis:** the outcome (sleep onset or energy), with habits above and
    check-ins below the day line.
-   **z-axis (depth):** experiment phase, with baseline behind and intervention
    in front.
-   Days are nodes; habit events, sleep sessions and energy check-ins are
    satellites attached to their day.
-   The experiment, phases, analysis plan, result, evidence window, insight and
    hypothesis sit in a separate cluster above the timeline, connected by
    `HAS_PHASE`, `HAS_RESULT`, `DERIVED_FROM`, `SUPPORTED_BY`,
    `GENERATED_FROM` and `TESTS`.
-   Confounders appear where they occur, so a judge sees why an outlier is
    flagged rather than silently dropped.

This makes the product's hardest idea -- temporal alignment -- visible. A
risk-hub layout would communicate the wrong product.

### Implementation

-   Generate the payload with the same `graph_payload` query the app serves at
    `/api/graph`. Do not let the graph view become a second source of truth.
-   Use `3d-force-graph` (vendored). The library is not the differentiator; the
    fixed timeline layout is. Pin every position so the same store always looks
    the same.
-   Ship a **zero-install static export** as well as the in-app view.
    `scripts/export_3d.py` writes `docs/demo/wellloop-3d.html`: one
    self-contained file with the library, the graph payload and the renderer
    inlined, so a judge can double-click it with no server, no install and no
    network. WebGL is the only requirement. The page is published with GitHub
    Pages from `docs/`, so the live URL is
    <https://lavishlyinspired.github.io/WellLoop/>; `docs/index.html` redirects
    to it.
-   Declutter labels in screen space: hide labels that would overlap, keep
    priority for Person, Experiment, Result, Insight, Hypothesis, Confounders
    and every 21st day.
-   Add a node inspector (all properties and every incoming/outgoing
    relationship), a label-group filter row, search, orbit, zoom and a top view.
-   Add a **read-only Cypher console**: a whitelist of real queries with the
    exact Cypher, rows and timing. This is the clearest way to show judges that
    Relate is the database, not a cache.
-   Provide a **2D evidence timeline** on the Evidence page for performance and
    accessibility. Keep the graph seeded and deterministic.

A browser/WASM "try it" page is a stretch goal: load the sample store and run
five preset queries (evidence path, phase comparison, untested hypotheses,
confounders, full-text habit search). The static export already gives judges
the "see it without installing" path; the WASM query page is the deeper version.

## 5.6 Graph-native additions that earn the Relate points

These are cheap to add, genuinely useful, and hard to express in a relational
schema. They strengthen the 30-point category more than another screen does.

-   **Explicit temporal edges.** `(:Day)-[:NEXT_DAY]->(:Day)` and `observedAt`
    timestamps make "caffeine today → sleep tonight → energy tomorrow" a real
    path rather than a same-day join.
-   **Adherence as its own node.** `(:CheckIn)-[:FOR_DAY]->(:Day)` and
    `(:CheckIn)-[:FOR_EXPERIMENT]->(:Experiment)`, with states such as `done`,
    `skipped` and `unknown`. Adherence is not the same as the outcome.
-   **Confounders as nodes.** `(:Confounder {name})-[:OCCURS_ON]->(:Day)` and
    `(:Confounder)-[:AFFECTS]->(:ExperimentPhase)`, so the evaluator can flag a
    window instead of silently averaging over travel or illness.
-   **Evidence lineage.** `(:ExperimentResult)-[:DERIVED_FROM]->(:EvidenceWindow)-[:CONTAINS]->(:Day)` and `(:Insight)-[:SUPPORTED_BY]->(:EvidenceWindow)`. Every number is traceable.
-   **Hypothesis backlog.** `(:Insight)-[:GENERATED_FROM]->(:Hypothesis)` and
    `(:Experiment)-[:TESTS]->(:Hypothesis)`. "What should I test next?" is a
    traversal over untested hypotheses.
-   **Data gaps as first-class nodes.** `(:CoverageWindow {state})` on a metric
    and date, with states `missing`, `not_logged`, `permission_denied` and
    `not_applicable`. Missing data is represented, never treated as a zero.
-   **Result versioning.** `(:ExperimentResult)-[:SUPERSEDES]->(:ExperimentResult)` when a late sync or correction changes the conclusion.
-   **Matched baseline days (stretch).** `(:Day)-[:MATCHES]->(:Day)` by weekday
    and activity band, enabling a matched comparison instead of a raw mean.

## 5.7 Additional features, ranked for the hackathon

**Do tonight (visible in the demo):**

-   **Experiment replay:** step day by day through the intervention, showing
    adherence, outcome and any confounder. One timeline, no new model.
-   **"What changed" diff:** compare baseline and intervention as two
    windows; show the outcome, adherence and missingness side by side.
-   **Confidence and refusal states:** a visible "not enough data" card when
    the windows are incomplete or adherence is low.
-   **Data-quality panel:** complete days, missing days, late entries and
    permission states, per metric.
-   **Adherence heatmap:** a compact calendar of done/skipped/missing across
    the experiment.
-   **Pre-registration lock:** freeze the hypothesis and analysis plan before
    the intervention starts; show the timestamp in the demo.
-   **Experiment card export:** write the experiment and its evidence path to
    a small Markdown or JSON artifact a judge can read.

**Stretch (strong differentiator):**

-   **Experiment templates as graph data:** `(:ExperimentTemplate)` linked to
    outcomes, behaviours and confounders; the studio assembles a design by
    traversal.
-   **Hypothesis backlog UI:** rank untested hypotheses by relevance,
    feasibility and whether the user already tried them.
-   **Full-text habit search:** `SEARCH` over habit labels and notes so a user
    can find "late coffee" without exact tags.
-   **Import provenance:** `(:ImportRun)` with counts, source and time, so the
    graph shows where every batch came from.

**Later (post-hackathon):**

-   Weekly review narrative generated from the graph, not from a generic
    template.
-   Goal alignment (`(:Goal)-[:ADVANCED_BY]->(:Experiment)`).
-   Notes/journal entries, only if they serve a question.
-   CSV import, wearable adapters, a multi-experiment timeline and local model
    support.

Do not add a feature that does not make the loop clearer or the evidence
easier to inspect.

------------------------------------------------------------------------

# 6. Architecture

## 6.1 High-level architecture

The hackathon architecture is deliberately small. One process owns the
store, one web client talks to it, and the assistant reads the same graph
through MCP.

-   **Web UI:** a single-page app (plain HTML/JS or React + Vite) with
    Today, Evidence and Experiment views.
-   **Python + FastAPI:** the only process that opens the `.rl` store.
-   **Neo4j Relate** (`relate-db`): the persistent connected graph.
-   **Python analytics:** deterministic associations, phase comparisons and
    small-sample guardrails.
-   **MCP:** `relate serve --mcp --read-only` plus a few WellLoop domain
    tools for explanation and approved experiment creation.
-   **Graph visualisation:** a calm dashboard (Today, Evidence, Experiments,
    Relate) plus a dedicated full-screen 3D graph page, with a 2D evidence
    timeline fallback and a read-only Cypher console.
-   **Post-hackathon:** React Native + HealthKit/Health Connect adapters,
    local pairing and an encrypted vault.

``` text
                 ┌──────────────────────────┐
                 │        Web UI            │
                 │  Today | Evidence | Lab  │
                 └────────────┬─────────────┘
                              │ HTTP
                 ┌────────────▼─────────────┐
                 │   FastAPI (single owner) │
                 │  validation + workflows  │
                 └───────┬──────────┬───────┘
                         │          │
              ┌──────────▼───┐  ┌───▼──────────────┐
              │ Python       │  │ MCP tools        │
              │ analytics    │  │ (read-only +     │
              │ + guardrails │  │  approved writes)│
              └──────┬───────┘  └───┬──────────────┘
                     │              │
                     └──────┬───────┘
                            │
                  ┌─────────▼──────────┐
                  │   Neo4j Relate     │
                  │  examples/demo.rl  │
                  │ connected graph    │
                  └────────────────────┘

  scripts/seed.py ──► demo.rl        relate serve --mcp --read-only
```

The key rule: **FastAPI owns the store.** Clients and the MCP server do not
open the `.rl` file concurrently. This respects Relate's single-process
model and removes a class of write conflicts.

## 6.2 Relate implementation facts and the hackathon deployment

The Relate documentation answers the questions the earlier draft left open.
The details below were checked against the project documentation on
11 December 2026; confirm the current version before submission.

-   **Language:** Cypher 25. There is no separate "Relate query language".
-   **Python:** `pip install relate-db`, then `import relate` and
    `relate.connect(":memory:")` or `relate.connect("./wellloop.rl")`. Queries
    run in-process through a native extension; there is no server.
-   **Storage modes:** in-memory, a directory (WAL plus Parquet shards or a
    readable `graph.json`), or a single-file `.rl` store.
-   **Surfaces:** CLI, Python, Node.js, Rust, Swift/Kotlin/C#/Java/Go through
    the C ABI, Bolt/HTTP/MCP through `relate serve`, and WebAssembly in the
    browser.
-   **Capabilities used by WellLoop:** transactions, uniqueness constraints,
    indexes, full-text `SEARCH`, vector indexes, `LOAD CSV`, `MERGE`,
    `UNWIND`, `CALL { ... }` subqueries, read-only opens and
    `relate serve --mcp --read-only`.
-   **Limits that shape the design:** the live graph is held in memory; one
    store is used from one process; one graph per store; no built-in
    authentication, RBAC or multi-tenancy. These are fine for a single
    person's daily aggregates and fatal for a multi-user hosted service. Keep
    the hackathon demo single-user.

### Recommended hackathon deployment

1.  One local Python process owns the store and serves the web UI/API.
2.  The graph lives in `examples/demo.rl`, committed to the repository.
3.  The UI is a single-page web app; there is no mobile client in the
    hackathon cut.
4.  `relate serve --mcp --read-only` exposes the graph to an assistant;
    WellLoop's own MCP tools sit beside it.
5.  Personal data stays local. The public demo uses synthetic data only.

This is simpler than the local-first gateway below, and it is what a judge
can actually clone and run in minutes.

### Local-first gateway (later, not hackathon)

The original idea -- Relate embedded in a service on the user's computer, a
mobile app pairing over the local network, and an encrypted vault at the
application layer -- is a reasonable product direction, but it is not a
hackathon deliverable. Relate does not provide application-level encryption,
identity or key management; those would have to be built. It is also the
deployment story of an existing competitor. Revisit it after the experiment
loop is proven.

## 6.3 Responsibilities by layer

  -----------------------------------------------------------------------
  Layer                               Responsibility
  ----------------------------------- -----------------------------------
  Mobile app                          Daily check-ins, permissions, data
                                      collection, experiment adherence

  Native data adapters                Read authorised HealthKit or Health
                                      Connect records

  Web app                             Dashboard, graph explorer, insights
                                      and experiment management

  FastAPI                             Authentication/session handling,
                                      validation, application workflows
                                      and API

  Ingestion                           Normalise imported and wearable
                                      data

  Relate                              Persist connected entities and
                                      relationships

  Python analytics                    Calculate patterns, comparisons and
                                      experiment outcomes

  AI/MCP                              Interpret user questions, call
                                      approved tools and explain grounded
                                      results

  Privacy/security                    Consent, local data controls,
                                      encryption, access control and
                                      deletion
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# 7. Graph Data Model

## 7.1 Core node types

The initial graph should include the following node labels.

  -----------------------------------------------------------------------
  Node                    Purpose                 Example properties
  ----------------------- ----------------------- -----------------------
  `Person`                User identity within    `id`, `displayName`,
                          the personal graph      `timezone`, `createdAt`

  `DailyLog`              Daily context container `id`, `date`,
                                                  `timezone`

  `MetricObservation`     A measured or           `id`, `type`, `value`,
                          self-reported metric    `unit`, `observedAt`,
                                                  `source`

  `SleepSession`          Sleep episode or        `id`, `startAt`,
                          summary                 `endAt`, `duration`,
                                                  `quality`

  `ActivitySession`       Exercise or activity    `id`, `type`,
                          episode                 `startAt`, `duration`,
                                                  `intensity`

  `HabitEvent`            Behaviour or routine    `id`, `type`, `time`,
                          event                   `value`

  `MealLog`               Meal or nutrition event `id`, `time`,
                          (later phase)           `mealType`, `notes`

  `MoodEntry`             Mood/stress/energy      `id`, `mood`, `stress`,
                          check-in                `energy`, `recordedAt`

  `WellnessGoal`          User-defined objective  `id`, `name`, `target`,
                                                  `status`

  `Hypothesis`            A proposed relationship `id`, `statement`,
                          to investigate          `createdAt`, `status`

  `Experiment`            Structured behaviour    `id`, `name`, `status`,
                          experiment              `startDate`, `endDate`

  `ExperimentPhase`       Baseline or             `id`, `type`,
                          intervention period     `startDate`, `endDate`

  `ExperimentResult`      Evaluation output       `id`, `status`,
                                                  `summary`,
                                                  `evaluatedAt`

  `Insight`               A generated             `id`, `type`,
                          evidence-backed         `summary`, `createdAt`
                          observation             

  `DataSource`            Origin of a record      `id`, `type`, `name`,
                                                  `version`

  `EvidenceWindow`        Period used for an      `id`, `startDate`,
                          analysis                `endDate`, `sampleSize`
  -----------------------------------------------------------------------

Some nodes can be deferred if they do not support the MVP. The initial
graph should stay small enough to implement and explain clearly.

## 7.2 Core relationships

Suggested relationship types:

  ------------------------------------------------------------------------------
  Relationship            From → To                      Meaning
  ----------------------- ------------------------------ -----------------------
  `HAS_DAILY_LOG`         Person → DailyLog              Person's daily record

  `HAS_SLEEP`             DailyLog → SleepSession        Sleep for that day

  `HAS_ACTIVITY`          DailyLog → ActivitySession     Activity for that day

  `HAS_HABIT`             DailyLog → HabitEvent          Habit event for that
                                                         day

  `HAS_MOOD`              DailyLog → MoodEntry           Mood/energy check-in

  `HAS_OBSERVATION`       DailyLog → MetricObservation   Metric recorded for the
                                                         day

  `FROM_SOURCE`           Observation/session/event →    Provenance
                          DataSource                     

  `HAS_GOAL`              Person → WellnessGoal          User's goal

  `HAS_HYPOTHESIS`        Person → Hypothesis            User-created hypothesis

  `TESTS`                 Experiment → Hypothesis        Hypothesis being tested

  `HAS_PHASE`             Experiment → ExperimentPhase   Baseline/intervention
                                                         phase

  `INCLUDES_DAY`          ExperimentPhase → DailyLog     Daily record within a
                                                         phase

  `MEASURES`              Experiment →                   Outcome being measured
                          MetricObservation/metric type  

  `HAS_RESULT`            Experiment → ExperimentResult  Evaluation result

  `SUPPORTED_BY`          Insight →                      Evidence supporting
                          Observation/EvidenceWindow     insight

  `RELATES_TO`            Insight →                      Context referenced by
                          HabitEvent/MetricObservation   insight

  `HAS_INSIGHT`           Person → Insight               Insight associated with
                                                         user
  ------------------------------------------------------------------------------

Relationship names and direction should be finalised in the graph schema
and used consistently in ingestion, queries and UI.

## 7.3 Properties and temporal semantics

Where appropriate, store:

-   `observedAt`: when the event or metric occurred.
-   `recordedAt`: when it was entered or ingested.
-   `source`: origin of the data.
-   `confidence`: confidence/quality metadata where meaningful.
-   `unit`: unit for numeric measurements.
-   `timezone`: timezone used to interpret local dates and times.
-   `evidenceType`: observed, self-reported, derived, inferred or
    hypothesis.
-   `externalId`: source-system identifier when needed.
-   `createdAt` and `updatedAt`: lifecycle timestamps.

Do not collapse `observedAt` and `recordedAt`. A user may enter
yesterday's sleep or a wearable may sync late. Both timestamps can
matter.

## 7.4 Data volume strategy

Do not put every second of raw sensor data into the graph for the MVP.

Prefer:

-   Daily aggregates for steps, activity and selected biometric metrics.
-   Sleep-session summaries.
-   Activity-session summaries.
-   Meaningful habit events.
-   Daily mood, stress and energy check-ins.
-   Source and provenance references.

High-frequency raw samples can remain in a source store or be aggregated
before graph ingestion. The graph should preserve the context and
relationships needed for useful queries.

## 7.5 Additions for the hackathon cut

Keep the core labels small, then add only the labels that make the graph do
work the judges can see.

Terminology: the tables in 7.1--7.2 use `DailyLog`; the hackathon cut uses
`Day` for the same calendar-day unit. Pick one label and use it consistently.
The examples below use `Day`, with `HAS_DAY` instead of `HAS_DAILY_LOG`; if you
keep `DailyLog`, substitute it everywhere.

**Add:**

-   `Day` -- a calendar day the person actually lived; the unit that
    experiments and evidence windows reference. Link days with `NEXT_DAY`.
-   `CheckIn` -- one adherence or context entry; links to `Day` and
    `Experiment`. Properties: `status` (`done`, `skipped`, `unknown`),
    `adherence`, `notes`, `recordedAt`.
-   `Confounder` -- travel, illness, late exercise, unusual stress; linked to
    the days and phases it affects.
-   `CoverageWindow` -- a period with a known data state (`missing`,
    `not_logged`, `permission_denied`, `not_applicable`).
-   `ExperimentTemplate` (stretch) -- a reusable, graph-stored design:
    hypothesis pattern, target behaviour, primary and secondary outcomes,
    suggested confounders.
-   `AnalysisPlan` -- the frozen design: target behaviour, outcome, window,
    minimum `n`, `lockedAt`. Freezing it before the intervention prevents
    moving the goalposts after seeing the data.

**Add relationships:**

-   `(:Person)-[:HAS_DAY]->(:Day)`
-   `(:Day)-[:NEXT_DAY]->(:Day)`
-   `(:CheckIn)-[:FOR_DAY]->(:Day)`
-   `(:CheckIn)-[:FOR_EXPERIMENT]->(:Experiment)`
-   `(:Confounder)-[:OCCURS_ON]->(:Day)`
-   `(:Confounder)-[:AFFECTS]->(:ExperimentPhase)`
-   `(:CoverageWindow)-[:COVERS]->(:Day)`
-   `(:ExperimentResult)-[:DERIVED_FROM]->(:EvidenceWindow)`
-   `(:EvidenceWindow)-[:CONTAINS]->(:Day)`
-   `(:Insight)-[:GENERATED_FROM]->(:Hypothesis)`
-   `(:ExperimentResult)-[:SUPERSEDES]->(:ExperimentResult)`
-   `(:Experiment)-[:HAS_ANALYSIS_PLAN]->(:AnalysisPlan)`
-   `(:ExperimentResult)-[:EVALUATES]->(:AnalysisPlan)`
-   `(:Day)-[:MATCHES]->(:Day)` (stretch)

### Temporal alignment rule

Do not attach a night's sleep and the next morning's energy to the same
`DailyLog` without an explicit rule. Choose one and document it:

-   sleep belongs to the night that starts on day `D` and ends on `D+1`; or
-   sleep belongs to the wake-up day `D+1`, and the habit that preceded it is
    linked through `(:Day)-[:NEXT_DAY]->(:Day)`.

Whichever rule is chosen, the queries and the evaluator must use it
consistently, and the UI should show the date a value is attributed to.

------------------------------------------------------------------------

# 8. Example Graph Queries

These are real Cypher 25 and are written to survive the temporal-alignment
rule in 7.5. Adapt the names to the implemented schema.

**Daily context with explicit day-to-day linking**

``` cypher
MATCH (p:Person {id: $person_id})-[:HAS_DAY]->(d:Day)
      -[:HAS_HABIT]->(h:HabitEvent)
MATCH (d)-[:HAS_SLEEP]->(s:SleepSession)
MATCH (d)-[:NEXT_DAY]->(next:Day)-[:HAS_MOOD]->(m:MoodEntry)
WHERE h.type = 'afternoon_caffeine'
RETURN d.date AS caffeineDay,
       h.time AS caffeineTime,
       s.duration AS sleepDuration,
       next.date AS energyDay,
       m.energy AS energy
ORDER BY caffeineDay
```

**Phase comparison in one traversal**

``` cypher
MATCH (e:Experiment {id: $experiment_id})-[:HAS_PHASE]->(p:ExperimentPhase)
      -[:INCLUDES_DAY]->(d:Day)-[:HAS_MOOD]->(m:MoodEntry)
RETURN p.type AS phase,
       count(d) AS days,
       avg(m.energy) AS avgEnergy,
       collect(d.date) AS dates
ORDER BY phase
```

**Evidence lineage for a result**

``` cypher
MATCH (r:ExperimentResult {id: $result_id})
      -[:DERIVED_FROM]->(w:EvidenceWindow)-[:CONTAINS]->(d:Day)
OPTIONAL MATCH (d)-[:HAS_MOOD|HAS_HABIT|HAS_SLEEP]->(o)
RETURN r.summary AS result,
       w.sampleSize AS n,
       collect(DISTINCT d.date) AS days,
       collect(DISTINCT o) AS observations
```

**What should I test next?**

``` cypher
MATCH (h:Hypothesis)
WHERE NOT EXISTS { MATCH (:Experiment)-[:TESTS]->(h) }
OPTIONAL MATCH (h)<-[:GENERATED_FROM]-(i:Insight)
RETURN h.statement AS hypothesis,
       i.summary AS originatingInsight
ORDER BY hypothesis
```

**Confounders touching an intervention window**

``` cypher
MATCH (e:Experiment {id: $experiment_id})-[:HAS_PHASE]->
      (p:ExperimentPhase {type: 'intervention'})<-[:AFFECTS]-(c:Confounder)
RETURN c.name AS confounder, p.type AS phase
```

The production queries must match the implemented schema. The point is that
each one is a traversal a relational schema would find awkward, and each one
answers a question a judge can understand.

------------------------------------------------------------------------

# 9. Intelligence Engines

WellLoop should be organised around four intelligence capabilities.

## 9.1 Personal Pattern Discovery Engine

Purpose: Find repeatable patterns in a user's own historical data.

Examples:

-   Caffeine timing and bedtime.
-   Sleep duration and next-day energy.
-   Activity timing and sleep timing.
-   Stress check-ins and sleep quality.
-   Consistency of bedtime and energy ratings.

Output should include:

-   Pattern description.
-   Observation window.
-   Number of observations.
-   Comparison method.
-   Effect size or difference where appropriate.
-   Missing-data information.
-   Confidence/uncertainty indicators.
-   Supporting graph records.

The engine should avoid presenting a weak or underpowered pattern as a
strong insight.

## 9.2 Temporal Context Engine

Purpose: Align events and outcomes over time.

Examples:

-   A habit event occurs in the afternoon.
-   Sleep occurs later that night.
-   Energy is recorded the next morning.
-   An experiment intervention spans a defined set of dates.

This engine must handle:

-   Time zones.
-   Day-boundary differences.
-   Late data entry.
-   Missing days.
-   Sleep sessions that cross midnight.
-   Outcome windows that occur after the behaviour being studied.

Temporal alignment is essential. A naïve same-day join can produce
misleading results.

## 9.3 Personal Experiment Engine --- Signature Feature

Purpose: Turn an observation into a structured, measurable personal
experiment.

Lifecycle:

1.  User selects a pattern or creates a hypothesis.
2.  System proposes a measurable experiment design.
3.  User approves or edits the design.
4.  System records the baseline period.
5.  System records the intervention period.
6.  Daily adherence and context are collected.
7.  The analytics service evaluates the result.
8.  The result and supporting evidence are stored in Relate.
9.  The user decides whether to continue, revise or stop.

The experiment engine is the main differentiator and should receive more
product and engineering attention than a generic chatbot.

## 9.4 Wellness Intervention Planner

Purpose: Rank possible next experiments or behaviour changes.

Candidate ranking can consider:

-   Relevance to the user's stated goal.
-   Strength and consistency of available personal evidence.
-   Number of observations.
-   Feasibility for the user.
-   Ease of measuring the outcome.
-   Expected adherence.
-   Whether the user has already tested the idea.
-   Whether the proposed change is low-risk and within the product's
    wellness scope.

The planner should not make clinical treatment recommendations. It
should propose ordinary, user-controlled wellness experiments and
clearly identify when professional medical advice is outside the
application's scope.

## 9.5 Evidence-path explainability

Every insight, comparison and experiment result should return the graph path
that produced it: the evidence window, the days, the observations and the
confounders. The UI highlights that path in the graph and the inspector; the assistant
quotes it. This is the strongest answer to "why should I trust this?", and it
is only natural in a graph.

Contract for an insight response:

-   `summary` (plain language)
-   `claimType` (`observed`, `association`, `hypothesis`, `experiment_result`)
-   `evidenceWindow` (start, end, sample size)
-   `days` (the dates used)
-   `observations` (the exact nodes)
-   `confounders`
-   `missingness`
-   `limitations`
-   `path` (for the UI)

## 9.6 Small-sample guardrails

The evaluator must be allowed to say **"not enough data"**. Minimum rules for
the MVP:

-   A baseline and an intervention window each with at least a stated number
    of complete days (for example 5; more is better).
-   Report `n`, missing days and adherence before any comparison.
-   Prefer a difference in the stated unit plus a simple uncertainty
    statement over a p-value the design cannot support.
-   Refuse causal language for observational patterns.
-   Mark a result `inconclusive` when the windows overlap, adherence is low or
    missingness is high.
-   Never score missing days as zero or as a negative outcome.
-   Freeze the analysis plan before the intervention (target behaviour,
    outcome, window and minimum `n`); store it as an `AnalysisPlan` node and
    link the result to it. This prevents moving the goalposts.
-   Report a simple sensitivity statement: how large the difference would need
    to be to change the conclusion, or that the data cannot distinguish the
    result from noise.
-   Before the experiment, show the minimum detectable difference for the
    planned number of days, or say the plan cannot detect a meaningful change.

These rules are product features, not footnotes. They are what separates
WellLoop from a dashboard that overclaims.

## 9.7 Experiment history as agent memory

Relate is positioned as an embedded, agent-native graph. WellLoop can lean
into that without adding a second product: the experiment history *is* the
user's procedural memory.

-   `(:Hypothesis)` records what the user believed.
-   `(:Experiment)` records what they tried.
-   `(:ExperimentResult)` records what happened and why.
-   `(:Insight)` records what the system noticed.

An assistant can then answer "have I tried this before?", "what was
different last time?" and "what should I test next?" by walking the same
graph, not by re-reading a chat log. That is a stronger use of Relate than a
generic RAG memory, and it is directly relevant to the hackathon theme.

------------------------------------------------------------------------

# 10. Experiment Evaluation Design

## 10.1 Experiment structure

Each experiment should have:

-   A hypothesis.
-   A target behaviour.
-   A baseline phase.
-   An intervention phase.
-   A primary outcome.
-   Optional secondary outcomes.
-   A daily adherence record.
-   A context/confounder record.
-   A completion/evaluation status.

## 10.2 Example experiment

**Name:** Avoid caffeine after 2 PM

**Hypothesis:** Avoiding caffeine after 2 PM may be associated with
earlier sleep onset and improved next-day energy.

**Baseline:** 7 days.

**Intervention:** 14 days.

**Primary outcome:** Sleep onset time.

**Secondary outcome:** Next-day energy rating.

**Adherence measure:** Whether caffeine was avoided after 2 PM on each
intervention day.

**Potential confounders:**

-   Travel.
-   Illness.
-   Unusually high stress.
-   Late exercise.
-   Major schedule changes.
-   Other changes to caffeine quantity or bedtime routine.

The experiment should not be represented as a clinical intervention or
as proof of causation.

## 10.3 Evaluation principles

The evaluator should:

1.  Confirm that enough baseline and intervention data exists.
2.  Calculate adherence.
3.  Identify missing observations.
4.  Compare the chosen outcome across phases.
5.  Use the correct temporal alignment.
6.  Report the sample size in each phase.
7.  Show the observed difference and its units.
8.  Describe uncertainty and limitations.
9.  Flag confounders that may affect interpretation.
10. Avoid causal language unless the study design genuinely supports it.

For a simple MVP, descriptive comparisons may be sufficient. More
sophisticated statistical methods can be added after the data model and
workflow are reliable.

A result should be allowed to be **inconclusive**. The application
should not force every experiment into success/failure categories.

## 10.4 Result states

Suggested result states:

-   `not_started`
-   `baseline_in_progress`
-   `intervention_in_progress`
-   `ready_for_evaluation`
-   `evaluated`
-   `inconclusive`
-   `stopped`
-   `archived`

------------------------------------------------------------------------

# 11. AI Assistant and MCP Design

## 11.1 Agent architecture

Use one WellLoop Assistant as the user-facing orchestrator, with
specialised capabilities behind it:

1.  **Pattern Agent** --- retrieves and explains personal patterns.
2.  **Experiment Agent** --- drafts and manages experiment plans.
3.  **Wellness Agent** --- helps interpret goals and suggest in-scope
    behaviour experiments.
4.  **Progress Agent** --- summarises adherence, progress and completed
    experiments.

These can initially be implemented as tools/services behind one
assistant rather than as four autonomous agents. Avoid adding agent
complexity before the underlying workflows are stable.

## 11.2 Proposed MCP tools

Start from Relate's built-in read-only MCP surface
(`relate serve --mcp --read-only`), then add a small number of domain tools.
Do not reimplement `read_cypher`.

Suggested domain tools:

-   `get_daily_context(date)` -- the day, its sleep, habits, mood, check-ins
    and data gaps.
-   `find_patterns(metric, window)` -- deterministic association results with
    evidence windows and sample sizes.
-   `explain_insight(insight_id)` -- the supporting path, the observations and
    the limitations.
-   `propose_experiment(pattern_id)` -- a draft design; never creates it
    without approval.
-   `create_experiment(design)` -- only after explicit user confirmation.
-   `evaluate_experiment(experiment_id)` -- deterministic comparison with
    `n`, adherence, missingness and confounders.
-   `what_to_test_next()` -- untested hypotheses ranked by relevance and
    feasibility.

For the hackathon, implement only `get_daily_context`, `explain_insight` and
`what_to_test_next`; the rest are post-hackathon.

If raw Cypher must be exposed for exploration, run the server read-only, use
Relate's safe mode and a row cap, and say so in the README.

## 11.3 AI safety and data integrity

The AI assistant should:

-   Not execute arbitrary Cypher.
-   Not directly modify observation records.
-   Not invent missing data.
-   Not silently create experiments.
-   Require user approval before creating or changing an experiment.
-   Call validated application services.
-   Use deterministic analytics outputs for numerical claims.
-   Cite or link to the graph evidence behind an explanation.
-   Clearly label facts, associations, hypotheses and experiment
    results.

The assistant is a natural-language interface and explanation layer, not
the source of truth.

------------------------------------------------------------------------

# 12. Data Acquisition and Integrations

The hackathon cut needs only a synthetic seed plus manual check-ins. CSV
import is the first post-hackathon addition; HealthKit and Health Connect are
later still.

## 12.1 MVP ingestion paths

The product must work without wearable integrations.

Implement these paths in this order:

1.  Synthetic demo data for hackathon judging (required).
2.  Manual daily check-in and habit logging (should-have).
3.  CSV import for selected metrics (later).
4.  Wearable/platform adapters (post-hackathon).

## 12.2 Apple HealthKit

A native iOS adapter can request only the relevant HealthKit categories
and types, subject to user authorisation.

Potential MVP data:

-   Sleep analysis.
-   Steps.
-   Workouts/activity.
-   Selected heart-rate metrics, if required and permitted.

HealthKit access is permission-based and users control what they share.
The app must handle partial permissions and missing data correctly. A
denied permission should not be interpreted as proof that no health data
exists.

Official documentation:

-   https://developer.apple.com/documentation/healthkit
-   https://developer.apple.com/documentation/healthkit/authorizing_access_to_health_data

## 12.3 Android Health Connect

A native Android adapter can request relevant Health Connect data types.

Potential data:

-   Sleep.
-   Steps and activity.
-   Exercise sessions.
-   Selected body measurements or vitals if justified by the product.

Request minimum necessary permissions and explain why each category is
needed.

Official documentation:

-   https://developer.android.com/health-and-fitness/guides/health-connect
-   https://developer.android.com/health-and-fitness/guides/health-connect/data-types

## 12.4 Web limitations

The web application should not attempt to access HealthKit or Health
Connect directly as if it were a native mobile app.

The intended flow is:

-   Native mobile app reads authorised platform data.
-   Mobile app normalises and sends selected records to the WellLoop
    service.
-   Web app views and manages the resulting graph-backed context.

## 12.5 Privacy principles

-   Ask for consent before importing data.
-   Request only data needed for active features.
-   Explain data use in plain language.
-   Provide a way to disconnect data sources.
-   Provide a way to delete user data.
-   Keep personal data local by default where feasible.
-   Use synthetic data in public demos.
-   Do not send personal health data to a cloud LLM without clear user
    consent and an appropriate privacy design.
-   If a cloud LLM is used, explain what information is transmitted.
-   Consider a local model option for privacy-sensitive deployments.

Apple's privacy documentation describes data protections and user
controls for HealthKit. Health Connect also emphasises permission-based
access and user control. These platform protections do not replace
WellLoop's own privacy, security and compliance responsibilities.

------------------------------------------------------------------------

# 13. MVP Scope

## 13.1 Hackathon objective

Demonstrate one complete loop, end to end, on a seeded synthetic graph:

> Ask why energy is low → see the evidence path → define an experiment →
> run baseline and intervention → evaluate with `n`, adherence, missingness
> and confounders → persist the result and the path in Relate.

## 13.2 Hackathon must-have

-   Person, timezone and a seeded synthetic history (60--90 days).
-   Daily check-in: sleep, energy and one or two habits.
-   Graph-backed storage in a committed `.rl` file.
-   Explicit temporal links (`NEXT_DAY`) and correct date attribution.
-   Pattern discovery for sleep and energy with an evidence window and `n`.
-   Experiment creation with baseline and intervention phases.
-   A pre-registration lock on the hypothesis and analysis plan.
-   Adherence check-ins and confounder flags.
-   Deterministic evaluation with an `inconclusive` state.
-   Evidence-path explainability in the UI.
-   Calm dashboard (Today, Evidence, Experiments, Relate) with a dedicated
    full-screen 3D graph page; 2D evidence timeline fallback.
-   `START_HERE.md`, README, sample store, one-command demo, 90-second video.
-   GitHub topics `relate` and `relate-neo4j-hackathon`.

## 13.3 Hackathon should-have

-   Read-only MCP server plus two or three domain tools.
-   Full-text search over habit labels and notes.
-   Browser/WASM "try it" page with preset queries.
-   `what_to_test_next` and a hypothesis backlog.
-   Data-gap and permission-state display.
-   A generated graph report with counts and sample paths.

## 13.4 Explicitly out of the hackathon cut

-   Mobile apps, HealthKit, Health Connect and QR pairing.
-   Multi-user hosting, authentication, RBAC and encryption claims.
-   A catalogue of generic wellness advice.
-   Advanced statistics the data cannot support.
-   Four autonomous agents or a large MCP surface.
-   Real personal data in the repository.

## 13.5 Product roadmap after the hackathon

-   Native data adapters and a mobile client.
-   Encrypted local vault and cross-device sync, implemented at the
    application layer.
-   Nutrition, hydration, stress and recovery.
-   Matched comparisons and more rigorous N-of-1 statistics.
-   A local model option for privacy-sensitive users.

------------------------------------------------------------------------

# 14. Suggested Repository Structure

``` text
wellloop/
├── START_HERE.md              # 1/5/15-minute paths for judges
├── README.md                  # use case, what connects to what, how Relate is used
├── pyproject.toml
├── Makefile
├── .github/workflows/tests.yml # tests + committed-store rebuild on every push
├── examples/
│   └── demo.rl                # committed single-file store
├── fixtures/
│   └── synthetic/             # generated daily records
├── scripts/
│   ├── build_sample.py        # rebuilds examples/demo.rl
│   ├── export_3d.py           # writes the self-contained 3D page
│   ├── verify_sample.py       # canonical hash: committed store vs fresh build
│   ├── record_demo.py         # captioned demo video (Playwright + ffmpeg)
│   └── graph_report.py        # counts and sample paths -> docs/GRAPH_REPORT.md
├── wellloop/
│   ├── schema.cypher          # constraints, indexes, full-text index
│   ├── store.py               # connect, constraints, idempotent import
│   ├── seed.py                # synthetic data and the committed store
│   ├── canonical.py           # content fingerprint (file bytes are not stable)
│   ├── analytics.py           # associations, phase comparison, guardrails
│   ├── experiments.py         # lifecycle and evaluation
│   ├── api.py                 # FastAPI, one process owns the store
│   ├── cli.py                 # seed / demo / serve
│   └── mcp/
│       └── server.py          # domain tools on top of read-only Relate MCP
├── web/
│   ├── index.html
│   ├── app.js                 # Today, Evidence, Experiment tabs
│   ├── graph.js               # 2D evidence timeline
│   ├── graph3d.js             # full-screen time-axis graph
│   └── vendor/3d-force-graph.min.js
├── docs/
│   ├── ARCHITECTURE.md
│   ├── GRAPH_SCHEMA.md
│   ├── EXPERIMENTS.md
│   ├── PRIVACY.md
│   ├── DEMO_SCRIPT.md
│   ├── DEVPOST.md             # paste-ready submission text
│   ├── GRAPH_REPORT.md
│   ├── index.html             # GitHub Pages redirect to the 3D export
│   ├── demo/wellloop-3d.html  # generated, self-contained, no server
│   └── images/                # README screenshots
└── tests/
```

This is a proposed starting structure. Adapt it to the actual Relate package
layout and the chosen UI framework. Keep the mobile app out of the hackathon
branch; add it under `apps/` only when the experiment loop is stable.

------------------------------------------------------------------------

# 15. Demo Story for Judges

The demo should show one complete loop, not a tour of screens.

## 15.1 The 90-second video

The implemented shot list lives in `docs/DEMO_SCRIPT.md` and is reproduced by
`scripts/record_demo.py` (Playwright + ffmpeg, captions burned in, throwaway
server on a temporary copy of the store):

-   **0--6s:** "90 days of sleep, habits and energy — one local Relate graph."
    Show the Today panel over the full-screen timeline.
-   **6--20s:** The association: afternoon caffeine → 45 minutes later sleep
    onset → lower next-day energy. Show the window, `n=31 vs 55`, and the 10
    incomplete days. Say clearly: "association, not proof."
-   **20--34s:** Experiments: a 14-day baseline and a 20-day intervention, a
    plan locked before the data, adherence and confounders. Show the stored
    result: 41 minutes earlier, 95% CI −67 to −15, 88% adherence.
-   **34--48s:** Hide the panel. Orbit and zoom the timeline; show date ×
    outcome × phase and the experiment/evidence cluster above it.
-   **48--58s:** Search a habit, click the node, open the inspector with its
    properties and relationships.
-   **58--70s:** Open the Relate console and run `Caffeine → next-day sleep`:
    the exact Cypher, the rows and the query time.
-   **70--80s:** Schema and header: "449 nodes · 1,063 relationships · Relate
    1.6.0", one file, no server.

The recording is optional. Regenerate the captioned draft with `make video`
when a fresh take is wanted; the paste-ready Devpost text is in
`docs/DEVPOST.md`.

## 15.2 What judges should see

-   A working application, not a graph screenshot.
-   Relate as the persistent connected context.
-   Traversals that answer the question, not a chat answer floating above
    the data.
-   An experiment created through an explicit workflow.
-   A result linked to the observations and the window it used.
-   A committed `.rl` store they can inspect.
-   A clear explanation of why a graph is the right model here.

## 15.3 Demo data

Use a synthetic person with 90 days of:

-   sleep duration and onset variation,
-   daily energy check-ins,
-   afternoon caffeine events,
-   activity sessions,
-   a few stress/routine context entries,
-   a baseline and intervention experiment with a known planted effect.

Make the data internally consistent and label it as synthetic. Keep the
generator in the repository so judges can rebuild it.

------------------------------------------------------------------------

# 16. Development Roadmap

## 16.1 The ~10-hour hackathon plan

| Time | Work | Exit criterion |
|---|---|---|
| 0--1h | Install `relate`, create the repo, write `schema.cypher`, seed script, build `examples/demo.rl` | `relate query --read-only` returns daily context |
| 1--3h | `analytics.py`: association, phase comparison, `n`, missingness, guardrails | One command prints a grounded insight |
| 2--4h | FastAPI + single-page UI: Today, Evidence, Experiment | All three tabs load from the store |
| 4--6h | Experiment lifecycle and evaluation persisted in the graph | Create → check in → evaluate works |
| 6--7h | `relate serve --mcp --read-only` + 2--3 domain tools | Assistant answers one grounded question |
| 7--8h | `START_HERE.md`, README, sample store, clean-clone test | A fresh clone runs in under five minutes |
| 8--9h | Full-screen graph, inspector, filters and Relate console; record the demo video | Visual + video done |
| 9--10h | Buffer, topic tags, submit | Submission checklist complete |

Drop anything that does not fit. The loop is the product.

## 16.2 Post-hackathon roadmap

### Phase 1 --- Harden the loop

-   More complete schema, tests, evaluation guardrails and a graph report.
-   Browser/WASM demo and full-text search.

### Phase 2 --- More inputs

-   CSV import, manual habit logging, richer activity and stress context.

### Phase 3 --- Assistant and MCP

-   A small, validated tool surface; explicit approval before any write.

### Phase 4 --- Mobile and integrations

-   Native HealthKit and Health Connect adapters.
-   Local pairing and an encrypted vault at the application layer.
-   Cross-device sync.

### Phase 5 --- Product polish

-   Onboarding, privacy explanations, accessibility and performance.

------------------------------------------------------------------------

# 17. Technical and Product Risks

| Risk | Why it matters | Mitigation |
|---|---|---|
| Correlation mistaken for causation | Users may read a pattern as proof | Label associations; use experiments; show limitations |
| Insufficient data | Small samples create unstable insights | Minimum complete days; show `n`; allow `inconclusive` |
| Confounding factors | Other changes affect outcomes | Capture confounders as nodes; flag affected phases |
| Temporal misalignment | Same-day joins connect the wrong events | `NEXT_DAY`, `observedAt`, explicit attribution rule |
| Missing permissions/data | Users may grant only partial access | `CoverageWindow` states; never treat missing as zero |
| Privacy concerns | Wellness data is sensitive | Local-only demo, synthetic data, consent, deletion |
| Cloud AI exposure | Cloud LLM calls may transmit context | Minimise context; disclose; offer a local model |
| Overbuilt architecture | Too many agents/integrations delay the loop | One assistant, few validated tools, one UI |
| Relate integration risk | Runtime or persistence assumptions may be wrong | Verify install, `.rl` persistence and queries in hour 0 |
| Weak differentiation | Dashboards and basic correlations already exist | Make N-of-1 experiments the central workflow |
| Derivative optics | The reference project is a direct competitor | Different domain, schema, queries, UI and demo; cite inspiration once |
| Scope collapse | The full plan cannot ship in the window | Cut to one end-to-end loop; drop mobile and integrations |
| Single-process ownership | Two processes cannot write one store | One FastAPI process owns the `.rl`; clients use its API |
| 3D performance | Large graphs stall on judge hardware | Cap nodes, settle physics, provide a 2D fallback |
| Late-arriving data | Syncs and corrections change results | `SUPERSEDES` edges; version results; show `recordedAt` |

------------------------------------------------------------------------

# 18. Key Product and Engineering Decisions

The current recommended decisions are:

| Decision area | Recommended choice |
|---|---|
| Product name | WellLoop |
| Product positioning | Personal Wellness Experiment OS |
| Hackathon platform | Web only (single-page app) |
| Primary use case | Sleep & Energy Intelligence |
| Signature feature | Personal Experiment Engine |
| Graph technology | Neo4j Relate, Cypher 25, `relate-db` in Python |
| Graph role | Persistent source of connected personal context |
| Storage mode | Single-file `.rl` committed to the repository |
| Backend | Python + FastAPI; one process owns the store |
| Mobile | Post-hackathon; native adapters later |
| Analytics | Deterministic Python with small-sample guardrails |
| AI | Read-only MCP plus a few domain tools; explanation only |
| Graph visualisation | Dedicated full-screen 3D graph page + calm dashboard + 2D evidence timeline + read-only Cypher console |
| Initial data | Seeded synthetic history; manual check-ins later |
| Wearable integration | Post-hackathon |
| Privacy approach | Local-only, synthetic demo, no encryption claims |
| Product boundary | Wellness, not diagnosis or treatment |
| Main differentiation | Structured, transparent, user-led N-of-1 experiments |
| Reference projects | Patterns only; no code, schema, copy or visuals |

------------------------------------------------------------------------

# 19. Open Questions

## Resolved by the Relate documentation

1.  The Python package is `relate-db` (`import relate`); queries run in
    process through a native extension.
2.  Persistence is in-memory, a directory, or a single `.rl` file.
3.  Relate can be embedded in the FastAPI process; one process owns the
    store.
4.  The query language is Cypher 25.
5.  `relate serve --mcp --read-only` is the built-in MCP surface.
6.  The browser build is WebAssembly; full-text, vector indexes and a
    visualisation helper are available.

## Still to decide for the build

1.  Single-file `.rl` or a JSON-codec directory for the demo?
    (Recommendation: `.rl`, plus a generated graph report.)
2.  Which minimal habit set best demonstrates the loop? (Recommendation:
    afternoon caffeine, late exercise, late screen time.)
3.  What is the minimum complete-day threshold for an evaluation?
    (Recommendation: 5 per phase, configurable.)
4.  Which uncertainty statement can the design honestly support?
    (Recommendation: difference, `n`, missingness and a plain-language
    caveat; no p-value.)
5.  How is a value attributed to a day when it arrives late?
    (Recommendation: `observedAt` plus a documented attribution rule.)
6.  The graph queries `/api/graph` live; the static export is a one-file snapshot
    of the same payload.
    (Recommendation: generated JSON for the demo; live only if time.)
7.  Which two or three MCP tools are enough for the demo?
    (Recommendation: `get_daily_context`, `explain_insight`,
    `what_to_test_next`.)
8.  What is the smallest set of files a judge must run? (Recommendation:
    `make demo` plus `relate query --read-only`.)

------------------------------------------------------------------------

# 20. Final Recommendation

Build **WellLoop** as a Personal Wellness Experiment OS, but ship only the
experiment loop in the hackathon window.

The MVP must do one thing exceptionally well:

> Connect sleep, habits and energy in a persistent Relate graph, identify a
> personal pattern with its evidence path, help the user define a measurable
> experiment, and evaluate the outcome transparently.

Prioritise in this order:

1.  One end-to-end loop: question → evidence → experiment → evaluation.
2.  Relate as the source of truth, with temporal edges and evidence lineage.
3.  The Personal Experiment Engine as the signature capability.
4.  Deterministic Python analytics with small-sample guardrails.
5.  A judge-facing `START_HERE.md`, a committed sample store and a 90-second
    video.
6.  A dedicated 3D graph page that makes temporal alignment visible, plus a
    node inspector and a read-only Cypher console.
7.  AI as an explanation layer over validated tools, not an authority.
8.  Mobile, wearables and encryption only after the loop is proven.

The strongest submission is not the one with the most integrations or the
most agents. It is the one a judge can clone, run and understand in five
minutes, where the graph visibly does the reasoning and the experiment loop
is unmistakably WellLoop's.

------------------------------------------------------------------------

# Appendix A --- Research References

The following references were consulted during concept, competitor and
platform research. Feature availability and documentation can change; verify
current details before implementation or public claims.

## Hackathon and Relate

-   Neo4j Relate Hackathon: https://relate.devpost.com/
-   Relate documentation: https://relatedb.ai/docs/get-started/install
-   Relate source: https://github.com/relatedb/relate
-   Relate limitations: https://github.com/relatedb/relate/blob/main/docs/limitations.md
-   Relate ideas: https://github.com/jexp/relate-ideas

## the reference submission / the reference submission (reference, not template)

-   Placeholder repository: https://github.com/Health-Integration-Hub/the reference submission
-   Code repository: https://github.com/the reference submission
-   Devpost: https://devpost.com/software/the reference submission-my-local-health-graph-not-the-cloud-s
-   Demo: https://the reference submission.mabu.red/try/

## Apple Health

-   HealthKit: https://developer.apple.com/documentation/healthkit
-   HealthKit authorisation: https://developer.apple.com/documentation/healthkit/authorizing_access_to_health_data
-   Apple privacy: https://www.apple.com/privacy/

## Android Health Connect

-   Health Connect developer guide: https://developer.android.com/health-and-fitness/guides/health-connect
-   Health Connect data types: https://developer.android.com/health-and-fitness/guides/health-connect/data-types
-   Health Connect permissions and setup: https://developer.android.com/health-and-fitness/guides/health-connect/develop/get-started

## Oura

-   Oura Support / Trends: https://support.ouraring.com/
-   Oura: https://ouraring.com/

------------------------------------------------------------------------

# Appendix B --- Important Interpretation Notes

-   All sample dashboard values and experiment examples in this document are illustrative.
-   The Cypher examples are written for Cypher 25 and must be adapted to the implemented schema.
-   Relate is single-process, one graph per store, with the working set in memory. The hackathon demo is single-user.
-   Relate does not provide application-level encryption, authentication or key management; do not claim otherwise.
-   The local-first gateway is a post-hackathon direction, not a validated deployment.
-   the reference submission/the reference submission is a competitor and a source of patterns, not a template. Do not copy its schema, code, copy or visuals.
-   Oura already offers habit/biometric association features; WellLoop's differentiation is the complete structured experiment lifecycle and transparent evaluation, not basic correlation discovery.
-   HealthKit and Health Connect permissions are user-controlled and can be partial. Missing data must not be interpreted as a negative measurement.
-   WellLoop is a wellness self-observation product, not a medical diagnosis or treatment system.
-   Check the Devpost page and the Relate version again before submitting; details can change.
