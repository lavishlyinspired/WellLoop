(function () {
  "use strict";

  const COLORS = {
    Person: "#f8fafc",
    Day: "#2dd4bf",
    SleepSession: "#818cf8",
    HabitEvent: "#f59e0b",
    MoodEntry: "#f472b6",
    ActivitySession: "#22d3ee",
    CheckIn: "#4ade80",
    Confounder: "#f87171",
    CoverageWindow: "#64748b",
    Experiment: "#f8fafc",
    ExperimentPhase: "#94a3b8",
    ExperimentResult: "#c084fc",
    EvidenceWindow: "#5eead4",
    Insight: "#fb7185",
    Hypothesis: "#fbbf24",
    AnalysisPlan: "#64748b",
  };

  const NODE_SIZE = {
    Person: 11,
    Experiment: 8,
    ExperimentPhase: 5,
    AnalysisPlan: 3.6,
    ExperimentResult: 7,
    EvidenceWindow: 6,
    Insight: 6,
    Hypothesis: 5,
    Day: 4.6,
    SleepSession: 3.2,
    MoodEntry: 3.2,
    HabitEvent: 2.8,
    ActivitySession: 3,
    CheckIn: 2.4,
    Confounder: 4.2,
    CoverageWindow: 2,
  };

  const LINK_STYLE = {
    NEXT_DAY: { color: "#38bdf8", width: 1.05, opacity: 0.5, particles: 1 },
    HAS_DAY: { color: "#1e293b", width: 0.25, opacity: 0.07, particles: 0 },
    HAS_SLEEP: { color: "#818cf8", width: 0.8, opacity: 0.42, particles: 0 },
    HAS_HABIT: { color: "#f59e0b", width: 0.8, opacity: 0.42, particles: 0 },
    HAS_MOOD: { color: "#f472b6", width: 0.8, opacity: 0.42, particles: 0 },
    HAS_ACTIVITY: { color: "#22d3ee", width: 0.7, opacity: 0.36, particles: 0 },
    FOR_DAY: { color: "#4ade80", width: 0.5, opacity: 0.16, particles: 0 },
    FOR_EXPERIMENT: { color: "#4ade80", width: 0.5, opacity: 0.16, particles: 0 },
    OCCURS_ON: { color: "#f87171", width: 0.7, opacity: 0.32, particles: 0 },
    AFFECTS: { color: "#f87171", width: 0.7, opacity: 0.32, particles: 0 },
    COVERS: { color: "#64748b", width: 0.6, opacity: 0.26, particles: 0 },
    CONTAINS: { color: "#2dd4bf", width: 0.6, opacity: 0.14, particles: 0 },
    DERIVED_FROM: { color: "#c084fc", width: 1.2, opacity: 0.72, particles: 1 },
    SUPPORTED_BY: { color: "#c084fc", width: 1.2, opacity: 0.72, particles: 1 },
    GENERATED_FROM: { color: "#fbbf24", width: 0.9, opacity: 0.5, particles: 0 },
    HAS_PHASE: { color: "#94a3b8", width: 1.0, opacity: 0.55, particles: 0 },
    INCLUDES_DAY: { color: "#475569", width: 0.4, opacity: 0.14, particles: 0 },
    HAS_RESULT: { color: "#c084fc", width: 1.0, opacity: 0.6, particles: 0 },
    TESTS: { color: "#fbbf24", width: 1.0, opacity: 0.6, particles: 0 },
    HAS_ANALYSIS_PLAN: { color: "#94a3b8", width: 0.6, opacity: 0.28, particles: 0 },
    EVALUATES: { color: "#94a3b8", width: 0.7, opacity: 0.32, particles: 0 },
    HAS_INSIGHT: { color: "#fb7185", width: 0.8, opacity: 0.38, particles: 0 },
    HAS_EXPERIMENT: { color: "#f8fafc", width: 0.7, opacity: 0.28, particles: 0 },
    HAS_HYPOTHESIS: { color: "#fbbf24", width: 0.7, opacity: 0.28, particles: 0 },
    RELATES_TO: { color: "#5eead4", width: 1.0, opacity: 0.5, particles: 0 },
  };

  const LINK_DISTANCE = {
    NEXT_DAY: 26,
    HAS_DAY: 80,
    HAS_SLEEP: 12,
    HAS_HABIT: 12,
    HAS_MOOD: 12,
    HAS_ACTIVITY: 12,
    FOR_DAY: 8,
    FOR_EXPERIMENT: 10,
    OCCURS_ON: 14,
    AFFECTS: 16,
    COVERS: 10,
    CONTAINS: 9,
    DERIVED_FROM: 18,
    SUPPORTED_BY: 18,
    GENERATED_FROM: 18,
    HAS_PHASE: 18,
    INCLUDES_DAY: 8,
    HAS_RESULT: 14,
    TESTS: 18,
    HAS_ANALYSIS_PLAN: 12,
    EVALUATES: 14,
    HAS_INSIGHT: 14,
    HAS_EXPERIMENT: 16,
    HAS_HYPOTHESIS: 16,
    RELATES_TO: 22,
  };

  const TIMELINE_HIDDEN_LINKS = new Set([
    "HAS_DAY",
    "CONTAINS",
    "FOR_DAY",
    "FOR_EXPERIMENT",
    "INCLUDES_DAY",
    "COVERS",
    "HAS_INSIGHT",
    "HAS_EXPERIMENT",
    "HAS_HYPOTHESIS",
    "HAS_ANALYSIS_PLAN",
    "EVALUATES",
    "FROM_SOURCE",
  ]);

  const LABEL_PRIORITY = {
    Person: 0,
    Experiment: 1,
    ExperimentResult: 2,
    Insight: 3,
    Hypothesis: 4,
    Confounder: 5,
    Day: 6,
  };

  const GROUPS = [
    { id: "days", label: "Days", labels: ["Person", "Day"] },
    { id: "sleep", label: "Sleep", labels: ["SleepSession"] },
    { id: "habits", label: "Habits", labels: ["HabitEvent", "ActivitySession"] },
    { id: "energy", label: "Energy", labels: ["MoodEntry"] },
    { id: "checkins", label: "Check-ins", labels: ["CheckIn"] },
    {
      id: "experiments",
      label: "Experiments",
      labels: ["Experiment", "ExperimentPhase", "AnalysisPlan", "ExperimentResult"],
    },
    {
      id: "evidence",
      label: "Evidence",
      labels: ["EvidenceWindow", "Insight", "Hypothesis"],
    },
    { id: "context", label: "Context", labels: ["Confounder", "CoverageWindow"] },
  ];

  const GROUP_BY_LABEL = {};
  GROUPS.forEach((group) => group.labels.forEach((label) => (GROUP_BY_LABEL[label] = group.id)));

  const META_LABELS = new Set([
    "Person",
    "Experiment",
    "ExperimentPhase",
    "AnalysisPlan",
    "ExperimentResult",
    "EvidenceWindow",
    "Insight",
    "Hypothesis",
  ]);

  const STYLE = `
  .wl3d-root { position:absolute; inset:0; overflow:hidden; background:
    radial-gradient(1200px 700px at 18% 8%, rgba(45,212,191,.10), transparent 55%),
    radial-gradient(900px 600px at 88% 18%, rgba(192,132,252,.10), transparent 60%),
    radial-gradient(700px 500px at 55% 110%, rgba(56,189,248,.08), transparent 60%),
    #060b14; color:#e2e8f0;
    font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
  .wl3d-root::before { content:""; position:absolute; inset:0; pointer-events:none;
    background-image: radial-gradient(rgba(148,163,184,.16) 1px, transparent 1px);
    background-size: 34px 34px; opacity:.28;
    mask-image: radial-gradient(circle at 55% 45%, black, transparent 78%); }
  .wl3d-root::after { content:""; position:absolute; inset:0; pointer-events:none;
    background: radial-gradient(ellipse at center, transparent 45%, rgba(2,6,12,.55) 100%); }
  .wl3d-canvas { position:absolute; inset:0; }
  .wl3d-canvas canvas { display:block; }
  .wl3d-toolbar, .wl3d-filters, .wl3d-legend, .wl3d-stats, .wl3d-hint, .wl3d-inspector {
    position:absolute; z-index:5; }
  .wl3d-toolbar { top:14px; left:14px; display:flex; gap:6px; align-items:center;
    padding:6px; border-radius:10px; background:rgba(9,16,28,.78);
    border:1px solid rgba(148,163,184,.16); backdrop-filter: blur(10px);
    box-shadow: 0 10px 30px rgba(0,0,0,.28); }
  .wl3d-toolbar button { appearance:none; border:0; background:transparent; color:#94a3b8;
    font:600 11px/1 ui-sans-serif, system-ui, sans-serif; letter-spacing:.02em;
    padding:7px 9px; border-radius:7px; cursor:pointer; transition: all .16s ease; }
  .wl3d-toolbar button:hover { color:#e2e8f0; background:rgba(148,163,184,.12); }
  .wl3d-toolbar button.active { color:#04201c; background:#2dd4bf; }
  .wl3d-seg { display:flex; gap:2px; padding:2px; border-radius:8px;
    background:rgba(2,6,12,.55); border:1px solid rgba(148,163,184,.12); }
  .wl3d-toolbar .sep { width:1px; height:18px; background:rgba(148,163,184,.18); margin:0 2px; }
  .wl3d-filters { top:62px; left:14px; display:flex; flex-wrap:wrap; gap:5px; max-width:min(560px, calc(100% - 28px)); }
  .wl3d-chip { appearance:none; cursor:pointer; border:1px solid rgba(148,163,184,.18);
    background:rgba(9,16,28,.72); color:#94a3b8; font:600 10.5px/1 ui-sans-serif, system-ui, sans-serif;
    padding:6px 9px; border-radius:999px; backdrop-filter: blur(8px); transition: all .16s ease; }
  .wl3d-chip:hover { color:#e2e8f0; border-color:rgba(148,163,184,.35); }
  .wl3d-chip.on { color:#d1fae5; border-color:rgba(45,212,191,.45); background:rgba(20,184,166,.14); }
  .wl3d-chip.off { opacity:.45; }
  .wl3d-stats { top:16px; left:50%; transform:translateX(-50%); display:flex; align-items:center; gap:8px;
    padding:7px 12px; border-radius:999px; background:rgba(9,16,28,.7);
    border:1px solid rgba(148,163,184,.16); backdrop-filter: blur(10px);
    font:600 10.5px/1 ui-sans-serif, system-ui, sans-serif; color:#94a3b8; letter-spacing:.03em; white-space:nowrap; }
  .wl3d-stats b { color:#e2e8f0; font-weight:700; }
  .wl3d-stats em { font-style:normal; color:#2dd4bf; text-transform:uppercase; letter-spacing:.08em; font-size:9.5px; }
  .wl3d-stats .wl3d-source { color:#64748b; font-weight:500; }
  .wl3d-legend { left:14px; bottom:14px; display:flex; flex-wrap:wrap; gap:5px 10px; max-width:min(620px, calc(100% - 28px));
    padding:9px 11px; border-radius:10px; background:rgba(9,16,28,.72);
    border:1px solid rgba(148,163,184,.14); backdrop-filter: blur(10px); font-size:10.5px; color:#cbd5e1; }
  .wl3d-legend span { display:inline-flex; align-items:center; gap:5px; white-space:nowrap; }
  .wl3d-legend i { width:8px; height:8px; border-radius:50%; display:inline-block; box-shadow:0 0 8px currentColor; }
  .wl3d-hint { left:50%; bottom:16px; transform:translateX(-50%); font-size:10.5px; color:#64748b;
    letter-spacing:.02em; background:rgba(9,16,28,.55); padding:6px 10px; border-radius:999px;
    border:1px solid rgba(148,163,184,.1); backdrop-filter: blur(6px); white-space:nowrap; }
  .wl3d-label { position:absolute; left:0; top:0; z-index:3; pointer-events:none;
    padding:2px 6px; border-radius:5px; background:rgba(6,11,20,.72);
    border:1px solid rgba(148,163,184,.18); color:#cbd5e1;
    font:600 9.5px/1.2 ui-sans-serif, system-ui, sans-serif; letter-spacing:.03em;
    white-space:nowrap; transform:translate(-50%,-160%); transition:opacity .2s ease;
    backdrop-filter: blur(4px); }
  .wl3d-label.meta { color:#e2e8f0; border-color:rgba(45,212,191,.35); background:rgba(6,20,24,.8); }
  .wl3d-label.dim { opacity:.16; }
  .wl3d-inspector { left:14px; top:116px; width:330px; max-height:calc(100% - 230px); overflow:auto;
    padding:16px; border-radius:14px; background:rgba(9,16,28,.92);
    border:1px solid rgba(148,163,184,.2); backdrop-filter: blur(16px);
    box-shadow: 0 20px 60px rgba(0,0,0,.45); }
  .wl3d-inspector[hidden] { display:none; }
  .wl3d-inspector h3 { margin:2px 0 3px; font-size:17px; line-height:1.25; color:#f8fafc; letter-spacing:-.01em; }
  .wl3d-inspector code { display:inline-block; font-size:10.5px; color:#5eead4; background:rgba(45,212,191,.08);
    border:1px solid rgba(45,212,191,.18); padding:2px 5px; border-radius:5px; word-break:break-all; }
  .wl3d-eyebrow { font-size:9.5px; font-weight:700; letter-spacing:.14em; text-transform:uppercase; color:#64748b; }
  .wl3d-close { position:absolute; top:10px; right:10px; appearance:none; border:1px solid rgba(148,163,184,.2);
    background:rgba(2,6,12,.5); color:#94a3b8; width:24px; height:24px; border-radius:7px;
    cursor:pointer; font-size:15px; line-height:1; }
  .wl3d-close:hover { color:#f8fafc; }
  .wl3d-props { display:grid; grid-template-columns:1fr; gap:5px; margin:12px 0 4px; }
  .wl3d-prop { display:grid; grid-template-columns:96px 1fr; gap:8px; font-size:11px; line-height:1.35; }
  .wl3d-prop dt { color:#64748b; }
  .wl3d-prop dd { margin:0; color:#cbd5e1; word-break:break-word; }
  .wl3d-section-title { margin:14px 0 6px; font-size:9.5px; font-weight:700; letter-spacing:.14em;
    text-transform:uppercase; color:#64748b; }
  .wl3d-rels { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:4px; }
  .wl3d-rels button { appearance:none; width:100%; text-align:left; cursor:pointer;
    border:1px solid rgba(148,163,184,.12); background:rgba(148,163,184,.05);
    color:#cbd5e1; border-radius:7px; padding:6px 8px; font:500 10.5px/1.35 ui-sans-serif, system-ui, sans-serif; }
  .wl3d-rels button:hover { border-color:rgba(45,212,191,.35); background:rgba(45,212,191,.08); }
  .wl3d-rels .dir { color:#64748b; margin-right:4px; }
  .wl3d-rels .type { color:#5eead4; font-weight:700; }
  .wl3d-rels .who { color:#94a3b8; }
  .wl3d-focus { margin-top:12px; width:100%; appearance:none; cursor:pointer;
    border:1px solid rgba(45,212,191,.4); background:rgba(45,212,191,.12); color:#5eead4;
    border-radius:8px; padding:7px 9px; font:700 11px/1 ui-sans-serif, system-ui, sans-serif; }
  .wl3d-focus:hover { background:rgba(45,212,191,.2); }
  @media (max-width: 820px) {
    .wl3d-filters { max-width:calc(100% - 28px); }
    .wl3d-inspector { left:14px; right:14px; width:auto; top:auto; bottom:64px; max-height:48%; }
    .wl3d-legend, .wl3d-stats { display:none; }
    .wl3d-hint { bottom:14px; }
  }
  `;

  function ensureStyles() {
    if (document.getElementById("wl3d-styles")) return;
    const style = document.createElement("style");
    style.id = "wl3d-styles";
    style.textContent = STYLE;
    document.head.appendChild(style);
  }

  const esc = (value) =>
    String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");

  const clamp = (value, low, high) => Math.max(low, Math.min(high, value));

  function phaseZ(phase) {
    if (!phase) return 0;
    const value = String(phase);
    if (value.includes("baseline")) return -55;
    if (value.includes("intervention")) return 55;
    return 0;
  }

  function groupFor(label) {
    return GROUP_BY_LABEL[label] || "context";
  }

  function layoutContext(nodes) {
    const indices = nodes
      .map((node) => node.dayIndex)
      .filter((value) => Number.isInteger(value));
    const minI = indices.length ? Math.min(...indices) : 0;
    const maxI = indices.length ? Math.max(...indices) : 1;
    const span = Math.max(1, maxI - minI);
    return { minI, maxI, span, center: (minI + maxI) / 2 };
  }

  function timelinePosition(node, context) {
    const props = node.props || {};
    const label = node.label;
    const hasDay = Number.isInteger(node.dayIndex);
    const x = hasDay ? (node.dayIndex - context.center) * 14 : 0;
    const phase = node.phase || props.phase;
    const z = phaseZ(phase);

    if (META_LABELS.has(label)) {
      const baseY = 650;
      const baseZ = -260;
      if (label === "Person") return { x: -430, y: 760, z: baseZ };
      if (label === "Experiment") return { x: -310, y: baseY, z: baseZ };
      if (label === "AnalysisPlan") return { x: -395, y: baseY, z: baseZ - 70 };
      if (label === "ExperimentPhase") {
        const isIntervention = props.type === "intervention";
        return {
          x: -205,
          y: isIntervention ? 740 : 560,
          z: baseZ + (isIntervention ? 90 : -90),
        };
      }
      if (label === "ExperimentResult") return { x: -70, y: baseY, z: baseZ };
      if (label === "EvidenceWindow") return { x: 70, y: baseY + 50, z: baseZ };
      if (label === "Insight") return { x: 200, y: baseY, z: baseZ };
      if (label === "Hypothesis") return { x: 330, y: baseY, z: baseZ };
    }

    if (label === "Day") return { x, y: 0, z };
    if (label === "SleepSession") {
      return { x, y: clamp((Number(props.onsetMin) - 80) * 2.0, -240, 240), z: z + 40 };
    }
    if (label === "MoodEntry") {
      return { x, y: (Number(props.energy) - 5) * 42, z: z + 40 };
    }
    if (label === "HabitEvent") {
      return { x, y: props.type === "afternoon_caffeine" ? 200 : 150, z: z + 60 };
    }
    if (label === "CheckIn") return { x, y: -150, z: z + 60 };
    if (label === "Confounder") return { x, y: 265, z: z + 80 };
    if (label === "CoverageWindow") return { x, y: -255, z: z + 30 };
    if (label === "ActivitySession") return { x, y: 160, z: z + 50 };
    return { x, y: 0, z };
  }

  function nodeText(node) {
    const props = node.props || {};
    const label = node.label;
    if (label === "Person") return "You";
    if (label === "Experiment") return props.name || "Experiment";
    if (label === "ExperimentPhase") return props.type || "phase";
    if (label === "ExperimentResult") return `result · ${props.status || "stored"}`;
    if (label === "EvidenceWindow") return `window · n=${props.sampleSize ?? "—"}`;
    if (label === "Insight") return `insight · ${props.type || "claim"}`;
    if (label === "Hypothesis") return `hypothesis · ${props.status || "backlog"}`;
    if (label === "Confounder") return props.name || "confounder";
    if (label === "Day") return props.date ? props.date.slice(5) : "day";
    return label;
  }

  function nodePriority(node) {
    return LABEL_PRIORITY[node.label] ?? 9;
  }

  function shouldLabel(node) {
    if (node.label === "Day") return Number.isInteger(node.dayIndex) && node.dayIndex % 21 === 0;
    return ["Person", "Experiment", "ExperimentResult", "Insight", "Hypothesis", "Confounder"].includes(
      node.label
    );
  }

  function overlaps(a, b, pad = 4) {
    return !(
      a.x + a.w + pad < b.x ||
      b.x + b.w + pad < a.x ||
      a.y + a.h + pad < b.y ||
      b.y + b.h + pad < a.y
    );
  }

  function tooltip(node) {
    const props = node.props || {};
    const rows = [
      ["label", node.label],
      ["id", props.id || node.id],
      props.date ? ["date", props.date] : null,
      props.onsetTime ? ["onset", props.onsetTime] : null,
      props.onsetMin != null ? ["onset min", props.onsetMin] : null,
      props.energy != null ? ["energy", props.energy] : null,
      props.status ? ["status", props.status] : null,
      props.sampleSize != null ? ["n", props.sampleSize] : null,
    ].filter(Boolean);
    return `<div style="max-width:280px;font:11px/1.5 ui-sans-serif,system-ui,sans-serif">
      ${rows
        .map(
          ([key, value]) =>
            `<div><span style="color:#64748b">${esc(key)}</span> <b style="color:#e2e8f0">${esc(value)}</b></div>`
        )
        .join("")}
    </div>`;
  }

  function normalizeNodes(payload) {
    return (payload.nodes || []).map((node) => {
      const label = node.label || (node.labels && node.labels[0]) || "Node";
      return { ...node, label, props: node.props || {}, __id: String(node.id) };
    });
  }

  function normalizeLinks(payload) {
    return (payload.links || []).map((link) => ({
      ...link,
      __source: typeof link.source === "object" ? String(link.source.id) : String(link.source),
      __target: typeof link.target === "object" ? String(link.target.id) : String(link.target),
      props: link.props || {},
    }));
  }

  function render(container, payload, options) {
    ensureStyles();
    if (typeof container.__wl3dCleanup === "function") container.__wl3dCleanup();
    container.innerHTML = "";

    const data = payload || {};
    const nodes = normalizeNodes(data);
    const links = normalizeLinks(data);
    const byId = new Map(nodes.map((node) => [node.__id, node]));
    const context = layoutContext(nodes);

    const adjacency = new Map();
    links.forEach((link) => {
      if (!adjacency.has(link.__source)) adjacency.set(link.__source, []);
      if (!adjacency.has(link.__target)) adjacency.set(link.__target, []);
      adjacency.get(link.__source).push({ direction: "out", type: link.type, other: link.__target });
      adjacency.get(link.__target).push({ direction: "in", type: link.type, other: link.__source });
    });

    const state = {
      layout: "timeline",
      groups: new Set(GROUPS.map((group) => group.id)),
      selectedId: null,
      showLabels: true,
    };

    const root = document.createElement("div");
    root.className = "wl3d-root";
    const canvasHost = document.createElement("div");
    canvasHost.className = "wl3d-canvas";
    root.appendChild(canvasHost);

    const toolbar = document.createElement("div");
    toolbar.className = "wl3d-toolbar";
    toolbar.innerHTML = `
      <button type="button" data-action="reset" title="Fit the whole graph">Reset view</button>
      <button type="button" data-action="top" title="Look from above">Top</button>
      <button type="button" data-action="zoom-in" title="Zoom in">+</button>
      <button type="button" data-action="zoom-out" title="Zoom out">−</button>
      <button type="button" data-action="labels" class="active" title="Toggle labels">Labels</button>
    `;
    root.appendChild(toolbar);

    const filters = document.createElement("div");
    filters.className = "wl3d-filters";
    filters.innerHTML = GROUPS.map(
      (group) =>
        `<button type="button" class="wl3d-chip on" data-group="${group.id}">${group.label}</button>`
    ).join("");
    root.appendChild(filters);

    const stats = document.createElement("div");
    stats.className = "wl3d-stats";
    const sourceLabel = options?.source
      ? ` · <span class="wl3d-source">${esc(options.source)}</span>`
      : "";
    stats.innerHTML = `<b>${nodes.length}</b> nodes · <b>${links.length}</b> links <em>${state.layout}</em>${sourceLabel}`;
    root.appendChild(stats);

    const legend = document.createElement("div");
    legend.className = "wl3d-legend";
    legend.innerHTML = [
      ["Day", COLORS.Day],
      ["Sleep", COLORS.SleepSession],
      ["Habit", COLORS.HabitEvent],
      ["Energy", COLORS.MoodEntry],
      ["Check-in", COLORS.CheckIn],
      ["Confounder", COLORS.Confounder],
      ["Experiment", COLORS.Experiment],
      ["Result", COLORS.ExperimentResult],
      ["Evidence", COLORS.EvidenceWindow],
      ["Insight", COLORS.Insight],
    ]
      .map(
        ([name, color]) =>
          `<span><i style="color:${color};background:${color}"></i>${name}</span>`
      )
      .join("");
    root.appendChild(legend);

    const hint = document.createElement("div");
    hint.className = "wl3d-hint";
    hint.textContent = "Drag to orbit · scroll to zoom · click a node to inspect";
    root.appendChild(hint);

    const labelLayer = document.createElement("div");
    labelLayer.style.cssText = "position:absolute;inset:0;pointer-events:none;z-index:3;";
    root.appendChild(labelLayer);

    const inspector = document.createElement("aside");
    inspector.className = "wl3d-inspector";
    inspector.hidden = true;
    root.appendChild(inspector);

    container.appendChild(root);

    let graph = null;
    let labelEntries = [];

    function nodeColor(node) {
      const selected = state.selectedId;
      const base = COLORS[node.label] || "#94a3b8";
      if (!selected) return base;
      if (node.__id === selected) return "#ffffff";
      if (neighborsOf(selected).has(node.__id)) return base;
      return "#334155";
    }

    function linkColor(link) {
      const style = LINK_STYLE[link.type] || { color: "#475569" };
      const selected = state.selectedId;
      if (!selected) return style.color;
      const source = typeof link.source === "object" ? String(link.source.id) : String(link.source);
      const target = typeof link.target === "object" ? String(link.target.id) : String(link.target);
      if (source === selected || target === selected) return "#5eead4";
      const near = neighborsOf(selected);
      if (near.has(source) && near.has(target)) return style.color;
      return "#1b2638";
    }

    function linkOpacity(link) {
      const style = LINK_STYLE[link.type] || { opacity: 0.25 };
      const selected = state.selectedId;
      if (!selected) return style.opacity;
      const source = typeof link.source === "object" ? String(link.source.id) : String(link.source);
      const target = typeof link.target === "object" ? String(link.target.id) : String(link.target);
      if (source === selected || target === selected) return 0.95;
      const near = neighborsOf(selected);
      if (near.has(source) && near.has(target)) return style.opacity;
      return 0.08;
    }

    function linkWidth(link) {
      const style = LINK_STYLE[link.type] || { width: 0.4 };
      const selected = state.selectedId;
      if (!selected) return style.width;
      const source = typeof link.source === "object" ? String(link.source.id) : String(link.source);
      const target = typeof link.target === "object" ? String(link.target.id) : String(link.target);
      if (source === selected || target === selected) return Math.max(1.4, style.width + 0.6);
      return style.width;
    }

    let neighborCache = { id: null, set: new Set() };
    function neighborsOf(id) {
      if (neighborCache.id === id) return neighborCache.set;
      const set = new Set([id]);
      (adjacency.get(id) || []).forEach((edge) => set.add(edge.other));
      neighborCache = { id, set };
      return set;
    }

    function visibleNode(node) {
      return state.groups.has(groupFor(node.label));
    }

    function visibleLink(link) {
      if (state.layout === "timeline" && TIMELINE_HIDDEN_LINKS.has(link.type)) {
        if (link.type === "HAS_DAY") {
          const target =
            typeof link.target === "object" ? link.target : byId.get(String(link.target));
          return Boolean(
            target && Number.isInteger(target.dayIndex) && target.dayIndex % 30 === 0
          );
        }
        return false;
      }
      const source = typeof link.source === "object" ? link.source : byId.get(String(link.source));
      const target = typeof link.target === "object" ? link.target : byId.get(String(link.target));
      return Boolean(source && target && visibleNode(source) && visibleNode(target));
    }

    function applyVisibility() {
      if (!graph) return;
      graph.nodeVisibility(visibleNode);
      graph.linkVisibility(visibleLink);
      updateLabels();
    }

    function buildGraph() {
      if (graph) {
        if (typeof graph.pauseAnimation === "function") graph.pauseAnimation();
        if (typeof graph._destructor === "function") graph._destructor();
        graph = null;
      }
      canvasHost.innerHTML = "";
      labelLayer.innerHTML = "";
      labelEntries = [];

      const decorated = nodes.map((node) => {
        const position = timelinePosition(node, context);
        return {
          ...node,
          x: position.x,
          y: position.y,
          z: position.z,
          fx: position.x,
          fy: position.y,
          fz: position.z,
        };
      });

      graph = ForceGraph3D({ controlType: "orbit" })(canvasHost)
        .backgroundColor("rgba(0,0,0,0)")
        .showNavInfo(false)
        .nodeRelSize(5)
        .nodeOpacity(0.92)
        .nodeResolution(10)
        .nodeVal((node) => NODE_SIZE[node.label] || 2.5)
        .nodeColor(nodeColor)
        .nodeLabel(tooltip)
        .linkColor(linkColor)
        .linkWidth(linkWidth)
        .linkOpacity(linkOpacity)
        .linkCurvature((link) => (link.type === "NEXT_DAY" ? 0 : 0.07))
        .linkDirectionalParticles((link) => (LINK_STYLE[link.type]?.particles || 0))
        .linkDirectionalParticleWidth(1.15)
        .linkDirectionalParticleSpeed(0.0035)
        .onNodeClick((node) => selectNode(node.__id))
        .onNodeHover((node) => {
          canvasHost.style.cursor = node ? "pointer" : "grab";
        })
        .onBackgroundClick(() => selectNode(null))
        .onEngineStop(() => updateLabels());

      graph.cooldownTicks(0).warmupTicks(0);
      graph.graphData({ nodes: decorated, links });

      graph.cameraPosition({
        x: 0,
        y: 190,
        z: Math.max(760, context.span * 11),
      });
      setTimeout(() => graph && graph.zoomToFit(700, 80), 80);

      applyVisibility();
      buildLabels(decorated);
      updateLayoutButtons();
    }

    function buildLabels(decorated) {
      labelEntries = decorated
        .filter((node) => shouldLabel(node))
        .map((node) => {
          const label = document.createElement("div");
          label.className = `wl3d-label${META_LABELS.has(node.label) ? " meta" : ""}`;
          label.textContent = nodeText(node);
          label.dataset.id = node.__id;
          labelLayer.appendChild(label);
          return {
            node,
            label,
            w: label.offsetWidth || 64,
            h: label.offsetHeight || 16,
          };
        })
        .sort((a, b) => nodePriority(a.node) - nodePriority(b.node));
    }

    function updateLabels() {
      if (!graph) return;
      const rect = root.getBoundingClientRect();
      const placed = [];
      const ordered = labelEntries.slice().sort((a, b) => {
        const aSelected = a.node.__id === state.selectedId ? -1 : 0;
        const bSelected = b.node.__id === state.selectedId ? -1 : 0;
        return aSelected - bSelected || nodePriority(a.node) - nodePriority(b.node);
      });

      ordered.forEach(({ node, label, w, h }) => {
        const visible =
          state.showLabels && visibleNode(node) && (!state.selectedId || neighborsOf(state.selectedId).has(node.__id));
        if (!visible) {
          label.style.opacity = "0";
          return;
        }
        const point = graph.graph2ScreenCoords(node.x, node.y, node.z);
        if (
          !point ||
          point.x < -60 ||
          point.y < -60 ||
          point.x > rect.width + 60 ||
          point.y > rect.height + 60
        ) {
          label.style.opacity = "0";
          return;
        }
        const box = { x: point.x - w / 2, y: point.y - h * 1.7, w, h };
        if (placed.some((other) => overlaps(box, other, 5))) {
          label.style.opacity = "0";
          return;
        }
        placed.push(box);
        label.style.opacity = "1";
        label.style.transform = `translate(-50%,-160%) translate(${point.x}px,${point.y}px)`;
      });
    }

    function selectNode(id) {
      state.selectedId = id && byId.has(id) ? id : null;
      if (!graph) return;
      graph.nodeColor(nodeColor);
      graph.linkColor(linkColor);
      graph.linkOpacity(linkOpacity);
      graph.linkWidth(linkWidth);
      if (state.selectedId) {
        const node = byId.get(state.selectedId);
        renderInspector(node);
        inspector.hidden = false;
      } else {
        inspector.hidden = true;
      }
      updateLabels();
    }

    function renderInspector(node) {
      const props = node.props || {};
      const edges = (adjacency.get(node.__id) || []).slice(0, 28);
      const keys = Object.keys(props).sort((a, b) => {
        const order = ["id", "name", "label", "date", "type", "status", "summary"];
        const ai = order.indexOf(a);
        const bi = order.indexOf(b);
        if (ai !== -1 || bi !== -1) return (ai === -1 ? 99 : ai) - (bi === -1 ? 99 : bi);
        return a.localeCompare(b);
      });

      inspector.innerHTML = `
        <button type="button" class="wl3d-close" aria-label="Close inspector">×</button>
        <div class="wl3d-eyebrow">${esc(node.label)}</div>
        <h3>${esc(nodeText(node))}</h3>
        <code>${esc(props.id || node.__id)}</code>
        <dl class="wl3d-props">
          ${keys
            .map(
              (key) =>
                `<div class="wl3d-prop"><dt>${esc(key)}</dt><dd>${esc(
                  typeof props[key] === "object" ? JSON.stringify(props[key]) : props[key]
                )}</dd></div>`
            )
            .join("")}
        </dl>
        <div class="wl3d-section-title">Relationships · ${edges.length}</div>
        <ul class="wl3d-rels">
          ${edges
            .map((edge) => {
              const other = byId.get(edge.other);
              if (!other) return "";
              return `<li><button type="button" data-focus="${esc(edge.other)}">
                <span class="dir">${edge.direction === "out" ? "→" : "←"}</span>
                <span class="type">${esc(edge.type)}</span>
                <span class="who">${esc(other.label)} · ${esc(nodeText(other))}</span>
              </button></li>`;
            })
            .join("")}
        </ul>
        <button type="button" class="wl3d-focus">Center in graph</button>
      `;

      inspector.querySelector(".wl3d-close").addEventListener("click", () => selectNode(null));
      inspector.querySelector(".wl3d-focus").addEventListener("click", () => focusNode(node));
      inspector.querySelectorAll("[data-focus]").forEach((button) => {
        button.addEventListener("click", () => {
          const target = byId.get(button.dataset.focus);
          if (target) {
            selectNode(target.__id);
            focusNode(target);
          }
        });
      });
    }

    function focusNode(node) {
      if (!graph) return;
      const position = {
        x: Number(node.x) || 0,
        y: Number(node.y) || 0,
        z: Number(node.z) || 0,
      };
      graph.cameraPosition(
        { x: position.x + 160, y: position.y + 120, z: position.z + 520 },
        position,
        900
      );
    }

    function updateLayoutButtons() {
      stats.querySelector("em").textContent = state.layout;
    }

    toolbar.querySelector('[data-action="reset"]').addEventListener("click", () => {
      if (graph) graph.zoomToFit(800, 70);
    });

    toolbar.querySelector('[data-action="top"]').addEventListener("click", () => {
      if (!graph) return;
      graph.cameraPosition({ x: 0, y: 1150, z: 0 }, { x: 0, y: 0, z: 0 }, 900);
    });

    function zoomBy(factor) {
      if (!graph) return;
      const position = graph.camera().position;
      graph.cameraPosition(
        {
          x: position.x * factor,
          y: position.y * factor,
          z: position.z * factor,
        },
        { x: 0, y: 0, z: 0 },
        350
      );
    }

    toolbar.querySelector('[data-action="zoom-in"]').addEventListener("click", () => zoomBy(0.78));
    toolbar.querySelector('[data-action="zoom-out"]').addEventListener("click", () => zoomBy(1.28));

    toolbar.querySelector('[data-action="labels"]').addEventListener("click", (event) => {
      state.showLabels = !state.showLabels;
      event.currentTarget.classList.toggle("active", state.showLabels);
      updateLabels();
    });

    filters.querySelectorAll("[data-group]").forEach((button) => {
      button.addEventListener("click", () => {
        const id = button.dataset.group;
        if (state.groups.has(id)) state.groups.delete(id);
        else state.groups.add(id);
        button.classList.toggle("on", state.groups.has(id));
        button.classList.toggle("off", !state.groups.has(id));
        applyVisibility();
        labelEntries.forEach(({ node, label }) => {
          if (!visibleNode(node)) label.style.opacity = "0";
        });
      });
    });

    buildGraph();

    let resizeTimer = null;
    const resizeObserver = new ResizeObserver(() => {
      if (!graph) return;
      const width = root.clientWidth;
      const height = root.clientHeight;
      if (!width || !height) return;
      graph.width(width).height(height);
      updateLabels();
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => {
        if (graph && state.layout === "timeline") graph.zoomToFit(600, 70);
      }, 240);
    });
    resizeObserver.observe(root);

    let frame = 0;
    function tick() {
      if (frame++ % 2 === 0) updateLabels();
      if (container.isConnected) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);

    container.__wl3dCleanup = () => {
      clearTimeout(resizeTimer);
      resizeObserver.disconnect();
      if (graph) {
        if (typeof graph.pauseAnimation === "function") graph.pauseAnimation();
        if (typeof graph._destructor === "function") graph._destructor();
        graph = null;
      }
      container.innerHTML = "";
    };

    return {
      focus(id) {
        const node = byId.get(String(id));
        if (node) {
          selectNode(node.__id);
          focusNode(node);
        }
      },
      select(id) {
        selectNode(id == null ? null : String(id));
      },
      fit() {
        if (graph) graph.zoomToFit(800, 70);
      },
      graph: () => graph,
    };
  }

  window.WellLoop3D = { render };
})();
