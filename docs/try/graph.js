// Loads the WellLoop sample graph into an in-memory Relate database (WASM)
// and holds the preset queries the page offers. No DOM here.

const BATCH = 200;
const TMP_LABEL = "_TryLoad";
const TMP_KEY = "_tid";
const REPO = "https://github.com/lavishlyinspired/WellLoop/blob/main/";

function run(db, cypher, params) {
  const result = JSON.parse(db.execute(cypher, params === undefined ? null : JSON.stringify(params)));
  if (result.error) throw new Error(`${result.error}\n${cypher}`);
  return result;
}

function chunks(list, size) {
  const out = [];
  for (let i = 0; i < list.length; i += size) out.push(list.slice(i, i + size));
  return out;
}

function groupBy(list, key) {
  const map = new Map();
  for (const item of list) {
    const value = key(item);
    if (!map.has(value)) map.set(value, []);
    map.get(value).push(item);
  }
  return map;
}

const quote = (name) => "`" + String(name).replaceAll("`", "``") + "`";

/** Create the schema, then every node and relationship. Returns counts and schema info. */
export function loadGraph(db, data) {
  const schema = { created: 0, skipped: [] };
  for (const statement of data.schema || []) {
    const result = JSON.parse(db.execute(statement, null));
    if (result.error) schema.skipped.push({ statement, error: result.error });
    else schema.created += 1;
  }

  run(db, `CREATE INDEX try_load_id IF NOT EXISTS FOR (n:${TMP_LABEL}) ON (n.${TMP_KEY})`);
  const byLabels = groupBy(data.nodes, ([, labels]) => labels.join("\u0000"));
  for (const [key, nodes] of byLabels) {
    const labels = key.split("\u0000").filter(Boolean).map(quote).join(":");
    const cypher = `UNWIND $rows AS row CREATE (n:${labels ? labels + ":" : ""}${TMP_LABEL}) ` +
      `SET n = row.p, n.${TMP_KEY} = row.i`;
    for (const part of chunks(nodes, BATCH)) {
      run(db, cypher, { rows: part.map(([i, , props]) => ({ i, p: props })) });
    }
  }

  const byType = groupBy(data.relationships, ([, , type]) => type);
  for (const [type, rels] of byType) {
    const cypher = `UNWIND $rows AS row MATCH (a:${TMP_LABEL} {${TMP_KEY}: row.s}) ` +
      `MATCH (b:${TMP_LABEL} {${TMP_KEY}: row.t}) CREATE (a)-[x:${quote(type)}]->(b) SET x = row.p`;
    for (const part of chunks(rels, BATCH)) {
      run(db, cypher, { rows: part.map(([s, t, , props]) => ({ s, t, p: props })) });
    }
  }

  const floats = data.floats || { nodes: [], relationships: [] };
  for (const [index, key] of floats.nodes) {
    run(db, `MATCH (n:${TMP_LABEL} {${TMP_KEY}: $i}) SET n.${quote(key)} = toFloat(n.${quote(key)})`, { i: index });
  }
  for (const [start, end, type, key] of floats.relationships) {
    run(
      db,
      `MATCH (:${TMP_LABEL} {${TMP_KEY}: $s})-[x:${quote(type)}]->(:${TMP_LABEL} {${TMP_KEY}: $t}) ` +
        `SET x.${quote(key)} = toFloat(x.${quote(key)})`,
      { s: start, t: end }
    );
  }

  run(db, `MATCH (n:${TMP_LABEL}) REMOVE n:${TMP_LABEL}, n.${TMP_KEY}`);
  run(db, "DROP INDEX try_load_id IF EXISTS");

  const nodes = run(db, "MATCH (n) RETURN count(n) AS n").rows[0].n;
  const relationships = run(db, "MATCH ()-[r]->() RETURN count(r) AS n").rows[0].n;
  return { nodes, relationships, schema };
}

/** The Relate version the engine reports. */
export function relateVersion(db) {
  const result = JSON.parse(db.execute("CALL dbms.components() YIELD name, versions RETURN name, versions", null));
  const row = (result.rows || []).find((item) => item.name === "Relate");
  return row ? row.versions[0] : null;
}

// The same 256-dimension hashed-trigram embedding as wellloop/text_embed.py.
const DIMS = 256;

