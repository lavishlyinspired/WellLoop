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

  const HIGHLIGHT = {
    Person: "#5c67ef",
    Day: "#8a78ed",
    SleepSession: "#5b8def",
    HabitEvent: "#e8884f",
    MoodEntry: "#e05c96",
    ActivitySession: "#2fb3c4",
    CheckIn: "#3fae8a",
    Confounder: "#d95f75",
    CoverageWindow: "#8f86a8",
    Experiment: "#5a47c4",
    ExperimentPhase: "#7a6cc9",
    ExperimentResult: "#7a5fe0",
    EvidenceWindow: "#2fa58f",
    Insight: "#d95783",
    Hypothesis: "#c9a12f",
    AnalysisPlan: "#8f86a8",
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

  const GROUP_COLOR = {
    days: COLORS.Day,
    sleep: COLORS.SleepSession,
    habits: COLORS.HabitEvent,
    energy: COLORS.MoodEntry,
    checkins: COLORS.CheckIn,
    experiments: COLORS.Experiment,
    evidence: COLORS.EvidenceWindow,
    context: COLORS.Confounder,
  };

  const ICON = {
    fit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"/></svg>',
    top: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 4.5-8 4.5-8-4.5L12 3z"/><path d="M4 12.5l8 4.5 8-4.5M4 17l8 4.5 8-4.5"/></svg>',
    labels: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M4 6h10M4 12h7M4 18h10"/><path d="M16.5 9.5L19 17l2.5-7.5M17.4 14.4h3.2"/></svg>',
    plus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
    minus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 12h14"/></svg>',
    layers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/></svg>',
    chevron: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>',
    arrow: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h13M13 6l6 6-6 6"/></svg>',
    help: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.6 9.3a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1.1 1-1.1 1.7v.4"/><path d="M12 17.2h.01"/></svg>',
  };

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
    background-image: radial-gradient(rgba(138,120,237,.15) 1px, transparent 1px);
    background-size: 36px 36px; opacity:.34;
    mask-image: radial-gradient(circle at 55% 45%, black, transparent 82%); }
  .wl3d-canvas { position:absolute; inset:0; }
  .wl3d-canvas canvas { display:block; }

  /* one floating command bar */
  .wl3d-bar { position:absolute; top:14px; left:16px; right:16px; z-index:7;
    display:flex; align-items:center; justify-content:space-between; gap:12px; pointer-events:none; }
  .wl3d-brand { display:flex; align-items:center; gap:10px; padding:9px 14px; border-radius:14px;
    background:rgba(255,253,253,.9); border:1px solid #ece6f1; backdrop-filter: blur(14px);
    box-shadow: 0 12px 34px rgba(68,54,100,.10); pointer-events:auto; min-width:0; }
  .wl3d-live { width:9px; height:9px; border-radius:50%; background:#5cc4b0; flex:none;
    box-shadow: 0 0 0 4px rgba(92,196,176,.18); }
  .wl3d-brand b { font:600 13.5px/1 Inter,system-ui,sans-serif; color:#302d3a; letter-spacing:-.01em; }
  .wl3d-counts { font-size:11.5px; color:#898493; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .wl3d-actions { display:flex; align-items:center; gap:4px; padding:6px; border-radius:14px;
    background:rgba(255,253,253,.9); border:1px solid #ece6f1; backdrop-filter: blur(14px);
    box-shadow: 0 12px 34px rgba(68,54,100,.10); pointer-events:auto; }
  .wl3d-btn { appearance:none; width:34px; height:34px; display:grid; place-items:center;
    border:0; border-radius:9px; background:transparent; color:#6a6478; cursor:pointer;
    transition: background .16s ease, color .16s ease; }
  .wl3d-btn svg { width:16px; height:16px; }
  .wl3d-btn:hover { background:#f2edfa; color:#302d3a; }
  .wl3d-btn.active { color:#fff; background:linear-gradient(120deg,#7668dc,#5d69ee);
    box-shadow: 0 6px 16px rgba(102,86,201,.30); }
  .wl3d-btn.wide { width:auto; padding:0 12px; font:600 12px/1 Inter,system-ui,sans-serif; gap:6px; grid-auto-flow:column; }
  .wl3d-divider { width:1px; height:20px; background:#ece6f1; margin:0 3px; }

  /* collapsible layers dock */
  .wl3d-dock { position:absolute; z-index:7; top:78px; left:16px; width:214px; border-radius:16px;
    background:rgba(255,253,253,.9); border:1px solid #ece6f1; backdrop-filter: blur(16px);
    box-shadow: 0 14px 38px rgba(68,54,100,.12); overflow:hidden; pointer-events:auto; }
  .wl3d-dock-head { display:flex; align-items:center; justify-content:space-between; gap:8px;
    padding:11px 12px 9px; }
  .wl3d-dock-head span { font:800 9.5px/1 Inter,system-ui,sans-serif; letter-spacing:.16em;
    text-transform:uppercase; color:#8274c5; }
  .wl3d-dock-head button { appearance:none; border:0; background:none; color:#a49db1; cursor:pointer;
    width:22px; height:22px; border-radius:6px; display:grid; place-items:center; }
  .wl3d-dock-head button:hover { background:#f2edfa; color:#302d3a; }
  .wl3d-dock-head button svg { width:13px; height:13px; transition: transform .2s ease; }
  .wl3d-dock.collapsed .wl3d-dock-head button svg { transform: rotate(-90deg); }
  .wl3d-dock.collapsed .wl3d-dock-body,
  .wl3d-dock.collapsed .wl3d-dock-foot { display:none; }
  .wl3d-dock-body { padding:2px 8px 8px; display:flex; flex-direction:column; gap:1px; }
  .wl3d-layer { display:flex; align-items:center; gap:9px; border:0; background:none; padding:7px 8px;
    border-radius:9px; cursor:pointer; color:#4a4458; text-align:left; transition: background .14s ease, opacity .14s ease; }
  .wl3d-layer:hover { background:#f5f1fc; }
  .wl3d-layer.off { opacity:.38; }
  .wl3d-layer i { width:9px; height:9px; border-radius:50%; flex:none; box-shadow: 0 0 0 2px #fff; }
  .wl3d-layer span { flex:1; font:600 12px/1 Inter,system-ui,sans-serif; }
  .wl3d-layer b { font:600 11px/1 Inter,system-ui,sans-serif; color:#9a93a8; }
  .wl3d-dock-foot { padding:8px 12px 10px; border-top:1px solid #f0eaf7;
    font-size:10.5px; line-height:1.45; color:#a49db1; }

  /* labels */
  .wl3d-label { position:absolute; left:0; top:0; z-index:3; pointer-events:none;
    padding:4px 9px; border-radius:8px; background:rgba(255,253,253,.94);
    border:1px solid #e7e0f0; color:#4a4458;
    font:600 12.5px/1.2 Inter, ui-sans-serif, system-ui, sans-serif; letter-spacing:.01em;
    white-space:nowrap; transform:translate(-50%,-160%); transition:opacity .2s ease;
    backdrop-filter: blur(6px); box-shadow: 0 4px 14px rgba(68,54,100,.10); }
  .wl3d-label.meta { color:#4a3f86; border-color:#cdbdf2; background:rgba(240,235,255,.96);
    box-shadow: 0 5px 16px rgba(102,86,201,.18); }
  .wl3d-label.dim { opacity:.16; }

  /* native hover tooltip */
  .scene-tooltip { pointer-events:none; }
  .float-tooltip-kap {
    background: rgba(255,253,253,.98) !important;
    color: #302d3a !important;
    border: 1px solid #e7e0f0 !important;
    border-radius: 12px !important;
    padding: 8px 10px !important;
    max-width: 330px !important;
    box-shadow: 0 16px 40px rgba(68,54,100,.18) !important;
  }
  .float-tooltip-kap > div { background: transparent !important; color: #302d3a !important; }
  .scene-tooltip > div { background: transparent !important; color: #302d3a !important; }

  /* contextual node popover */
  .wl3d-pop { position:absolute; z-index:9; width:334px; max-height:min(66vh,540px); overflow:hidden;
    display:flex; flex-direction:column; background:rgba(255,253,253,.98);
    border:1px solid #e7e0f0; border-radius:18px; backdrop-filter: blur(18px);
    box-shadow: 0 26px 70px rgba(68,54,100,.24); }
  .wl3d-pop[hidden] { display:none; }
  .wl3d-pop-head { display:flex; align-items:flex-start; gap:10px; padding:15px 46px 10px 16px; }
  .wl3d-pop-dot { width:12px; height:12px; border-radius:50%; margin-top:5px; flex:none;
    box-shadow: 0 0 0 3px rgba(255,255,255,.9); }
  .wl3d-pop-kicker { font:800 9.5px/1 Inter,system-ui,sans-serif; letter-spacing:.16em;
    text-transform:uppercase; color:#8274c5; }
  .wl3d-pop-title { margin:4px 0 0; font:500 19px/1.2 Georgia,"Times New Roman",serif;
    color:#302d3a; letter-spacing:-.01em; }
  .wl3d-pop-sub { margin:3px 0 0; font-size:11.5px; line-height:1.4; color:#898493; }
  .wl3d-pop-close { position:absolute; top:11px; right:11px; appearance:none; border:1px solid #e7e0f0;
    background:#f6f2fb; color:#8a8398; width:28px; height:28px; border-radius:9px;
    cursor:pointer; font-size:17px; line-height:1; display:grid; place-items:center; }
  .wl3d-pop-close:hover { color:#302d3a; background:#ece6f1; }
  .wl3d-pop-scroll { overflow:auto; min-height:0; }
  .wl3d-pop-stats { display:grid; grid-template-columns:1fr 1fr; gap:8px; padding:2px 16px 12px; }
  .wl3d-stat { background:#faf8fe; border:1px solid #f0eaf7; border-radius:11px; padding:8px 10px; }
  .wl3d-stat span { display:block; font-size:10px; letter-spacing:.04em; text-transform:uppercase; color:#a49db1; }
  .wl3d-stat b { display:block; margin-top:3px; font:600 15px/1.1 Georgia,serif; color:#302d3a; }
  .wl3d-pop-section { padding:0 16px 10px; }
  .wl3d-pop-section h4 { margin:6px 0 7px; font:800 9.5px/1 Inter,system-ui,sans-serif;
    letter-spacing:.16em; text-transform:uppercase; color:#8274c5; }
  .wl3d-pop-note { margin:0 0 8px; font-size:12px; line-height:1.5; color:#5f596e; }
  .wl3d-pop-row { display:flex; justify-content:space-between; gap:12px; padding:5px 0;
    border-bottom:1px solid #f4f0f9; font-size:12px; color:#5f596e; }
  .wl3d-pop-row:last-child { border-bottom:0; }
  .wl3d-pop-row span { color:#9a93a8; }
  .wl3d-pop-row b { font-weight:600; color:#453f52; text-align:right; word-break:break-word; }
  .wl3d-pop-rels { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:5px; }
  .wl3d-pop-rels button { appearance:none; width:100%; text-align:left; cursor:pointer;
    border:1px solid #ece6f1; background:#faf8fe; color:#5f596e; border-radius:9px;
    padding:7px 9px; font:500 11.5px/1.4 Inter,system-ui,sans-serif; }
  .wl3d-pop-rels button:hover { border-color:#cfc0f2; background:#f1ecfd; color:#453f52; }
  .wl3d-pop-rels .dir { color:#a49db1; margin-right:5px; }
  .wl3d-pop-rels .type { color:#6859b5; font-weight:700; }
  .wl3d-pop-rels .who { color:#8a8398; }
  .wl3d-pop-actions { display:flex; gap:8px; padding:11px 16px 14px; border-top:1px solid #f0eaf7;
    background:rgba(255,253,253,.98); flex-wrap:wrap; }
  .wl3d-pop-actions button { appearance:none; cursor:pointer; flex:1; border-radius:10px;
    padding:9px 10px; font:700 12px/1 Inter,system-ui,sans-serif; border:1px solid #e7e0f0;
    background:#f6f2fb; color:#5f596e; }
  .wl3d-pop-actions button:hover { background:#ece6f1; color:#302d3a; }
  .wl3d-pop-actions .primary { border-color:#cfc0f2; color:#fff;
    background:linear-gradient(120deg,#7668dc,#5d69ee); box-shadow: 0 8px 20px rgba(102,86,201,.26); }

  .wl3d-hint { position:absolute; left:50%; bottom:16px; transform:translateX(-50%); z-index:8;
    padding:8px 14px; border-radius:999px; background:rgba(48,45,58,.86); color:#fff;
    font:600 11.5px/1 Inter,system-ui,sans-serif; box-shadow:0 10px 26px rgba(39,32,58,.22);
    pointer-events:none; transition:opacity .6s ease; white-space:nowrap; }
  .wl3d-hint.fade { opacity:0; }

  @media (max-width: 820px) {
    .wl3d-bar { top:10px; left:10px; right:10px; }
    .wl3d-brand { display:none; }
    .wl3d-actions { width:100%; justify-content:space-between; padding:5px; }
    .wl3d-actions [data-action="fit"],
    .wl3d-actions [data-action="top"] { display:none; }
    .wl3d-divider { display:none; }
    .wl3d-btn { width:34px; height:34px; }
    .wl3d-btn.wide { padding:0 10px; }
    .wl3d-dock { top:62px; left:10px; width:190px; }
    .wl3d-pop { width:min(92vw, 340px); }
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
    const sway = hasDay ? Math.sin(node.dayIndex / 9) * 38 : 0;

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

    if (label === "Day") return { x, y: 0, z: z + sway };
    if (label === "SleepSession") {
      return { x, y: clamp((Number(props.onsetMin) - 80) * 2.0, -260, 260), z: z + 50 + sway };
    }
    if (label === "MoodEntry") {
      return { x, y: (Number(props.energy) - 5) * 46, z: z + 50 + sway };
    }
    if (label === "HabitEvent") {
      return { x, y: props.type === "afternoon_caffeine" ? 230 : 180, z: z + 70 + sway };
    }
    if (label === "CheckIn") return { x, y: -150, z: z + 70 + sway };
    if (label === "Confounder") return { x, y: 290, z: z + 95 + sway };
    if (label === "CoverageWindow") return { x, y: -230, z: z + 35 + sway };
    if (label === "ActivitySession") return { x, y: 180, z: z + 60 + sway };
    return { x, y: 0, z };
  }

  function nodeText(node) {
    const props = node.props || {};
    const label = node.label;
    if (label === "Person") return "You";
    if (label === "Experiment") return props.name || "Experiment";
    if (label === "ExperimentPhase") return props.type || "phase";
    if (label === "ExperimentResult") return `result · ${props.status || "stored"}`;
    if (label === "EvidenceWindow") return `${props.kind || "window"}${props.phase ? ` · ${props.phase}` : ""}`;
    if (label === "Insight") return `insight · ${props.claimType || "claim"}`;
    if (label === "Hypothesis") return `hypothesis · ${props.status || "backlog"}`;
    if (label === "Confounder") return props.name || "confounder";
    if (label === "Day") return props.date ? props.date.slice(5) : "day";
    if (label === "SleepSession") return props.onsetTime ? `sleep · ${props.onsetTime}` : "sleep";
    if (label === "MoodEntry") return props.energy != null ? `energy ${props.energy}` : "mood";
    if (label === "HabitEvent") return props.label || props.type || "habit";
    if (label === "ActivitySession") return props.type ? `${props.type} session` : "activity";
    if (label === "CheckIn") return props.status || "check-in";
    if (label === "CoverageWindow") return `${props.metric || "metric"} · ${String(props.state || "").replaceAll("_", " ")}`;
    if (label === "AnalysisPlan") return "analysis plan";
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
      highlightIds: null,
      showLabels: true,
    };

    const root = document.createElement("div");
    root.className = "wl3d-root";
    const canvasHost = document.createElement("div");
    canvasHost.className = "wl3d-canvas";
    root.appendChild(canvasHost);

    const bar = document.createElement("div");
    bar.className = "wl3d-bar";
    const relateVersion = options?.relate ? `Relate ${esc(options.relate)}` : "Relate";
    bar.innerHTML = `
      <div class="wl3d-brand">
        <span class="wl3d-live"></span>
        <b>Wellness graph</b>
        <span class="wl3d-counts">${nodes.length} nodes · ${links.length} links · ${relateVersion}</span>
      </div>
      <div class="wl3d-actions">
        <button type="button" class="wl3d-btn" data-action="help" title="How to explore">${ICON.help}</button>
        <button type="button" class="wl3d-btn" data-action="layers" title="Show layers">${ICON.layers}</button>
        <span class="wl3d-divider"></span>
        <button type="button" class="wl3d-btn" data-action="fit" title="Fit the whole graph">${ICON.fit}</button>
        <button type="button" class="wl3d-btn" data-action="top" title="Look from above">${ICON.top}</button>
        <button type="button" class="wl3d-btn active" data-action="labels" title="Toggle labels">${ICON.labels}</button>
        <span class="wl3d-divider"></span>
        <button type="button" class="wl3d-btn" data-action="zoom-in" title="Zoom in">${ICON.plus}</button>
        <button type="button" class="wl3d-btn" data-action="zoom-out" title="Zoom out">${ICON.minus}</button>
        <span class="wl3d-divider"></span>
        <button type="button" class="wl3d-btn wide" data-action="relate" title="Open the Relate console">Relate ${ICON.arrow}</button>
      </div>`;
    root.appendChild(bar);
    if (typeof options?.onAction !== "function") {
      ["help", "relate"].forEach((action) => {
        const button = bar.querySelector(`[data-action="${action}"]`);
        if (button) button.style.display = "none";
      });
    }

    const groupCounts = {};
    nodes.forEach((node) => {
      const id = groupFor(node.label);
      groupCounts[id] = (groupCounts[id] || 0) + 1;
    });
    const dock = document.createElement("div");
    dock.className = "wl3d-dock";
    dock.innerHTML = `
      <div class="wl3d-dock-head">
        <span>Layers</span>
        <button type="button" data-dock-toggle title="Collapse layers">${ICON.chevron}</button>
      </div>
      <div class="wl3d-dock-body">
        ${GROUPS.map(
          (group) =>
            `<button type="button" class="wl3d-layer on" data-group="${group.id}"><i style="background:${
              GROUP_COLOR[group.id] || "#b6aecc"
            }"></i><span>${group.label}</span><b>${groupCounts[group.id] || 0}</b></button>`
        ).join("")}
      </div>
      <div class="wl3d-dock-foot">Drag to orbit · scroll to zoom · click a node for detail</div>`;
    root.appendChild(dock);

    const labelLayer = document.createElement("div");
    labelLayer.style.cssText = "position:absolute;inset:0;pointer-events:none;z-index:3;";
    root.appendChild(labelLayer);

    const popover = document.createElement("aside");
    popover.className = "wl3d-pop";
    popover.hidden = true;
    root.appendChild(popover);

    container.appendChild(root);

    const hint = document.createElement("div");
    hint.className = "wl3d-hint";
    hint.textContent = "Click any node for details · drag to orbit · scroll to zoom";
    root.appendChild(hint);
    setTimeout(() => hint.classList.add("fade"), 7000);
    setTimeout(() => hint.remove(), 7800);

    let graph = null;
    let labelEntries = [];

    function nodeColor(node) {
      const base = COLORS[node.label] || "#b6aecc";
      const highlight = state.highlightIds;
      if (highlight && highlight.size) {
        if (node.__id === state.selectedId) return "#5c67ef";
        if (highlight.has(node.__id)) return HIGHLIGHT[node.label] || base;
        return "#d4cde1";
      }
      const selected = state.selectedId;
      if (!selected) return base;
      if (node.__id === selected) return "#5c67ef";
      if (neighborsOf(selected).has(node.__id)) return base;
      return "#cfc8dd";
    }

    function linkColor(link) {
      const style = LINK_STYLE[link.type] || { color: "#c9bfe4" };
      const source = typeof link.source === "object" ? String(link.source.id) : String(link.source);
      const target = typeof link.target === "object" ? String(link.target.id) : String(link.target);
      const highlight = state.highlightIds;
      if (highlight && highlight.size) {
        return highlight.has(source) && highlight.has(target) ? "#7b6cdb" : "#e8e3f0";
      }
      const selected = state.selectedId;
      if (!selected) return style.color;
      if (source === selected || target === selected) return "#7b6cdb";
      const near = neighborsOf(selected);
      if (near.has(source) && near.has(target)) return style.color;
      return "#e8e3f0";
    }

    function linkOpacity(link) {
      const style = LINK_STYLE[link.type] || { opacity: 0.25 };
      const source = typeof link.source === "object" ? String(link.source.id) : String(link.source);
      const target = typeof link.target === "object" ? String(link.target.id) : String(link.target);
      const highlight = state.highlightIds;
      if (highlight && highlight.size) {
        return highlight.has(source) && highlight.has(target) ? 0.92 : 0.04;
      }
      const selected = state.selectedId;
      if (!selected) return style.opacity;
      if (source === selected || target === selected) return 0.95;
      const near = neighborsOf(selected);
      if (near.has(source) && near.has(target)) return style.opacity;
      return 0.08;
    }

    function linkWidth(link) {
      const style = LINK_STYLE[link.type] || { width: 0.4 };
      const source = typeof link.source === "object" ? String(link.source.id) : String(link.source);
      const target = typeof link.target === "object" ? String(link.target.id) : String(link.target);
      const highlight = state.highlightIds;
      if (highlight && highlight.size) {
        return highlight.has(source) && highlight.has(target) ? Math.max(1.6, style.width + 0.8) : style.width;
      }
      const selected = state.selectedId;
      if (!selected) return style.width;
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
        .onBackgroundClick(() => {
          selectNode(null);
          clearHighlightInternal();
        })
        .onEngineStop(() => updateLabels());

      graph.cooldownTicks(0).warmupTicks(0);
      graph.graphData({ nodes: decorated, links });

      graph.cameraPosition({
        x: 0,
        y: 260,
        z: Math.max(900, context.span * 17),
      });

      applyVisibility();
      buildLabels(decorated);

      const fitNow = (duration) => {
        if (!graph) return;
        const w = root.clientWidth || window.innerWidth;
        const h = root.clientHeight || window.innerHeight;
        if (w && h) graph.width(w).height(h);
        graph.zoomToFit(duration, 90);
      };
      requestAnimationFrame(() => fitNow(600));
      setTimeout(() => fitNow(400), 700);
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
        let visible = state.showLabels && visibleNode(node);
        if (visible && state.highlightIds && state.highlightIds.size) {
          visible = state.highlightIds.has(node.__id);
        } else if (visible && state.selectedId) {
          visible = neighborsOf(state.selectedId).has(node.__id);
        }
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
      refreshColors();
      if (state.selectedId) {
        const node = byId.get(state.selectedId);
        renderPopover(node);
        popover.hidden = false;
        placePopover(node);
        requestAnimationFrame(() => {
          if (state.selectedId === node.__id) placePopover(node);
        });
      } else {
        popover.hidden = true;
      }
      updateLabels();
    }

    function refreshColors() {
      if (!graph) return;
      graph.nodeColor(nodeColor);
      graph.linkColor(linkColor);
      graph.linkOpacity(linkOpacity);
      graph.linkWidth(linkWidth);
    }

    function clearHighlightInternal() {
      state.highlightIds = null;
      refreshColors();
      updateLabels();
    }

    const fmt = (value, digits = 0) =>
      value == null || Number.isNaN(Number(value))
        ? null
        : Number(value).toFixed(digits).replace(/\.0+$/, "");

    function popoverStats(node) {
      const p = node.props || {};
      const rows = [];
      const add = (label, value) => {
        if (value != null && value !== "") rows.push([label, String(value)]);
      };
      switch (node.label) {
        case "Experiment":
          add("Status", p.status);
          add("Window", p.startDate && p.endDate ? `${p.startDate} → ${p.endDate}` : null);
          add("Primary outcome", p.primaryOutcome);
          add("Secondary", p.secondaryOutcome);
          break;
        case "ExperimentResult":
          add("Onset change", p.deltaOnsetMin != null ? `${p.deltaOnsetMin > 0 ? "+" : ""}${fmt(p.deltaOnsetMin)} min` : null);
          add("95% CI", p.ciLow != null ? `${fmt(p.ciLow)} … ${fmt(p.ciHigh)} min` : null);
          add("Energy change", p.deltaEnergy != null ? `${p.deltaEnergy > 0 ? "+" : ""}${fmt(p.deltaEnergy, 1)}` : null);
          add("Adherence", p.adherenceRate != null ? `${Math.round(p.adherenceRate * 100)}%` : null);
          break;
        case "Insight":
          add("Claim", p.claimType);
          add("Status", p.status);
          break;
        case "EvidenceWindow":
          add("Kind", p.kind);
          add("Phase", p.phase);
          add("Sample", p.sampleSize != null ? `n=${p.sampleSize}` : null);
          add("Missing", p.missing != null ? p.missing : p.missingDays);
          add("Window", p.startDate && p.endDate ? `${p.startDate} → ${p.endDate}` : null);
          break;
        case "Day":
          add("Date", p.date);
          add("Weekday", p.weekday);
          add("Phase", p.phase || "—");
          break;
        case "SleepSession":
          add("Onset", p.onsetTime);
          add("Duration", p.durationMin != null ? `${Math.floor(p.durationMin / 60)}h ${p.durationMin % 60}m` : null);
          add("Quality", p.quality != null ? `${p.quality}/5` : null);
          break;
        case "MoodEntry":
          add("Energy", p.energy != null ? `${fmt(p.energy, 1)}/10` : null);
          add("Mood", p.mood != null ? `${fmt(p.mood, 1)}/10` : null);
          add("Stress", p.stress != null ? `${fmt(p.stress, 1)}/10` : null);
          break;
        case "HabitEvent":
          add("Habit", p.label || p.type);
          add("Time", p.time);
          add("Value", p.value);
          break;
        case "CheckIn":
          add("Status", p.status);
          add("Adherence", p.adherence == null ? null : p.adherence ? "yes" : "no");
          break;
        case "Hypothesis":
          add("Status", p.status);
          break;
        case "Confounder":
          add("Name", p.name);
          break;
        case "CoverageWindow":
          add("Metric", p.metric);
          add("State", p.state);
          break;
        case "Person":
          add("Name", p.displayName);
          add("Timezone", p.timezone);
          break;
        default:
          break;
      }
      return rows;
    }

    function popoverNote(node) {
      const p = node.props || {};
      if (node.label === "Insight" && p.summary) return p.summary;
      if (node.label === "ExperimentResult" && p.summary) return p.summary;
      if (node.label === "Hypothesis" && p.statement) return p.statement;
      if (node.label === "Experiment" && p.behaviour) return `Behaviour: ${p.behaviour}`;
      if (node.label === "HabitEvent" && p.notes) return p.notes;
      if (node.label === "CheckIn" && p.notes) return p.notes;
      if (node.label === "Confounder") return "A real-life event that can move sleep or energy. It is kept in the graph to explain outliers.";
      if (node.label === "CoverageWindow") return `A gap in the ${p.metric || ""} log, recorded as missing rather than scored as zero.`;
      if (node.label === "Person") return "The one person whose synthetic history fills this store.";
      return null;
    }

    function relationshipGroups(node) {
      const map = new Map();
      (adjacency.get(node.__id) || []).forEach((edge) => {
        const key = `${edge.direction}:${edge.type}`;
        if (!map.has(key)) map.set(key, { direction: edge.direction, type: edge.type, items: [] });
        map.get(key).items.push(edge.other);
      });
      return Array.from(map.values()).sort((a, b) => b.items.length - a.items.length);
    }

    function primaryAction(node) {
      const p = node.props || {};
      if (node.label === "Experiment") {
        return { label: "Open experiment", kind: "experiment", id: p.id || node.__id };
      }
      if (node.label === "ExperimentResult") {
        const exp = (adjacency.get(node.__id) || [])
          .map((edge) => byId.get(edge.other))
          .find((other) => other && other.label === "Experiment");
        if (exp) return { label: "Open experiment", kind: "experiment", id: exp.props.id || exp.__id };
      }
      if (["Insight", "EvidenceWindow", "Day"].includes(node.label)) {
        return { label: "Open evidence", kind: "evidence", id: p.id || node.__id };
      }
      if (node.label === "Hypothesis") {
        return { label: "Design experiment", kind: "experiment", id: null };
      }
      return null;
    }

    function renderPopover(node) {
      const p = node.props || {};
      const color = COLORS[node.label] || "#b6aecc";
      const stats = popoverStats(node).slice(0, 6);
      const note = popoverNote(node);
      const groups = relationshipGroups(node).slice(0, 7);
      const action = primaryAction(node);

      popover.innerHTML = `
        <div class="wl3d-pop-head">
          <span class="wl3d-pop-dot" style="background:${color}"></span>
          <div>
            <div class="wl3d-pop-kicker">${esc(node.label)}</div>
            <h3 class="wl3d-pop-title">${esc(nodeText(node))}</h3>
            <p class="wl3d-pop-sub">${esc(p.id || node.__id)}</p>
          </div>
        </div>
        <button type="button" class="wl3d-pop-close" aria-label="Close">×</button>
        <div class="wl3d-pop-scroll">
          ${
            stats.length
              ? `<div class="wl3d-pop-stats">${stats
                  .map(([key, value]) => `<div class="wl3d-stat"><span>${esc(key)}</span><b>${esc(value)}</b></div>`)
                  .join("")}</div>`
              : ""
          }
          ${note ? `<div class="wl3d-pop-section"><h4>Context</h4><p class="wl3d-pop-note">${esc(note)}</p></div>` : ""}
          ${
            groups.length
              ? `<div class="wl3d-pop-section"><h4>Relationships</h4><ul class="wl3d-pop-rels">${groups
                  .map((group) => {
                    const first = byId.get(group.items[0]);
                    if (!first) return "";
                    const who =
                      group.items.length === 1
                        ? `${first.label} · ${nodeText(first)}`
                        : `${group.items.length} × ${first.label}`;
                    return `<li><button type="button" data-focus="${esc(group.items[0])}">
                      <span class="dir">${group.direction === "out" ? "→" : "←"}</span>
                      <span class="type">${esc(group.type)}</span>
                      <span class="who">${esc(who)}</span>
                    </button></li>`;
                  })
                  .join("")}</ul></div>`
              : ""
          }
        </div>
        <div class="wl3d-pop-actions">
          ${action && typeof options?.onAction === "function" ? `<button type="button" class="primary" data-act="primary">${esc(action.label)}</button>` : ""}
          ${["Insight", "ExperimentResult"].includes(node.label) && typeof options?.onAction === "function" ? `<button type="button" data-act="path">Evidence path</button>` : ""}
          <button type="button" data-act="center">Center</button>
        </div>`;

      popover.querySelector(".wl3d-pop-close").addEventListener("click", () => selectNode(null));
      popover.querySelector('[data-act="center"]').addEventListener("click", () => focusNode(node));
      const primary = popover.querySelector('[data-act="primary"]');
      if (primary && action) {
        primary.addEventListener("click", () => {
          if (typeof options?.onAction === "function") options.onAction(action.kind, action.id);
          selectNode(null);
        });
      }
      const pathButton = popover.querySelector('[data-act="path"]');
      if (pathButton) {
        pathButton.addEventListener("click", () => {
          if (typeof options?.onAction === "function") options.onAction("evidence-path", p.id || node.__id);
          selectNode(null);
        });
      }
      popover.querySelectorAll("[data-focus]").forEach((button) => {
        button.addEventListener("click", () => {
          const target = byId.get(button.dataset.focus);
          if (target) {
            selectNode(target.__id);
            focusNode(target);
          }
        });
      });
    }

    let popSize = { w: 334, h: 340 };
    function placePopover(node) {
      if (!graph || popover.hidden || !node) return;
      const point = graph.graph2ScreenCoords(node.x, node.y, node.z);
      if (!point) return;
      popSize = { w: popover.offsetWidth || popSize.w, h: popover.offsetHeight || popSize.h };
      const rect = root.getBoundingClientRect();
      const w = popSize.w;
      const h = popSize.h;
      let left = point.x + 28;
      if (left + w > rect.width - 12) left = point.x - w - 28;
      left = clamp(left, 12, Math.max(12, rect.width - w - 12));
      let top = point.y - h * 0.35;
      top = clamp(top, 78, Math.max(78, rect.height - h - 14));
      popover.style.left = `${left}px`;
      popover.style.top = `${top}px`;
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

    bar.querySelector('[data-action="fit"]').addEventListener("click", () => {
      if (graph) graph.zoomToFit(800, 80);
      if (state.selectedId) selectNode(null);
      clearHighlightInternal();
    });

    bar.querySelector('[data-action="top"]').addEventListener("click", () => {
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

    bar.querySelector('[data-action="zoom-in"]').addEventListener("click", () => zoomBy(0.78));
    bar.querySelector('[data-action="zoom-out"]').addEventListener("click", () => zoomBy(1.28));

    bar.querySelector('[data-action="labels"]').addEventListener("click", (event) => {
      state.showLabels = !state.showLabels;
      event.currentTarget.classList.toggle("active", state.showLabels);
      updateLabels();
    });

    bar.querySelector('[data-action="relate"]').addEventListener("click", () => {
      if (typeof options?.onAction === "function") options.onAction("relate", null);
    });

    bar.querySelector('[data-action="help"]').addEventListener("click", () => {
      if (typeof options?.onAction === "function") options.onAction("help", null);
    });

    bar.querySelector('[data-action="layers"]').addEventListener("click", () => {
      dock.classList.toggle("collapsed");
    });

    dock.querySelector("[data-dock-toggle]").addEventListener("click", () => {
      dock.classList.toggle("collapsed");
    });

    dock.querySelectorAll("[data-group]").forEach((button) => {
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

    if (typeof window.matchMedia === "function" && window.matchMedia("(max-width: 820px)").matches) {
      dock.classList.add("collapsed");
    }

    const onKey = (event) => {
      if (event.key === "Escape" && state.selectedId) selectNode(null);
    };
    document.addEventListener("keydown", onKey);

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
      if (frame++ % 2 === 0) {
        updateLabels();
        if (state.selectedId) {
          const node = byId.get(state.selectedId);
          if (node) placePopover(node);
        }
      }
      if (container.isConnected) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);

    container.__wl3dCleanup = () => {
      clearTimeout(resizeTimer);
      resizeObserver.disconnect();
      document.removeEventListener("keydown", onKey);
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
      highlight(ids) {
        state.highlightIds = new Set(Array.from(ids || []).map(String));
        refreshColors();
        updateLabels();
      },
      clearHighlight() {
        clearHighlightInternal();
        updateLabels();
      },
      fit() {
        if (graph) graph.zoomToFit(800, 80);
      },
      graph: () => graph,
    };
  }

  window.WellLoop3D = { render };
})();
