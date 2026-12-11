// WellLoop graph schema -- Relate / Cypher 25
// Every statement is idempotent. Run once per store.

CREATE CONSTRAINT person_id IF NOT EXISTS FOR (n:Person) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT day_id IF NOT EXISTS FOR (n:Day) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT sleep_id IF NOT EXISTS FOR (n:SleepSession) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT habit_id IF NOT EXISTS FOR (n:HabitEvent) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT mood_id IF NOT EXISTS FOR (n:MoodEntry) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT activity_id IF NOT EXISTS FOR (n:ActivitySession) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT checkin_id IF NOT EXISTS FOR (n:CheckIn) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT confounder_name IF NOT EXISTS FOR (n:Confounder) REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT coverage_id IF NOT EXISTS FOR (n:CoverageWindow) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT hypothesis_id IF NOT EXISTS FOR (n:Hypothesis) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT experiment_id IF NOT EXISTS FOR (n:Experiment) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT phase_id IF NOT EXISTS FOR (n:ExperimentPhase) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT plan_id IF NOT EXISTS FOR (n:AnalysisPlan) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT result_id IF NOT EXISTS FOR (n:ExperimentResult) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT evidence_id IF NOT EXISTS FOR (n:EvidenceWindow) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT insight_id IF NOT EXISTS FOR (n:Insight) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT source_id IF NOT EXISTS FOR (n:DataSource) REQUIRE n.id IS UNIQUE;

CREATE INDEX day_person IF NOT EXISTS FOR (n:Day) ON (n.personId);
CREATE INDEX day_index IF NOT EXISTS FOR (n:Day) ON (n.dayIndex);
CREATE INDEX day_date IF NOT EXISTS FOR (n:Day) ON (n.date);
CREATE INDEX habit_type IF NOT EXISTS FOR (n:HabitEvent) ON (n.type);
CREATE INDEX experiment_status IF NOT EXISTS FOR (n:Experiment) ON (n.status);
CREATE FULLTEXT INDEX habit_text IF NOT EXISTS FOR (n:HabitEvent) ON EACH [n.label, n.notes];

// Semantic search: 256-dimension hashed-trigram embedding of label/type/notes.
CREATE VECTOR INDEX habit_semantic IF NOT EXISTS FOR (n:HabitEvent) ON (n.embedding)
OPTIONS {indexConfig: {`vector.dimensions`: 256, `vector.similarity_function`: 'cosine'}};
