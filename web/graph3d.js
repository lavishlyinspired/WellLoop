(function () {
  "use strict";

  const COLORS = {
    Person: "#5c67ef",
    Day: "#b7a3f0",
    SleepSession: "#8fb6f5",
    HabitEvent: "#f6a97e",
    MoodEntry: "#f28bb8",
    ActivitySession: "#67c9d6",
    CheckIn: "#6fd3ad",
    Confounder: "#ef8fa0",
    CoverageWindow: "#b6aecc",
    Experiment: "#6656c9",
    ExperimentPhase: "#9a8fd6",
    ExperimentResult: "#8a78ed",
    EvidenceWindow: "#5cc4b0",
    Insight: "#e2779f",
    Hypothesis: "#e5b84a",
    AnalysisPlan: "#a99fc9",
  };

  const NODE_SIZE = {
    Person: 30,
    Experiment: 22,
    ExperimentPhase: 14,
    AnalysisPlan: 12,
    ExperimentResult: 20,
    EvidenceWindow: 16,
    Insight: 18,
    Hypothesis: 16,
    Day: 12,
    SleepSession: 9,
    MoodEntry: 9,
    HabitEvent: 7,
    ActivitySession: 8,
    CheckIn: 6,
    Confounder: 14,
    CoverageWindow: 5,
  };

  const LINK_STYLE = {
    NEXT_DAY: { color: "#8fb6f5", width: 1.4, opacity: 0.55, particles: 1 },
    HAS_DAY: { color: "#b7a4f0", width: 0.35, opacity: 0.1, particles: 0 },
    HAS_SLEEP: { color: "#8fb6f5", width: 1.0, opacity: 0.45, particles: 0 },
    HAS_HABIT: { color: "#f6a97e", width: 1.0, opacity: 0.45, particles: 0 },
    HAS_MOOD: { color: "#f28bb8", width: 1.0, opacity: 0.45, particles: 0 },
    HAS_ACTIVITY: { color: "#67c9d6", width: 0.9, opacity: 0.4, particles: 0 },
    FOR_DAY: { color: "#6fd3ad", width: 0.6, opacity: 0.18, particles: 0 },
    FOR_EXPERIMENT: { color: "#6fd3ad", width: 0.6, opacity: 0.18, particles: 0 },
    OCCURS_ON: { color: "#ef8fa0", width: 0.9, opacity: 0.38, particles: 0 },
    AFFECTS: { color: "#ef8fa0", width: 0.9, opacity: 0.38, particles: 0 },
    COVERS: { color: "#b6aecc", width: 0.7, opacity: 0.3, particles: 0 },
    CONTAINS: { color: "#a8e0cf", width: 0.7, opacity: 0.16, particles: 0 },
    DERIVED_FROM: { color: "#8a78ed", width: 1.5, opacity: 0.75, particles: 1 },
    SUPPORTED_BY: { color: "#8a78ed", width: 1.5, opacity: 0.75, particles: 1 },
    GENERATED_FROM: { color: "#e5b84a", width: 1.1, opacity: 0.55, particles: 0 },
    HAS_PHASE: { color: "#9a8fd6", width: 1.2, opacity: 0.6, particles: 0 },
    INCLUDES_DAY: { color: "#c9bfe4", width: 0.5, opacity: 0.16, particles: 0 },
    HAS_RESULT: { color: "#8a78ed", width: 1.2, opacity: 0.62, particles: 0 },
    TESTS: { color: "#e5b84a", width: 1.2, opacity: 0.62, particles: 0 },
    HAS_ANALYSIS_PLAN: { color: "#9a8fd6", width: 0.7, opacity: 0.32, particles: 0 },
    EVALUATES: { color: "#9a8fd6", width: 0.8, opacity: 0.36, particles: 0 },
    HAS_INSIGHT: { color: "#e2779f", width: 0.9, opacity: 0.42, particles: 0 },
    HAS_EXPERIMENT: { color: "#6656c9", width: 0.8, opacity: 0.3, particles: 0 },
    HAS_HYPOTHESIS: { color: "#e5b84a", width: 0.8, opacity: 0.3, particles: 0 },
    RELATES_TO: { color: "#5cc4b0", width: 1.2, opacity: 0.55, particles: 0 },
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
  .wl3d-root { position:absolute; inset:0; overflow:hidden;
    background:
      radial-gradient(1100px 680px at 16% 6%, rgba(138,120,237,.10), transparent 58%),
      radial-gradient(900px 600px at 90% 16%, rgba(124,201,184,.10), transparent 60%),
      radial-gradient(760px 520px at 52% 112%, rgba(243,180,208,.12), transparent 60%);
    color:#302d3a;
    font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
  .wl3d-root::before { content:""; position:absolute; inset:0; pointer-events:none;
    background-image: radial-gradient(rgba(138,120,237,.16) 1px, transparent 1px);
    background-size: 36px 36px; opacity:.35;
    mask-image: radial-gradient(circle at 55% 45%, black, transparent 82%); }
  .wl3d-canvas { position:absolute; inset:0; }
  .wl3d-canvas canvas { display:block; }
  .wl3d-toolbar, .wl3d-filters, .wl3d-legend, .wl3d-stats, .wl3d-hint, .wl3d-inspector {
    position:absolute; z-index:5; }
  .wl3d-toolbar { top:16px; left:16px; display:flex; gap:6px; align-items:center;
    padding:7px; border-radius:14px;
    background:rgba(255,253,253,.9); border:1px solid #ece6f1;
    backdrop-filter: blur(14px);
    box-shadow: 0 12px 34px rgba(68,54,100,.10); }
  .wl3d-toolbar button { appearance:none; border:0; background:transparent; color:#6a6478;
    font:600 12.5px/1 Inter, ui-sans-serif, system-ui, sans-serif; letter-spacing:.01em;
    padding:9px 11px; border-radius:9px; cursor:pointer; transition: all .16s ease; }
  .wl3d-toolbar button:hover { color:#302d3a; background:#f2edfa; }
  .wl3d-toolbar button.active { color:#fff; background:linear-gradient(120deg,#7668dc,#5d69ee);
    box-shadow: 0 6px 16px rgba(102,86,201,.32); }
  .wl3d-toolbar .sep { width:1px; height:20px; background:#ece6f1; margin:0 3px; }
  .wl3d-filters { top:70px; left:16px; display:flex; flex-wrap:wrap; gap:7px;
    max-width:min(560px, calc(100% - 32px)); }
  .wl3d-chip { appearance:none; cursor:pointer; border:1px solid #e7e0f0;
    background:rgba(255,253,253,.86); color:#7a748a;
    font:600 12px/1 Inter, ui-sans-serif, system-ui, sans-serif;
    padding:8px 12px; border-radius:999px; backdrop-filter: blur(10px);
    transition: all .16s ease; box-shadow: 0 4px 14px rgba(68,54,100,.05); }
  .wl3d-chip:hover { color:#302d3a; border-color:#d8ccf0; }
  .wl3d-chip.on { color:#5a4bb0; border-color:#cfc0f2; background:#eee8ff; }
  .wl3d-chip.off { opacity:.42; }
  .wl3d-stats { top:18px; left:50%; transform:translateX(-50%); display:flex; align-items:center; gap:9px;
    padding:9px 15px; border-radius:999px; background:rgba(255,253,253,.86);
    border:1px solid #ece6f1; backdrop-filter: blur(14px);
    box-shadow: 0 10px 26px rgba(68,54,100,.08);
    font:600 12px/1 Inter, ui-sans-serif, system-ui, sans-serif; color:#898493;
    letter-spacing:.02em; white-space:nowrap; }
  .wl3d-stats b { color:#302d3a; font-weight:700; }
  .wl3d-stats em { font-style:normal; color:#6859b5; text-transform:uppercase; letter-spacing:.09em; font-size:11px; }
  .wl3d-stats .wl3d-source { color:#a49db1; font-weight:500; }
  .wl3d-legend { left:16px; bottom:16px; display:flex; flex-wrap:wrap; gap:8px 14px;
    max-width:min(640px, calc(100% - 32px));
    padding:12px 14px; border-radius:14px; background:rgba(255,253,253,.86);
    border:1px solid #ece6f1; backdrop-filter: blur(14px);
    box-shadow: 0 10px 26px rgba(68,54,100,.07);
    font-size:12px; color:#5f596e; }
  .wl3d-legend span { display:inline-flex; align-items:center; gap:7px; white-space:nowrap; }
  .wl3d-legend i { width:11px; height:11px; border-radius:50%; display:inline-block;
    box-shadow: 0 2px 7px currentColor; }
  .wl3d-hint { left:50%; bottom:18px; transform:translateX(-50%); font-size:12px; color:#8a8398;
    letter-spacing:.01em; background:rgba(255,253,253,.82); padding:8px 14px; border-radius:999px;
    border:1px solid #ece6f1; backdrop-filter: blur(10px);
    box-shadow: 0 8px 20px rgba(68,54,100,.06); white-space:nowrap; }
  .wl3d-label { position:absolute; left:0; top:0; z-index:3; pointer-events:none;
    padding:4px 9px; border-radius:8px; background:rgba(255,253,253,.94);
    border:1px solid #e7e0f0; color:#4a4458;
    font:600 12.5px/1.2 Inter, ui-sans-serif, system-ui, sans-serif; letter-spacing:.01em;
    white-space:nowrap; transform:translate(-50%,-160%); transition:opacity .2s ease;
    backdrop-filter: blur(6px); box-shadow: 0 4px 14px rgba(68,54,100,.10); }
  .wl3d-label.meta { color:#4a3f86; border-color:#cdbdf2; background:rgba(240,235,255,.96);
    box-shadow: 0 5px 16px rgba(102,86,201,.18); }
  .wl3d-label.dim { opacity:.16; }
  .wl3d-inspector { left:16px; top:128px; width:340px; max-height:calc(100% - 250px); overflow:auto;
    padding:18px; border-radius:18px; background:rgba(255,253,253,.96);
    border:1px solid #ece6f1; backdrop-filter: blur(18px);
    box-shadow: 0 22px 60px rgba(68,54,100,.16); }
  .wl3d-inspector[hidden] { display:none; }
  .wl3d-inspector h3 { margin:3px 0 5px; font:500 20px/1.2 Georgia, "Times New Roman", serif; color:#302d3a; letter-spacing:-.01em; }
  .wl3d-inspector code { display:inline-block; font-size:11.5px; color:#5a4bb0; background:#eee8ff;
    border:1px solid #dcd0f7; padding:3px 7px; border-radius:6px; word-break:break-all; }
  .wl3d-eyebrow { font-size:10px; font-weight:800; letter-spacing:.16em; text-transform:uppercase; color:#8274c5; }
  .wl3d-close { position:absolute; top:12px; right:12px; appearance:none; border:1px solid #e7e0f0;
    background:#f6f2fb; color:#8a8398; width:28px; height:28px; border-radius:9px;
    cursor:pointer; font-size:17px; line-height:1; }
  .wl3d-close:hover { color:#302d3a; background:#ece6f1; }
  .wl3d-props { display:grid; grid-template-columns:1fr; gap:7px; margin:14px 0 4px; }
  .wl3d-prop { display:grid; grid-template-columns:104px 1fr; gap:10px; font-size:12.5px; line-height:1.4; }
  .wl3d-prop dt { color:#9a93a8; }
  .wl3d-prop dd { margin:0; color:#453f52; word-break:break-word; }
  .wl3d-section-title { margin:16px 0 8px; font-size:10px; font-weight:800; letter-spacing:.16em;
    text-transform:uppercase; color:#8274c5; }
  .wl3d-rels { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:6px; }
  .wl3d-rels button { appearance:none; width:100%; text-align:left; cursor:pointer;
    border:1px solid #ece6f1; background:#faf8fe;
    color:#5f596e; border-radius:9px; padding:8px 10px; font:500 12px/1.4 Inter, ui-sans-serif, system-ui, sans-serif; }
  .wl3d-rels button:hover { border-color:#cfc0f2; background:#f1ecfd; color:#453f52; }
  .wl3d-rels .dir { color:#a49db1; margin-right:5px; }
  .wl3d-rels .type { color:#6859b5; font-weight:700; }
  .wl3d-rels .who { color:#8a8398; }
  .wl3d-focus { margin-top:14px; width:100%; appearance:none; cursor:pointer;
    border:1px solid #cfc0f2; background:linear-gradient(120deg,#7668dc,#5d69ee); color:#fff;
    border-radius:10px; padding:10px; font:700 12.5px/1 Inter, ui-sans-serif, system-ui, sans-serif;
    box-shadow: 0 8px 20px rgba(102,86,201,.28); }
  .wl3d-focus:hover { filter:brightness(1.05); }
  @media (max-width: 820px) {
    .wl3d-filters { max-width:calc(100% - 32px); }
    .wl3d-inspector { left:16px; right:16px; width:auto; top:auto; bottom:78px; max-height:46%; }
    .wl3d-legend, .wl3d-stats { display:none; }
    .wl3d-hint { display:none; }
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
    const x = hasDay ? (node.dayIndex - context.center) * 20 : 0;
    const phase = node.phase || props.phase;
    const z = phaseZ(phase);

    if (META_LABELS.has(label)) {
      const baseY = 540;
      const baseZ = -300;
      if (label === "Person") return { x: -520, y: 650, z: baseZ };
      if (label === "Experiment") return { x: -360, y: baseY, z: baseZ };
      if (label === "AnalysisPlan") return { x: -470, y: baseY, z: baseZ - 90 };
      if (label === "ExperimentPhase") {
        const isIntervention = props.type === "intervention";
        return {
          x: -235,
          y: isIntervention ? 640 : 450,
          z: baseZ + (isIntervention ? 110 : -110),
        };
      }
      if (label === "ExperimentResult") return { x: -80, y: baseY, z: baseZ };
      if (label === "EvidenceWindow") return { x: 90, y: baseY + 60, z: baseZ };
      if (label === "Insight") return { x: 245, y: baseY, z: baseZ };
      if (label === "Hypothesis") return { x: 390, y: baseY, z: baseZ };
    }

    if (label === "Day") return { x, y: 0, z };
    if (label === "SleepSession") {
      return { x, y: clamp((Number(props.onsetMin) - 80) * 2.0, -260, 260), z: z + 50 };
    }
    if (label === "MoodEntry") {
      return { x, y: (Number(props.energy) - 5) * 46, z: z + 50 };
    }
    if (label === "HabitEvent") {
      return { x, y: props.type === "afternoon_caffeine" ? 230 : 180, z: z + 70 };
    }
    if (label === "CheckIn") return { x, y: -150, z: z + 70 };
    if (label === "Confounder") return { x, y: 290, z: z + 95 };
    if (label === "CoverageWindow") return { x, y: -230, z: z + 35 };
    if (label === "ActivitySession") return { x, y: 180, z: z + 60 };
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
    return `<div style="max-width:280px;font:12px/1.55 Inter,ui-sans-serif,system-ui,sans-serif">
      ${rows
        .map(
          ([key, value]) =>
            `<div><span style="color:#9a93a8">${esc(key)}</span> <b style="color:#302d3a">${esc(value)}</b></div>`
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
      const base = COLORS[node.label] || "#b6aecc";
      if (!selected) return base;
      if (node.__id === selected) return "#5c67ef";
      if (neighborsOf(selected).has(node.__id)) return base;
      return "#ddd7e8";
    }

    function linkColor(link) {
      const style = LINK_STYLE[link.type] || { color: "#c9bfe4" };
      const selected = state.selectedId;
      if (!selected) return style.color;
      const source = typeof link.source === "object" ? String(link.source.id) : String(link.source);
      const target = typeof link.target === "object" ? String(link.target.id) : String(link.target);
      if (source === selected || target === selected) return "#7b6cdb";
      const near = neighborsOf(selected);
      if (near.has(source) && near.has(target)) return style.color;
      return "#e8e3f0";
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
        .nodeRelSize(11)
        .nodeOpacity(0.96)
        .nodeResolution(12)
        .nodeVal((node) => NODE_SIZE[node.label] || 5)
        .nodeColor(nodeColor)
        .nodeLabel(tooltip)
        .linkColor(linkColor)
        .linkWidth(linkWidth)
        .linkOpacity(linkOpacity)
        .linkCurvature((link) => (link.type === "NEXT_DAY" ? 0 : 0.07))
        .linkDirectionalParticles((link) => (LINK_STYLE[link.type]?.particles || 0))
        .linkDirectionalParticleWidth(1.6)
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
        y: 260,
        z: Math.max(900, context.span * 17),
      });
      setTimeout(() => graph && graph.zoomToFit(700, 90), 80);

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
            w: label.offsetWidth || 80,
            h: label.offsetHeight || 22,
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
        if (placed.some((other) => overlaps(box, other, 8))) {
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
        { x: position.x + 180, y: position.y + 140, z: position.z + 620 },
        position,
        900
      );
    }

    function updateLayoutButtons() {
      stats.querySelector("em").textContent = state.layout;
    }

    toolbar.querySelector('[data-action="reset"]').addEventListener("click", () => {
      if (graph) graph.zoomToFit(800, 80);
    });

    toolbar.querySelector('[data-action="top"]').addEventListener("click", () => {
      if (!graph) return;
      graph.cameraPosition({ x: 0, y: 1700, z: 0 }, { x: 0, y: 0, z: 0 }, 900);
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
        if (graph && state.layout === "timeline") graph.zoomToFit(600, 80);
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
        if (graph) graph.zoomToFit(800, 80);
      },
      graph: () => graph,
    };
  }

  window.WellLoop3D = { render };
})();
