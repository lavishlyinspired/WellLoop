(function () {
  "use strict";

  const COLORS = {
    Person: "#e2e8f0",
    Day: "#2dd4bf",
    SleepSession: "#818cf8",
    HabitEvent: "#f59e0b",
    MoodEntry: "#f472b6",
    ActivitySession: "#22d3ee",
    CheckIn: "#4ade80",
    Confounder: "#f87171",
    CoverageWindow: "#94a3b8",
    Experiment: "#f8fafc",
    ExperimentPhase: "#64748b",
    ExperimentResult: "#c084fc",
    EvidenceWindow: "#2dd4bf",
    Insight: "#fb7185",
    Hypothesis: "#fbbf24",
    AnalysisPlan: "#94a3b8",
    DataSource: "#475569",
  };

  const LINK_COLORS = {
    NEXT_DAY: "#334155",
    HAS_DAY: "#475569",
    HAS_SLEEP: "#6366f1",
    HAS_HABIT: "#f59e0b",
    HAS_MOOD: "#f472b6",
    HAS_ACTIVITY: "#22d3ee",
    FOR_DAY: "#4ade80",
    FOR_EXPERIMENT: "#4ade80",
    OCCURS_ON: "#f87171",
    AFFECTS: "#f87171",
    COVERS: "#94a3b8",
    CONTAINS: "#2dd4bf",
    DERIVED_FROM: "#c084fc",
    SUPPORTED_BY: "#c084fc",
    GENERATED_FROM: "#fbbf24",
    HAS_PHASE: "#64748b",
    INCLUDES_DAY: "#475569",
    HAS_RESULT: "#c084fc",
    TESTS: "#fbbf24",
    HAS_ANALYSIS_PLAN: "#94a3b8",
    EVALUATES: "#94a3b8",
    HAS_INSIGHT: "#fb7185",
    HAS_EXPERIMENT: "#f8fafc",
    HAS_HYPOTHESIS: "#fbbf24",
    FROM_SOURCE: "#334155",
  };

  const esc = (value) =>
    String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");

  function phaseZ(phase) {
    if (!phase) return 0;
    if (String(phase).includes("baseline")) return -34;
    if (String(phase).includes("intervention")) return 34;
    return 0;
  }

  function render(container, payload) {
    if (!window.ForceGraph3D) {
      container.innerHTML =
        '<div class="fallback">The 3D library is not available. The 2D evidence timeline above still works.</div>';
      return;
    }
    const data = payload || {};
    const nodes = data.nodes || [];
    const links = data.links || [];
    if (!nodes.length) {
      container.innerHTML = '<div class="fallback">No graph data.</div>';
      return;
    }

    const indices = nodes
      .map((n) => n.dayIndex)
      .filter((v) => Number.isInteger(v));
    const minI = indices.length ? Math.min(...indices) : 0;
    const maxI = indices.length ? Math.max(...indices) : 1;
    const span = Math.max(1, maxI - minI);
    const centerX = (span * 9) / 2;

    const decorated = nodes.map((n) => {
      const label = n.label || (n.labels && n.labels[0]) || "Node";
      const props = n.props || {};
      let x = 0;
      let y = 0;
      let z = phaseZ(n.phase);
      if (Number.isInteger(n.dayIndex)) {
        x = (n.dayIndex - minI) * 9 - centerX;
      }
      if (label === "SleepSession" && props.onsetMin != null) {
        y = Math.max(-45, Math.min(45, (props.onsetMin - 80) * 0.55));
        z += 7;
      } else if (label === "MoodEntry" && props.energy != null) {
        y = (props.energy - 5) * 8;
        z += 7;
      } else if (label === "HabitEvent") {
        y = props.type === "afternoon_caffeine" ? 28 : 18;
        z += 11;
      } else if (label === "CheckIn") {
        y = -26;
        z += 11;
      } else if (label === "Confounder") {
        y = 34;
        z += 14;
      } else if (label === "Day") {
        y = 0;
      } else if (label === "Experiment" || label === "ExperimentResult" || label === "Insight") {
        x = 0;
        y = 0;
        z = 0;
      }
      return { ...n, label, name: label, x, y, z, fx: x, fy: y, fz: z };
    });

    container.innerHTML = "";
    const graph = ForceGraph3D()(container)
      .backgroundColor("#0b1220")
      .nodeRelSize(4)
      .nodeOpacity(0.95)
      .nodeVal((n) => (n.label === "Day" ? 7 : n.label === "Experiment" ? 10 : 2.6))
      .nodeColor((n) => COLORS[n.label] || "#94a3b8")
      .nodeLabel(
        (n) =>
          `<div style="max-width:260px;font:12px system-ui;line-height:1.45">
            <b>${esc(n.label)}</b><br/>
            ${esc(n.props && (n.props.date || n.props.name || n.props.label || n.props.id || ""))}
            ${n.props && n.props.onsetTime ? `<br/>onset ${esc(n.props.onsetTime)}` : ""}
            ${n.props && n.props.energy != null ? `<br/>energy ${esc(n.props.energy)}` : ""}
            ${n.props && n.props.status ? `<br/>status ${esc(n.props.status)}` : ""}
          </div>`
      )
      .linkColor((l) => LINK_COLORS[l.type] || "#475569")
      .linkOpacity(0.28)
      .linkWidth(0.45)
      .linkDirectionalArrowLength(2.2)
      .linkDirectionalArrowRelPos(1)
      .enableNodeDrag(false)
      .cooldownTicks(0)
      .warmupTicks(0)
      // Fit the whole date axis: ~9 world units per day, so pull the camera
      // back as the span grows instead of cropping the first and last weeks.
      .cameraPosition({
        x: -90,
        y: 150,
        z: Math.max(340, span * 7.8),
      });

    graph.graphData({ nodes: decorated, links });

    const legend = document.createElement("div");
    legend.className = "graph3d-legend";
    const items = [
      ["Day", COLORS.Day],
      ["Sleep", COLORS.SleepSession],
      ["Habit", COLORS.HabitEvent],
      ["Energy", COLORS.MoodEntry],
      ["Check-in", COLORS.CheckIn],
      ["Confounder", COLORS.Confounder],
      ["Experiment", COLORS.Experiment],
      ["Result", COLORS.ExperimentResult],
    ];
    legend.innerHTML = items
      .map(
        ([name, color]) =>
          `<span><i class="swatch" style="background:${color}"></i>${name}</span>`
      )
      .join("");
    container.appendChild(legend);

    const resize = () => {
      graph.width(container.clientWidth).height(container.clientHeight);
    };
    resize();
    if (window.ResizeObserver) {
      const ro = new ResizeObserver(resize);
      ro.observe(container);
    }
  }

  window.WellLoop3D = { render };
})();