export function embed(text) {
  const normalized = String(text || "")
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
  const vector = new Array(DIMS).fill(0);
  for (const word of normalized.split(" ").filter(Boolean)) {
    const padded = ` ${word} `;
    for (let i = 0; i + 3 <= padded.length; i += 1) {
      const trigram = padded.slice(i, i + 3);
      let hash = 0x811c9dc5;
      for (const byte of new TextEncoder().encode(trigram)) {
        hash ^= byte;
        hash = Math.imul(hash, 0x01000193) >>> 0;
      }
      vector[hash % DIMS] += 1;
    }
  }
  const norm = Math.sqrt(vector.reduce((sum, value) => sum + value * value, 0));
  return norm ? vector.map((value) => Math.round((value / norm) * 1e6) / 1e6) : vector;
}

export const PRESETS = [
  {
    id: "labels",
    title: "What the graph is made of",
    explain: "Every node label and how many nodes carry it.",
    file: "wellloop/relate_queries.py",
    cypher: "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS nodes ORDER BY nodes DESC",
  },
  {
    id: "relationships",
    title: "Relationship types",
    explain: "The edges that make this a graph, not a table.",
    file: "wellloop/relate_queries.py",
    cypher: "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS edges ORDER BY edges DESC",
  },
  {
    id: "next-day",
    title: "Caffeine today → sleep tonight",
    explain: "One walk across HAS_HABIT, NEXT_DAY and HAS_SLEEP.",
    file: "wellloop/relate_queries.py",
    cypher: `MATCH (d:Day)-[:HAS_HABIT]->(h:HabitEvent {type:'afternoon_caffeine'}),
       (d)-[:NEXT_DAY]->(n:Day)-[:HAS_SLEEP]->(s:SleepSession)
RETURN d.date AS day, h.time AS caffeine, s.onsetTime AS nextSleep, s.onsetMin AS onsetMin
ORDER BY d.date LIMIT 10`,
  },
  {
    id: "phase",
    title: "Phase comparison in one query",
    explain: "Experiment → Phase → Day → next night, compared in one traversal.",
    file: "wellloop/relate_queries.py",
    cypher: `MATCH (e:Experiment {id:'exp-caffeine-2pm'})-[:HAS_PHASE]->(p:ExperimentPhase)
       -[:INCLUDES_DAY]->(d:Day)-[:NEXT_DAY]->(:Day)-[:HAS_SLEEP]->(s:SleepSession)
RETURN p.type AS phase, count(DISTINCT d) AS nights, avg(s.onsetMin) AS meanOnset`,
  },
  {
    id: "evidence",
    title: "Evidence lineage",
    explain: "An insight, its evidence window, and the days inside it.",
    file: "wellloop/relate_queries.py",
    cypher: `MATCH (i:Insight {id:'insight-caffeine-sleep-energy'})
       -[:SUPPORTED_BY]->(w:EvidenceWindow)-[:CONTAINS]->(d:Day)
RETURN w.id AS window, count(d) AS days`,
  },
  {
    id: "untested",
    title: "What should I test next?",
    explain: "An untested hypothesis, found by traversal instead of a backlog table.",
    file: "wellloop/analytics.py",
    cypher: `MATCH (h:Hypothesis {status:'untested'})
RETURN h.id AS id, h.statement AS statement`,
  },
  {
    id: "fulltext",
    title: "Full-text search",
    explain: "Relate's FULLTEXT INDEX over habit labels and notes.",
    file: "wellloop/schema.cypher",
    cypher: `MATCH (h:HabitEvent)
SEARCH h IN (FULLTEXT INDEX habit_text FOR 'coffee' LIMIT 5) SCORE AS score
RETURN h.label AS label, h.notes AS notes, score ORDER BY score DESC`,
  },
  {
    id: "semantic",
    title: "Semantic search (vector index)",
    explain: "A hashed-trigram embedding, queried through Relate's vector index. Try “evening walk”.",
    file: "wellloop/text_embed.py",
    params: { embedding: embed("evening walk") },
    cypher: `CALL db.index.vector.queryNodes('habit_semantic', 5, $embedding)
YIELD node, score
RETURN node.label AS label, node.notes AS notes, score ORDER BY score DESC`,
  },
  {
    id: "path",
    title: "A few days in a row",
    explain: "A variable-length NEXT_DAY path across the timeline.",
    file: "wellloop/schema.cypher",
    cypher: `MATCH p=(a:Day {date:'2026-09-12'})-[:NEXT_DAY*1..4]->(b:Day)
RETURN [n IN nodes(p) | n.date] AS days`,
  },
];

for (const preset of PRESETS) {
  preset.url = preset.url || `${REPO}${preset.file}`;
}
