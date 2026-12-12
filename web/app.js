(function () {
  "use strict";

  const state = {
    health: null,
    today: null,
    journal: null,
    pattern: null,
    insights: [],
    experiments: [],
    next: [],
    plan: null,
    minmax: null,
    evidence: null,
    graph: null,
    schema: [],
    queries: [],
    selectedId: null,
    detail: null,
    page: "today",
    graphView: null,
    relateGraphView: null,
    searchIndex: [],
    searchHits: [],
    searchActive: -1,
    nodeLookup: new Map(),
    activeQuery: null,
    queryParams: {},
    lastQueryResult: null,
    graphReturn: null,
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const esc = (value) =>
    String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");

  const fmtDate = (iso) => {
    if (!iso) return "—";
    return new Date(iso + "T00:00:00").toLocaleDateString(undefined, {
      weekday: "short",
      month: "short",
      day: "numeric",
    });
  };

  const fmtShortDate = (iso) => {
    if (!iso) return "";
    return new Date(iso + "T00:00:00").toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
    });
  };

  const fmtMinutes = (minutes) => {
    if (minutes == null) return "—";
    return `${Math.floor(minutes / 60)}h ${Math.round(minutes % 60)}m`;
  };

  // onsetMin counts minutes after 22:00, matching SleepSession.onsetMin.
  const fmtClock = (minutes) => {
    if (minutes == null) return "—";
    const total = (22 * 60 + Math.round(minutes) + 1440) % 1440;
    return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
  };

  const fmtNumber = (value, digits = 0) =>
    value == null ? "—" : Number(value).toFixed(digits);

  const clamp = (value, low, high) => Math.max(low, Math.min(high, value));

  const dbLabel = (path) => {
    if (!path) return "examples/demo.rl";
    const marker = "examples/";
    const at = path.lastIndexOf(marker);
    if (at !== -1) return path.slice(at);
    return path.split(/[\\/]/).pop();
  };

  /* ---------------- modal + toast ---------------- */

  let toastTimer = null;
  function toast(message) {
    const el = $("#toast");
    if (!el) return;
    el.textContent = message;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
  }

  function openModal(html, options = {}) {
    const modal = $("#modal");
    const box = $("#modal-box");
    if (!modal || !box) return;
    box.classList.toggle("wide", Boolean(options.wide));
    box.innerHTML = html;
    modal.hidden = false;
    document.body.classList.add("modal-open");
    requestAnimationFrame(() => modal.classList.add("open"));
    box.querySelectorAll("[data-close]").forEach((el) => el.addEventListener("click", closeModal));
    const focusable = box.querySelector("input:not([type=date]), select, textarea, button");
    if (focusable) setTimeout(() => focusable.focus({ preventScroll: true }), 80);
  }

  function closeModal() {
    const modal = $("#modal");
    if (!modal) return;
    modal.classList.remove("open");
    document.body.classList.remove("modal-open");
    setTimeout(() => {
      if (!modal.classList.contains("open")) modal.hidden = true;
    }, 180);
  }

  async function checkinDateFor(id) {
    try {
      const detail =
        state.detail && state.detail.id === id ? state.detail : await api(`/api/experiments/${encodeURIComponent(id)}`);
      const key = String(detail.status || "").includes("baseline") ? "baseline" : "intervention";
      const phase =
        (detail.phasesDetail && (detail.phasesDetail[key] || detail.phasesDetail.intervention || detail.phasesDetail.baseline)) ||
        null;
      const days = (phase && phase.days) || [];
      if (days.length) return days[days.length - 1].date;
      return detail.endDate || (state.today && state.today.date) || "";
    } catch (_) {
      return (state.today && state.today.date) || "";
    }
  }

  async function openCheckinModal(experimentId, status = "done") {
    const experiments = state.experiments || [];
    if (!experiments.length) {
      openModal(`
        <div class="modal-head"><div><div class="eyebrow">Check in</div><h3 id="modal-title">No experiment yet</h3><p>Create a small experiment first, then check in to it.</p></div><button class="modal-x" data-close aria-label="Close">×</button></div>
        <div class="modal-actions"><button class="btn secondary" data-close>Close</button><button class="btn" data-goto-experiments>Go to experiments</button></div>`);
      const go = $("#modal-box [data-goto-experiments]");
      if (go) go.addEventListener("click", () => { closeModal(); showPage("experiments"); });
      return;
    }
    const preferred =
      experiments.find((exp) => exp.id === experimentId) ||
      experiments.find((exp) => ["baseline_in_progress", "intervention_in_progress"].includes(exp.status)) ||
      experiments[0];
    openModal(`
      <div class="modal-head">
        <div><div class="eyebrow">Check in</div><h3 id="modal-title">How did today go?</h3><p>One tap, stored in the same Relate graph.</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <div class="fields">
        <div class="field full"><label>Experiment</label><select id="ci-experiment">${experiments
          .map(
            (exp) =>
              `<option value="${esc(exp.id)}" ${exp.id === preferred.id ? "selected" : ""}>${esc(exp.name)} · ${esc(
                String(exp.status || "").replaceAll("_", " ")
              )}</option>`
          )
          .join("")}</select></div>
        <div class="field"><label>Date</label><input id="ci-date" type="date" value="${esc(
          (state.today && state.today.date) || ""
        )}" /></div>
        <div class="field"><label>Status</label>
          <div class="ci-status" id="ci-status">
            <button type="button" data-status="done" class="${status === "done" ? "on" : ""}">Done</button>
            <button type="button" data-status="skipped" class="${status === "skipped" ? "on" : ""}">Skipped</button>
            <button type="button" data-status="unknown" class="${status === "unknown" ? "on" : ""}">Unknown</button>
          </div>
        </div>
        <div class="field full"><label>Notes (optional)</label><input id="ci-notes" placeholder="Anything worth noting?" /></div>
      </div>
      <div class="modal-actions"><button class="btn secondary" data-close>Cancel</button><button class="btn" id="ci-save">Save check-in</button></div>`);

    let chosen = status;
    const statusBox = $("#ci-status");
    statusBox.querySelectorAll("[data-status]").forEach((button) => {
      button.addEventListener("click", () => {
        chosen = button.dataset.status;
        statusBox.querySelectorAll("[data-status]").forEach((item) => item.classList.toggle("on", item === button));
      });
    });

    const dateInput = $("#ci-date");
    const expSelect = $("#ci-experiment");
    dateInput.value = await checkinDateFor(preferred.id);
    expSelect.addEventListener("change", async () => {
      dateInput.value = await checkinDateFor(expSelect.value);
    });

    $("#ci-save").addEventListener("click", async () => {
      const button = $("#ci-save");
      button.disabled = true;
      button.textContent = "Saving…";
      try {
        await api(`/api/experiments/${encodeURIComponent(expSelect.value)}/checkins`, {
          method: "POST",
          body: JSON.stringify({
            date: dateInput.value,
            status: chosen,
            adherence: chosen === "done" ? true : chosen === "skipped" ? false : null,
            notes: ($("#ci-notes") && $("#ci-notes").value) || "",
          }),
        });
        const savedDate = dateInput.value;
        closeModal();
        toast(`Check-in saved · ${chosen} · ${savedDate}`);
        await loadData();
      } catch (error) {
        button.disabled = false;
        button.textContent = "Save check-in";
        toast(`Could not save: ${error.message}`);
      }
    });
  }

  function openPatternModal() {
    const p = state.pattern;
    if (!p) {
      toast("No pattern available yet.");
      return;
    }
    const ci =
      p.ciOnset && p.ciOnset.low != null
        ? `likely range ${fmtNumber(p.ciOnset.low)} to ${fmtNumber(p.ciOnset.high)} min`
        : "";
    openModal(`
      <div class="modal-head">
        <div><div class="eyebrow">Observed association</div><h3 id="modal-title">Afternoon caffeine and sleep</h3><p>${esc(
          p.window.startDate
        )} → ${esc(p.window.endDate)} · ${p.window.nDays} days</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <p class="modal-copy">${esc(p.summary)}</p>
      <div class="modal-stats">
        <div><span>Onset difference</span><b>${p.deltaOnsetMin > 0 ? "+" : ""}${fmtNumber(p.deltaOnsetMin)} min</b><small>${esc(ci)}</small></div>
        <div><span>Energy difference</span><b>${p.deltaEnergy > 0 ? "+" : ""}${fmtNumber(p.deltaEnergy, 1)}</b><small>next-day</small></div>
        <div><span>Sample</span><b>${p.n.onsetCaffeine} vs ${p.n.onsetNoCaffeine}</b><small>days with sleep</small></div>
        <div><span>Missing</span><b>${p.missing} days</b><small>excluded, not zero</small></div>
      </div>
      <div class="modal-note"><b>Not causal.</b> ${esc(
        (p.limitations || []).join(" · ") || "Travel, illness, late exercise and stress can all move sleep."
      )}</div>
      <div class="modal-actions"><button class="btn secondary" data-close>Close</button><button class="btn" data-open-evidence>Open Evidence →</button></div>`);
    const openEvidence = $("#modal-box [data-open-evidence]");
    if (openEvidence)
      openEvidence.addEventListener("click", () => {
        closeModal();
        showPage("evidence");
      });
  }

  function openHypothesisModal(id) {
    const item = (state.next || []).find((entry) => entry.id === id) || (state.next || [])[0];
    if (!item) {
      toast("No untested hypothesis yet.");
      return;
    }
    openModal(`
      <div class="modal-head">
        <div><div class="eyebrow">Untested hypothesis</div><h3 id="modal-title">${esc(item.statement)}</h3><p>From your own data · not yet tested</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <div class="modal-note">${esc((item.reasons || []).join(" · "))}</div>
      <p class="modal-copy">Testing this creates a baseline and an intervention in the same graph, with the plan locked before the data.</p>
      <div class="modal-actions"><button class="btn secondary" data-close>Not now</button><button class="btn" data-design>Design this experiment →</button></div>`);
    const design = $("#modal-box [data-design]");
    if (design)
      design.addEventListener("click", () => {
        closeModal();
        showPage("experiments");
        prefillExperiment(item.statement);
      });
  }

  function openResultModal(result, name, experimentId) {
    const delta = result.deltaOnsetMin;
    openModal(`
      <div class="modal-head">
        <div><div class="eyebrow">Experiment evaluated</div><h3 id="modal-title">${esc(result.status || "result")}</h3><p>${esc(name || "")}</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <div class="modal-stats">
        <div><span>Onset change</span><b>${delta == null ? "—" : `${delta > 0 ? "+" : ""}${fmtNumber(delta)} min`}</b><small>${
          result.ciLow == null ? "" : `likely range ${fmtNumber(result.ciLow)} to ${fmtNumber(result.ciHigh)} min`
        }</small></div>
        <div><span>Adherence</span><b>${result.adherenceRate == null ? "—" : `${Math.round(result.adherenceRate * 100)}%`}</b><small>check-ins</small></div>
      </div>
      <p class="modal-copy">${esc(result.summary || "The result is stored in the graph.")}</p>
      <div class="modal-actions"><button class="btn secondary" data-close>Close</button><button class="btn" data-view-graph>View in graph →</button></div>`);
    const view = $("#modal-box [data-view-graph]");
    if (view)
      view.addEventListener("click", () => {
        closeModal();
        if (experimentId) centerNode(experimentId);
      });
  }

  function openGraphHelpModal() {
    openModal(`
      <div class="modal-head">
        <div><div class="eyebrow">Graph guide</div><h3 id="modal-title">Explore your wellness graph</h3><p>One Relate store, drawn as time.</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <ul class="modal-list">
        <li><b>Drag</b> to orbit and <b>scroll</b> to zoom. <b>Top</b> gives a plan view.</li>
        <li><b>Click any node</b> for a popover with its properties and relationships.</li>
        <li><b>Layers</b> toggles groups such as sleep, habits, energy and experiments.</li>
        <li><b>Search</b> in the top bar jumps straight to a day, habit or experiment.</li>
        <li><b>Relate →</b> runs read-only Cypher against the same file.</li>
      </ul>
      <div class="modal-actions"><button class="btn" data-close>Got it</button></div>`);
  }

  const avg = (values) => {
    const valid = values.filter((v) => v != null && !Number.isNaN(v));
    if (!valid.length) return null;
    return valid.reduce((sum, v) => sum + v, 0) / valid.length;
  };

  const energyOf = (row) =>
    Object.prototype.hasOwnProperty.call(row, "nextEnergy") ? row.nextEnergy : row.energy;
  const onsetOf = (row) =>
    Object.prototype.hasOwnProperty.call(row, "nextOnsetMin") ? row.nextOnsetMin : row.onsetMin;

  const statusPill = (status) => {
    const cls =
      status === "evaluated"
        ? "evaluated"
        : status === "inconclusive"
          ? "inconclusive"
          : status === "association"
            ? "association"
            : "";
    return `<span class="pill ${cls}">${esc(status || "unknown")}</span>`;
  };

  const ICONS = {
    moon: '<svg viewBox="0 0 24 24" fill="none"><path d="M20.5 14.2A8.2 8.2 0 019.8 3.5 8.5 8.5 0 1020.5 14.2z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>',
    clock: '<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="8.2" stroke="currentColor" stroke-width="1.6"/><path d="M12 7.5v5l3.2 2" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>',
    spark: '<svg viewBox="0 0 24 24" fill="none"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>',
    heart: '<svg viewBox="0 0 24 24" fill="none"><path d="M12 20s-7.5-4.6-7.5-9.6A4.4 4.4 0 0112 7.2a4.4 4.4 0 017.5 3.2C19.5 15.4 12 20 12 20z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>',
    sun: '<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="4" stroke="currentColor" stroke-width="1.6"/><path d="M12 3v2M12 19v2M5 5l1.5 1.5M17.5 17.5L19 19M3 12h2M19 12h2M5 19l1.5-1.5M17.5 6.5L19 5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
    coffee: '<svg viewBox="0 0 24 24" fill="none"><path d="M5 8h11v6a4 4 0 01-4 4H9a4 4 0 01-4-4V8z" stroke="currentColor" stroke-width="1.6"/><path d="M16 9h1.5a2.5 2.5 0 010 5H16M7 3.5v2M10.5 3.5v2M14 3.5v2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
    walk: '<svg viewBox="0 0 24 24" fill="none"><circle cx="13" cy="4.5" r="2" stroke="currentColor" stroke-width="1.5"/><path d="M9 21l2.5-5 2-2 .8 3.2L17 21M13.5 14l-2-4.5-3 1.5M13.5 14l4-1.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none"><path d="M5 12.5l4.2 4.2L19 7" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    alert: '<svg viewBox="0 0 24 24" fill="none"><path d="M12 4.5l8 14H4l8-14z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M12 10v3.5M12 16.2v.2" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>',
  };

  const icon = (name) => ICONS[name] || ICONS.spark;

  async function api(path, options) {
    const response = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    if (!response.ok) {
      let detail = response.statusText;
      try {
        const body = await response.json();
        detail = body.detail || detail;
      } catch (_) {
        /* ignore */
      }
      throw new Error(detail);
    }
    return response.json();
  }

  /* ---------------- shell ---------------- */

  function bindShell() {
    $$("[data-page]").forEach((button) => {
      button.addEventListener("click", () => showPage(button.dataset.page));
    });

    const sidebarToggle = $("#sidebar-toggle");
    if (sidebarToggle) {
      sidebarToggle.addEventListener("click", () => {
        document.querySelector(".app").classList.toggle("sidebar-collapsed");
      });
    }

    $("#checkin-shortcut").addEventListener("click", () => openCheckinModal());

    $$(".utility [data-rail]").forEach((button) => {
      button.addEventListener("click", () => {
        const what = button.dataset.rail;
        if (what === "search") {
          showPage("graph");
          setTimeout(() => $("#graph-search").focus(), 80);
        } else if (what === "checkin") {
          openCheckinModal();
        } else if (what === "import") {
          openImportModal();
        } else if (what === "privacy") {
          openPrivacyModal();
        } else if (what === "help") {
          openGraphHelpModal();
        }
      });
    });

    document.addEventListener("click", (event) => {
      const openCheckin = event.target.closest("[data-open-checkin]");
      if (openCheckin) {
        openCheckinModal(openCheckin.dataset.experiment || null, openCheckin.dataset.status || "done");
        return;
      }
      const hypothesis = event.target.closest("[data-open-hypothesis]");
      if (hypothesis) {
        openHypothesisModal(hypothesis.dataset.openHypothesis);
        return;
      }
      if (event.target.closest("[data-open-pattern]")) {
        openPatternModal();
      }
    });

    const modal = $("#modal");
    if (modal) {
      modal.addEventListener("click", (event) => {
        if (event.target === modal) closeModal();
      });
    }

    $("#graph-search").addEventListener("input", onSearchInput);
    $("#graph-search").addEventListener("keydown", onSearchKey);
    $("#graph-search").addEventListener("focus", () => {
      if ($("#graph-search").value.trim()) onSearchInput();
    });

    document.addEventListener("click", (event) => {
      if (!event.target.closest(".search")) hideSearch();
    });

    document.addEventListener("keydown", (event) => {
      const tag = (event.target.tagName || "").toLowerCase();
      const typing = tag === "input" || tag === "textarea" || tag === "select";
      const modal = $("#modal");
      const modalOpen = modal && !modal.hidden;
      if (event.key === "/" && !typing && !modalOpen) {
        event.preventDefault();
        $("#graph-search").focus();
      }
      if (event.key === "Escape") {
        hideSearch();
        if (modalOpen) closeModal();
      }
    });
  }

  function bindGo(root = document) {
    $$("[data-go]", root).forEach((button) => {
      if (button.dataset.bound) return;
      button.dataset.bound = "1";
      button.addEventListener("click", () => showPage(button.dataset.go));
    });
  }

  function showPage(name) {
    const valid = ["today", "journal", "evidence", "experiments", "graph", "relate", "run"];
    if (!valid.includes(name)) return;
    state.page = name;
    document.body.dataset.page = name;
    if (name !== "graph") {
      document.body.classList.remove("graph-overlay");
      state.graphReturn = null;
    }
    $$(".page").forEach((page) => page.classList.toggle("active", page.id === `page-${name}`));
    $$("[data-page]").forEach((button) =>
      button.classList.toggle("active", button.dataset.page === name)
    );
    const labels = {
      today: "Today",
      journal: "Journal",
      evidence: "Evidence",
      experiments: "Experiments",
      graph: "Graph",
      relate: "Relate",
      run: "Run queries",
    };
    $("#crumb").textContent = labels[name] || name;
    history.replaceState(null, "", `#${name}`);
    bindGo();
    if (name === "run") {
      const frame = $("#run-frame");
      if (frame && !frame.getAttribute("src")) {
        // Reuse the asset fingerprint on the iframe URL too, so a stale cache
        // cannot show an old Run page after a deploy.
        const script = Array.from(document.scripts).find((tag) => /\/app\.js/.test(tag.src));
        const version = script && (script.src.match(/[?&]v=([^&]+)/) || [])[1];
        frame.setAttribute("src", version ? `/run/?v=${version}` : "/run/");
      }
    }
    if (name === "graph") {
      requestAnimationFrame(() => {
        ensureGraph();
        setTimeout(() => state.graphView && state.graphView.fit(), 80);
      });
    }
  }

  function openGraphOverlay(returnPage = "relate") {
    state.graphReturn = returnPage;
    document.body.classList.add("graph-overlay");
    showPage("graph");
    setTimeout(() => state.graphView && state.graphView.fit(), 120);
  }

  function closeGraphOverlay() {
    const back = state.graphReturn || "relate";
    state.graphReturn = null;
    document.body.classList.remove("graph-overlay");
    showPage(back);
  }

  function ensureRelateGraph() {
    const host = $("#relate-graph-root");
    if (!host || !state.graph) return null;
    if (state.relateGraphView) return state.relateGraphView;
    state.relateGraphView = WellLoop3D.render(host, state.graph, {
      source: dbLabel(state.health?.db || "examples/demo.rl"),
      relate: state.health?.relate || "",
      embedded: true,
      onAction: (action, id) => {
        if (action === "experiment") {
          showPage("experiments");
          if (id) selectExperiment(id);
        } else if (action === "evidence") {
          openEvidenceFor(id);
        } else if (action === "evidence-path") {
          highlightEvidencePath(id);
        } else if (action === "help") {
          openGraphHelpModal();
        } else if (action === "node") {
          renderRelateNode(id);
        }
      },
    });
    host.__wellloopView = state.relateGraphView;
    return state.relateGraphView;
  }

  function openRelateGraph(ids, title = "Highlighted context") {
    const split = $("#relate-split");
    const canvas = $("#relate-canvas");
    if (!split || !canvas) {
      // Not on the Relate page (e.g. graph help) — fall back to the overlay.
      openGraphOverlay("relate");
      return;
    }
    canvas.hidden = false;
    const titleEl = $("#relate-canvas-title");
    if (titleEl) titleEl.textContent = title;
    const view = ensureRelateGraph();
    if (!view) return;
    requestAnimationFrame(() => {
      if (ids && ids.length) {
        view.highlight(ids);
        // A single result opens its detail; a multi-node highlight keeps the canvas clear.
        if (ids.length === 1) view.select(ids[0]);
        else view.select(null);
      } else {
        view.clearHighlight();
        view.select(null);
      }
      view.fit();
    });
  }

  function renderRelateNode(id) {
    const panel = $("#relate-node-panel");
    if (!panel) return;
    if (!id) {
      panel.hidden = true;
      panel.innerHTML = "";
      return;
    }
    const nodes = (state.graph && state.graph.nodes) || [];
    const node = nodes.find((item) => String(item.id) === String(id));
    if (!node) {
      panel.hidden = true;
      return;
    }
    const p = node.props || {};
    const colors = {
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
    const titleFor = (item) => {
      const props = item.props || {};
      switch (item.label) {
        case "Person":
          return "You";
        case "Experiment":
          return props.name || "Experiment";
        case "ExperimentPhase":
          return props.type || "Phase";
        case "ExperimentResult":
          return `Result · ${props.status || "stored"}`;
        case "EvidenceWindow":
          return `${props.kind || "window"}${props.phase ? ` · ${props.phase}` : ""}`;
        case "Insight":
          return `Insight · ${props.claimType || "claim"}`;
        case "Hypothesis":
          return `Hypothesis · ${props.status || "backlog"}`;
        case "Confounder":
          return props.name || props.label || "Confounder";
        case "Day":
          return props.date || "Day";
        case "SleepSession":
          return `Sleep · ${props.onsetTime || ""}`;
        case "MoodEntry":
          return `Energy ${props.energy ?? "—"}`;
        case "HabitEvent":
          return props.label || props.type || "Habit";
        case "ActivitySession":
          return `${props.type || "Activity"} session`;
        case "CheckIn":
          return props.status || "Check-in";
        default:
          return item.label;
      }
    };
    const fields = [];
    const add = (key, value) => {
      if (value != null && value !== "") fields.push([key, String(value)]);
    };
    switch (node.label) {
      case "Day":
        add("Date", p.date);
        add("Weekday", p.weekday);
        add("Phase", p.phase);
        break;
      case "SleepSession":
        add("Onset", p.onsetTime);
        add(
          "Duration",
          p.durationMin == null ? null : `${Math.floor(p.durationMin / 60)}h ${p.durationMin % 60}m`
        );
        add("Quality", p.quality == null ? null : `${p.quality}/10`);
        break;
      case "MoodEntry":
        add("Energy", p.energy == null ? null : `${p.energy}/10`);
        add("Stress", p.stress == null ? null : `${p.stress}/10`);
        add("Mood", p.mood == null ? null : `${p.mood}/10`);
        break;
      case "HabitEvent":
        add("Habit", p.label || p.type);
        add("Time", p.time);
        add("Notes", p.notes);
        break;
      case "CheckIn":
        add("Status", p.status);
        add("Notes", p.notes);
        break;
      case "Experiment":
        add("Status", p.status);
        add("Behaviour", p.behaviour);
        add("Window", p.startDate && p.endDate ? `${p.startDate} → ${p.endDate}` : null);
        break;
      case "ExperimentResult":
        add("Status", p.status);
        add(
          "Onset change",
          p.deltaOnsetMin == null ? null : `${p.deltaOnsetMin > 0 ? "+" : ""}${fmtNumber(p.deltaOnsetMin)} min`
        );
        add(
          "Energy change",
          p.deltaEnergy == null ? null : `${p.deltaEnergy > 0 ? "+" : ""}${fmtNumber(p.deltaEnergy, 1)}`
        );
        break;
      case "Insight":
        add("Claim", p.claimType);
        add("Status", p.status);
        break;
      case "Hypothesis":
        add("Status", p.status);
        break;
      case "Confounder":
        add("Name", p.name || p.label);
        break;
      case "EvidenceWindow":
        add("Kind", p.kind);
        add("Phase", p.phase);
        add("Sample", p.sampleSize == null ? null : `${p.sampleSize} days`);
        break;
      default:
        break;
    }

    const links = (state.graph && state.graph.links) || [];
    const endOf = (value) => String(value && typeof value === "object" ? value.id : value);
    const neighbours = [];
    links.forEach((link) => {
      const source = endOf(link.source);
      const target = endOf(link.target);
      if (source === String(node.id)) neighbours.push({ type: link.type, dir: "→", other: target });
      else if (target === String(node.id)) neighbours.push({ type: link.type, dir: "←", other: source });
    });
    const byId = new Map(nodes.map((item) => [String(item.id), item]));

    panel.innerHTML = `
      <div class="relate-node-head">
        <div class="relate-node-id">
          <span class="relate-node-dot" style="background:${colors[node.label] || "#b6aecc"}"></span>
          <div><div class="eyebrow">${esc(node.label)}</div><b>${esc(titleFor(node))}</b><small>${esc(p.id || node.id)}</small></div>
        </div>
        <button class="btn ghost small" type="button" id="relate-node-close" aria-label="Close details">×</button>
      </div>
      ${
        fields.length
          ? `<div class="relate-node-grid">${fields
              .map(([key, value]) => `<div><span>${esc(key)}</span><b>${esc(value)}</b></div>`)
              .join("")}</div>`
          : ""
      }
      ${
        neighbours.length
          ? `<div class="relate-node-rel"><span class="eyebrow">Connections · ${neighbours.length}</span>${neighbours
              .slice(0, 12)
              .map((edge) => {
                const other = byId.get(edge.other);
                if (!other) return "";
                return `<button type="button" data-relate-focus="${esc(edge.other)}"><span class="dir">${edge.dir}</span><span class="type">${esc(edge.type)}</span><span class="who">${esc(other.label)} · ${esc(titleFor(other))}</span></button>`;
              })
              .join("")}</div>`
          : ""
      }`;
    panel.hidden = false;
    const close = panel.querySelector("#relate-node-close");
    if (close)
      close.addEventListener("click", () => {
        renderRelateNode(null);
        if (state.relateGraphView) state.relateGraphView.select(null);
      });
    panel.querySelectorAll("[data-relate-focus]").forEach((button) => {
      button.addEventListener("click", () => {
        if (!state.relateGraphView) return;
        state.relateGraphView.select(button.dataset.relateFocus);
        state.relateGraphView.focus(button.dataset.relateFocus);
      });
    });
  }

  function closeRelateGraph() {
    const view = state.relateGraphView;
    if (view) {
      view.clearHighlight();
      view.select(null);
      view.fit();
    }
    const title = $("#relate-canvas-title");
    if (title) title.textContent = "Whole graph";
    const panel = $("#relate-node-panel");
    if (panel) {
      panel.hidden = true;
      panel.innerHTML = "";
    }
  }

  function ensureGraph() {
    if (state.graphView) return;
    const root = $("#graph-root");
    if (!root || !state.graph) return;
    state.graphView = WellLoop3D.render(root, state.graph, {
      source: "examples/demo.rl",
      relate: state.health?.relate || "",
      onAction: (action, id) => {
        if (action === "relate") {
          showPage("relate");
        } else if (action === "help") {
          openGraphHelpModal();
        } else if (action === "experiment") {
          showPage("experiments");
          if (id) selectExperiment(id);
        } else if (action === "evidence") {
          openEvidenceFor(id);
        } else if (action === "evidence-path") {
          highlightEvidencePath(id);
        } else if (action === "back") {
          closeGraphOverlay();
        }
      },
    });
    root.__wellloopView = state.graphView;
  }

  function openEvidenceFor(id) {
    const key = String(id || "");
    const insight = (state.insights || []).find((item) => String(item.id) === key);
    const expInsight = key.match(/^insight:(exp-.+)$/);
    const expWindow = key.match(/^ev:(exp-[^:]+):/);
    const expResult = key.match(/^result:(exp-.+)$/);
    const expId =
      (insight && insight.claimType === "experiment_result" ? key.replace(/^insight:/, "") : null) ||
      (expInsight && expInsight[1]) ||
      (expWindow && expWindow[1]) ||
      (expResult && expResult[1]) ||
      null;
    // Experiment-derived evidence lives with the experiment that produced it.
    if (expId) {
      showPage("experiments");
      selectExperiment(expId);
      return;
    }
    state.evidenceInsightId = (insight && insight.id) || "insight-caffeine-sleep-energy";
    showPage("evidence");
  }

  function focusNode(id) {
    hideSearch();
    showPage("graph");
    setTimeout(() => {
      ensureGraph();
      if (state.graphView) state.graphView.select(String(id));
    }, 90);
  }

  function centerNode(id) {
    hideSearch();
    showPage("graph");
    setTimeout(() => {
      ensureGraph();
      if (state.graphView) {
        state.graphView.select(String(id));
        state.graphView.focus(String(id));
      }
    }, 90);
  }

  function highlightEvidencePath(id) {
    const nodes = (state.graph && state.graph.nodes) || [];
    const links = (state.graph && state.graph.links) || [];
    const start = nodes.find(
      (node) => String(node.props && node.props.id) === String(id) || String(node.id) === String(id)
    );
    if (!start) {
      toast("No node found for this path.");
      return;
    }
    const endOf = (value) => String(value && typeof value === "object" ? value.id : value);
    const adjacency = new Map();
    links.forEach((link) => {
      const source = endOf(link.source);
      if (!adjacency.has(source)) adjacency.set(source, []);
      adjacency.get(source).push({ type: link.type, to: endOf(link.target) });
    });
    const allowed = new Set(["SUPPORTED_BY", "DERIVED_FROM", "CONTAINS", "GENERATED_FROM", "HAS_RESULT"]);
    const ids = new Set([String(start.id)]);
    const queue = [{ id: String(start.id), depth: 0 }];
    while (queue.length) {
      const current = queue.shift();
      if (current.depth >= 3) continue;
      (adjacency.get(current.id) || []).forEach((edge) => {
        if (!allowed.has(edge.type) || ids.has(edge.to)) return;
        ids.add(edge.to);
        queue.push({ id: edge.to, depth: current.depth + 1 });
      });
    }
    showPage("graph");
    ensureGraph();
    setTimeout(() => {
      if (!state.graphView) return;
      state.graphView.highlight(Array.from(ids));
      state.graphView.select(String(start.id));
      toast(`${ids.size} nodes in the evidence path`);
    }, 140);
  }

  /* ---------------- search ---------------- */

  function buildSearchIndex() {
    state.nodeLookup = new Map();
    state.searchIndex = (state.graph?.nodes || []).map((node) => {
      const props = node.props || {};
      [node.id, props.id, props.date].forEach((key) => {
        if (key != null && key !== "") state.nodeLookup.set(String(key), String(node.id));
      });
      const bits = [
        node.label,
        node.id,
        props.id,
        props.label,
        props.name,
        props.date,
        props.type,
        props.status,
        props.statement,
        props.summary,
        props.onsetTime,
        props.energy != null ? `energy ${props.energy}` : null,
        props.stress != null ? `stress ${props.stress}` : null,
      ];
      return {
        id: String(node.id),
        label: node.label || "Node",
        text: bits.filter((bit) => bit != null && bit !== "").join(" · "),
      };
    });
  }

  let searchTimer = null;
  let searchSeq = 0;

  function onSearchInput() {
    const raw = $("#graph-search").value.trim();
    const query = raw.toLowerCase();
    if (!query) {
      hideSearch();
      return;
    }
    const local = state.searchIndex
      .filter((item) => item.text.toLowerCase().includes(query))
      .slice(0, 8);
    state.searchActive = local.length ? 0 : -1;
    renderSearchResults(local, raw, null);

    clearTimeout(searchTimer);
    const seq = ++searchSeq;
    searchTimer = setTimeout(async () => {
      const started = performance.now();
      try {
        const rows = await api(`/api/search?q=${encodeURIComponent(raw)}&limit=6`);
        if (seq !== searchSeq) return;
        const ms = Math.round(performance.now() - started);
        const fulltext = (rows || [])
          .map((row) => {
            const nodeId = state.nodeLookup.get(String(row.id));
            if (!nodeId) return null;
            return {
              id: nodeId,
              label: "HabitEvent",
              text: [row.label, row.notes, row.type].filter(Boolean).join(" · "),
              source: "fulltext",
            };
          })
          .filter(Boolean);
        const seen = new Set(fulltext.map((hit) => hit.id));
        const merged = [...fulltext, ...local.filter((hit) => !seen.has(hit.id))].slice(0, 10);
        state.searchActive = merged.length ? 0 : -1;
        renderSearchResults(merged, raw, fulltext.length ? ms : null);
      } catch (_) {
        /* keep the local results */
      }
    }, 180);
  }

  function renderSearchResults(hits, raw, fulltextMs) {
    const results = $("#search-results");
    state.searchHits = hits;
    const meta =
      fulltextMs != null
        ? `<div class="search-meta"><span class="search-source">Relate FULLTEXT</span> · ${fulltextMs} ms</div>`
        : "";
    results.innerHTML = hits.length
      ? `${meta}${hits
          .map(
            (hit, index) => `
        <button type="button" class="search-hit${index === state.searchActive ? " active" : ""}" data-id="${esc(hit.id)}">
          <span class="tag">${esc(hit.label)}</span>
          <span class="text">${esc(hit.text)}</span>
          ${hit.source === "fulltext" ? `<span class="search-source">full-text</span>` : ""}
        </button>`
          )
          .join("")}`
      : `${meta}<div class="search-empty">No match for “${esc(raw)}”.</div>`;
    results.hidden = false;

    $$(".search-hit", results).forEach((button) => {
      button.addEventListener("click", () => focusNode(button.dataset.id));
    });
  }

  function onSearchKey(event) {
    const results = $("#search-results");
    if (event.key === "Enter") {
      event.preventDefault();
      const hit = state.searchHits[state.searchActive];
      if (hit) focusNode(hit.id);
      return;
    }
    if (event.key === "Escape") {
      hideSearch();
      return;
    }
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    if (!state.searchHits.length) return;
    event.preventDefault();
    const delta = event.key === "ArrowDown" ? 1 : -1;
    state.searchActive =
      (state.searchActive + delta + state.searchHits.length) % state.searchHits.length;
    $$(".search-hit", results).forEach((button, index) =>
      button.classList.toggle("active", index === state.searchActive)
    );
  }

  function hideSearch() {
    const results = $("#search-results");
    if (results) results.hidden = true;
  }

  /* ---------------- shared data helpers ---------------- */

  function lastDays(count) {
    return (state.evidence?.days || [])
      .filter((row) => Number.isInteger(row.dayIndex))
      .sort((a, b) => a.dayIndex - b.dayIndex)
      .slice(-count);
  }

  function balanceFor(t, active) {
    const signals = [];
    if (t.sleepDuration != null) signals.push([clamp((t.sleepDuration / 450) * 100, 0, 100), 0.35]);
    if (t.energy != null) signals.push([clamp(60 + (t.energy - 5) * 8, 0, 100), 0.25]);
    if (t.stress != null) signals.push([clamp(60 + (7 - t.stress) * 6, 0, 100), 0.15]);
    let adherence =
      active && active.result && active.result.adherenceRate != null
        ? active.result.adherenceRate * 100
        : null;
    if (
      adherence == null &&
      active &&
      state.detail &&
      state.detail.id === active.id &&
      (state.detail.checkins || []).length
    ) {
      const statuses = state.detail.checkins.map((item) => item.status);
      const done = statuses.filter((status) => status === "done").length;
      adherence = (done / statuses.length) * 100;
    }
    if (adherence != null) signals.push([clamp(adherence, 0, 100), 0.25]);

    const weight = signals.reduce((sum, [, w]) => sum + w, 0) || 1;
    const score = signals.length
      ? Math.round(signals.reduce((sum, [value, w]) => sum + value * w, 0) / weight)
      : 0;
    const label =
      score >= 80 ? "In a good rhythm" : score >= 68 ? "Finding its balance" : "A gentle reset could help";
    const headline =
      score >= 80
        ? "You're in a good rhythm today."
        : score >= 68
          ? "Your day is finding its balance."
          : "Today might call for a softer pace.";

    const parts = [];
    if (t.sleepDuration != null) parts.push(`you slept ${fmtMinutes(t.sleepDuration)}`);
    if (t.sleepOnset) parts.push(`fell asleep at ${t.sleepOnset}`);
    if (t.energy != null) parts.push(`energy is ${t.energy}/10`);
    if (t.stress != null) parts.push(`stress is ${t.stress}/10`);
    const copy = parts.length
      ? `From today's graph: ${joinList(parts)}.`
      : "Log a sleep session and a mood entry to see today's balance.";

    const week = lastDays(7);
    const avgEnergy = avg(week.map(energyOf));
    let delta = "Computed from today's graph, not a hardcoded score.";
    if (t.energy != null && avgEnergy != null) {
      const diff = t.energy - avgEnergy;
      const direction = diff >= 0 ? "↑" : "↓";
      delta = `${direction} ${Math.abs(diff).toFixed(1)} vs your 7-day average`;
    }
    return { score, label, headline, copy, delta };
  }

  function deltaText(value, unit, invert = false) {
    if (value == null || Number.isNaN(value)) return "";
    const good = invert ? value < 0 : value > 0;
    const arrow = value > 0 ? "↑" : value < 0 ? "↓" : "→";
    const cls = value === 0 ? "" : good ? "positive" : "negative";
    return `<span class="${cls}">${arrow} ${Math.abs(value).toFixed(unit === "min" ? 0 : 1)}${unit}</span> vs 7-day average`;
  }

  /* ---------------- today ---------------- */

  function renderToday() {
    const root = $("#page-today");
    const t = state.today;
    if (!t) {
      root.innerHTML = `<div class="card"><p class="empty">No daily context found. Run <code>make sample</code>.</p></div>`;
      return;
    }
    const active = state.experiments.find((e) =>
      ["baseline_in_progress", "intervention_in_progress"].includes(e.status)
    );
    const b = balanceFor(t, active);
    const week = lastDays(7);
    const avgEnergy = avg(week.map(energyOf));
    const avgOnset = avg(week.map(onsetOf));
    const energyDelta = t.energy != null && avgEnergy != null ? t.energy - avgEnergy : null;
    const onsetDelta = t.onsetMin != null && avgOnset != null ? t.onsetMin - avgOnset : null;

    const moments = [];
    if (t.energy != null || t.stress != null) {
      moments.push({
        icon: "sun",
        bg: "#eee8ff",
        title: "Morning check-in",
        detail: `Energy ${t.energy ?? "—"} · Stress ${t.stress ?? "—"}`,
        time: "8:10",
      });
    }
    (t.habits || []).forEach((habit) => {
      moments.push({
        icon: "coffee",
        bg: "#ffedf2",
        title: habit,
        detail: "Logged today",
        time: "",
      });
    });
    (t.confounders || []).forEach((confounder) => {
      moments.push({
        icon: "alert",
        bg: "#fff3d8",
        title: confounder.label || confounder,
        detail: "Context that may shape today",
        time: "",
      });
    });
    (t.checkins || []).forEach((checkin) => {
      moments.push({
        icon: "check",
        bg: "#e4f5ee",
        title: checkin.experiment || "Experiment",
        detail: checkin.status,
        time: "",
      });
    });
    (t.coverage || []).forEach((coverage) => {
      moments.push({
        icon: "moon",
        bg: "#eaf2ff",
        title: `${coverage.metric} ${String(coverage.state).replaceAll("_", " ")}`,
        detail: "Data gap, not a zero",
        time: "",
      });
    });
    if (!moments.length) {
      moments.push({
        icon: "spark",
        bg: "#f3efff",
        title: "A quiet day",
        detail: "No habits or context logged yet",
        time: "",
      });
    }

    const exp = active || state.experiments[0];
    let expTag = "EXPERIMENT";
    let expName = "Start a small experiment";
    let expCopy = "Turn one pattern into a measurable, personal test.";
    let expProgress = 0;
    let expFootLeft = "No experiment yet";
    let expFootRight = "0%";
    if (exp) {
      const detail = state.detail && state.detail.id === exp.id ? state.detail : null;
      const start = exp.startDate ? new Date(exp.startDate + "T00:00:00") : null;
      const end = exp.endDate ? new Date(exp.endDate + "T00:00:00") : null;
      const totalDays = start && end ? Math.max(1, Math.round((end - start) / 86400000) + 1) : 14;
      const logged = detail?.checkins?.length || 0;
      expName = exp.name;
      expCopy = exp.behaviour || exp.hypothesis || "A personal experiment.";
      if (exp.status === "evaluated" && exp.result) {
        expTag = "RESULT";
        expProgress = Math.round((exp.result.adherenceRate || 0) * 100);
        expFootLeft = exp.result.summary ? "Stored result" : "Evaluated";
        expFootRight = `${expProgress}% adherence`;
      } else {
        expTag = `DAY ${Math.min(totalDays, logged + 1)} OF ${totalDays}`;
        expProgress = Math.round((logged / totalDays) * 100);
        expFootLeft = `${logged} of ${totalDays} days logged`;
        expFootRight = `${expProgress}%`;
      }
    }

    const isEvaluated = exp && exp.status === "evaluated";

    root.innerHTML = `
      <div class="head">
        <div>
          <div class="eyebrow">Your daily rhythm</div>
          <h1>Good morning.</h1>
          <p class="sub">A gentle check-in with the signals that shape how you feel.</p>
        </div>
        <div class="head-actions">
          <button class="btn secondary" type="button" data-go="relate">Query the graph →</button>
          <button class="btn" type="button" data-open-checkin>＋ &nbsp; Check in with yourself</button>
        </div>
      </div>

      <div class="hero">
        <div class="balance">
          <div class="balance-copy">
            <div class="eyebrow">Today, at a glance</div>
            <h2>${esc(b.headline)}</h2>
            <p>${esc(b.copy)}</p>
            <button class="btn" type="button" data-go="evidence">Explore today's evidence &nbsp;→</button>
          </div>
          <div class="tip">✦ &nbsp; <b>Gentle reminder</b><br />Small steps count.</div>
        </div>
        <div class="dailycard">
          <div class="cardtop">Daily balance <small>From today's graph</small></div>
          <div class="balance-score">
            <div class="ring" style="--p:${b.score}">
              <strong>${b.score}</strong>
              <span>/100</span>
            </div>
            <div class="scorecopy">
              <b>${esc(b.label)}</b>
              <small>Sleep, energy, stress and adherence</small>
              <div class="delta">${esc(b.delta)}</div>
            </div>
          </div>
          <div class="dailyfoot">A personal summary, not a medical assessment.</div>
        </div>
      </div>

      <div class="metrics">
        <div class="metric">
          <div class="metrichead">Sleep duration <span class="metricicon">${icon("moon")}</span></div>
          <div class="value">${fmtMinutes(t.sleepDuration)}</div>
          <div class="foot">${t.sleepQuality == null ? "Quality not logged" : `Quality ${t.sleepQuality}/10`}</div>
        </div>
        <div class="metric">
          <div class="metrichead">Sleep onset <span class="metricicon">${icon("clock")}</span></div>
          <div class="value">${t.sleepOnset ? esc(t.sleepOnset) : "—"}</div>
          <div class="foot">${t.onsetMin == null ? "No onset recorded" : `${t.onsetMin} min after 22:00`}${onsetDelta != null ? ` · ${deltaText(onsetDelta, "min", true)}` : ""}</div>
        </div>
        <div class="metric">
          <div class="metrichead">Energy <span class="metricicon">${icon("spark")}</span></div>
          <div class="value">${t.energy == null ? "—" : esc(t.energy)} <small>/ 10</small></div>
          <div class="foot">${energyDelta != null ? deltaText(energyDelta, " pts") : "Self-reported this morning"}</div>
        </div>
        <div class="metric">
          <div class="metrichead">Stress <span class="metricicon">${icon("heart")}</span></div>
          <div class="value">${t.stress == null ? "—" : esc(t.stress)} <small>/ 10</small></div>
          <div class="foot">Self-reported this morning</div>
        </div>
      </div>

      <div class="provenance">
        <span class="provenance-dot"></span>
        <p><b>Read from your Relate graph for ${esc(fmtDate(t.date))}.</b> Sleep comes from <code>SleepSession</code>, energy and stress from <code>MoodEntry</code>. The demo store is synthetic, but every value is computed from nodes — nothing here is hardcoded.</p>
      </div>

      <div class="content grid">
        <div class="card">
          <div class="cardhead">
            <div><h3>Your energy, over time</h3><p>Daily self-reported energy · last 14 days</p></div>
            <button class="link" type="button" data-trends>See trends →</button>
          </div>
          <div class="chart">
            <div class="axis"><span>10</span><span>7</span><span>4</span><span>1</span></div>
            <div id="energy-chart"></div>
            <div class="days" id="energy-days"></div>
          </div>
          <div class="legend"><span><i class="dot"></i>Energy rating</span><span><i class="dot lav"></i>Trend area</span></div>
        </div>

        <div class="card">
          <div class="cardhead">
            <div><h3>Today's moments</h3><p>A few things in your day</p></div>
            <button class="link" type="button" data-go="journal">Journal →</button>
          </div>
          <div class="events">
            ${moments
              .slice(0, 4)
              .map(
                (moment) => `
              <div class="event">
                <div class="eventicon" style="background:${moment.bg}">${icon(moment.icon)}</div>
                <div><b>${esc(moment.title)}</b><small>${esc(moment.detail)}</small></div>
                <time>${esc(moment.time)}</time>
              </div>`
              )
              .join("")}
          </div>
        </div>

        <div class="card">
          <div class="cardhead">
            <div><h3>A pattern to explore</h3><p>From your illustrative history</p></div>
            <span class="pill">NEW</span>
          </div>
          <div class="pattern">
            <span class="tag">Observed association</span>
            <b>Afternoon caffeine and sleep</b>
            <p>${esc(state.pattern?.summary || "No association is available yet.")}</p>
          </div>
          <div class="evidence-note"><b>Not a causal finding.</b> ${
            state.pattern
              ? `${state.pattern.n.onsetCaffeine} caffeine days vs ${state.pattern.n.onsetNoCaffeine} without · ${state.pattern.missing} incomplete days.`
              : "Small synthetic sample."
          }</div>
          <button class="link" type="button" data-open-pattern>Explore this pattern →</button>
        </div>
      </div>

      <div class="lower grid">
        <div class="card">
          <div class="cardhead">
            <div><h3>Your connected wellness</h3><p>How today's signals relate in your personal graph</p></div>
            <button class="link" type="button" data-go="graph">Open graph →</button>
          </div>
          <div class="graphpreview" id="graph-preview"></div>
          <div class="graphfoot"><span>6 connected concepts · demo graph</span><span class="pill derived">Relate model</span></div>
        </div>

        <div class="card" id="today-experiment">
          <div class="cardhead">
            <div><h3>A small experiment</h3><p>Curiosity, not pressure</p></div>
            <span class="pill synthetic">${isEvaluated ? "Stored result" : "Simulated"}</span>
          </div>
          <div class="experiment">
            <span class="tag">${esc(expTag)}</span>
            <h4>${esc(expName)}</h4>
            <p>${esc(expCopy)}</p>
            <div class="progress"><i style="--p:${expProgress}%"></i></div>
            <div class="progressfoot"><span>${esc(expFootLeft)}</span><span>${esc(expFootRight)}</span></div>
            ${
              active
                ? `<div class="row mt-8">
                    <button class="btn secondary small" type="button" data-checkin="done">Done today</button>
                    <button class="btn secondary small" type="button" data-checkin="skipped">Skipped</button>
                    <button class="btn secondary small" type="button" data-checkin="unknown">Unknown</button>
                    <span class="note" id="today-checkin-note"></span>
                  </div>`
                : ""
            }
          </div>
          <div class="evidence-note">A personal experiment can suggest patterns; it cannot establish medical causation.</div>
          <button class="link" type="button" data-go="experiments">View experiment →</button>
        </div>
      </div>`;

    renderEnergyChart($("#energy-chart"), $("#energy-days"), lastDays(14));
    renderGraphPreview($("#graph-preview"));

    bindGo(root);
    $$("[data-trends]", root).forEach((button) =>
      button.addEventListener("click", openTrendsModal)
    );
    $$("[data-checkin]", root).forEach((button) => {
      button.addEventListener("click", () =>
        openCheckinModal(active ? active.id : null, button.dataset.checkin)
      );
    });
  }

  function energySparkline(points) {
    const W = 520;
    const H = 110;
    const pad = 8;
    const x = (i) => pad + (i / Math.max(1, points.length - 1)) * (W - pad * 2);
    const y = (v) => H - pad - ((v - 1) / 9) * (H - pad * 2);
    const line = points
      .map((p, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)} ${y(p.value).toFixed(1)}`)
      .join(" ");
    const area = `${line} L${x(points.length - 1).toFixed(1)} ${H - pad} L${x(0).toFixed(1)} ${H - pad} Z`;
    const dots = points
      .map(
        (p, i) =>
          `<circle cx="${x(i).toFixed(1)}" cy="${y(p.value).toFixed(1)}" r="3" fill="#7668dc" stroke="#fff" stroke-width="2" />`
      )
      .join("");
    return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Energy over the last 14 days">
        <g stroke="#eeeaf4" stroke-width="1"><path d="M0 ${y(10)}H${W}M0 ${y(7)}H${W}M0 ${y(4)}H${W}M0 ${y(1)}H${W}" /></g>
        <defs><linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#a99aef" stop-opacity=".42" />
          <stop offset="1" stop-color="#e8e2ff" stop-opacity=".05" />
        </linearGradient></defs>
        <path d="${area}" fill="url(#trendFill)" />
        <path d="${line}" fill="none" stroke="#7668dc" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
        ${dots}
      </svg>`;
  }

  function openTrendsModal() {
    const rows = lastDays(14).filter((row) => Number.isInteger(row.dayIndex));
    const points = rows
      .map((row) => ({ date: row.date, value: energyOf(row) }))
      .filter((point) => point.value != null);

    if (points.length < 2) {
      openModal(`
        <div class="modal-head">
          <div><div class="eyebrow">Your energy</div><h3 id="modal-title">Last 14 days</h3><p>One point per energy check-in.</p></div>
          <button class="modal-x" data-close aria-label="Close">×</button>
        </div>
        <p class="modal-copy">Not enough check-ins in this window yet — the trend fills in as you log energy.</p>
        <div class="modal-actions"><button class="btn secondary" data-close>Close</button></div>`);
      return;
    }

    const values = points.map((point) => point.value);
    const average = values.reduce((sum, value) => sum + value, 0) / values.length;
    const lowest = Math.min(...values);
    const highest = Math.max(...values);
    const change = values[values.length - 1] - values[0];
    const fmt = (value) => (Number.isInteger(value) ? String(value) : value.toFixed(1));

    openModal(`
      <div class="modal-head">
        <div><div class="eyebrow">Your energy</div><h3 id="modal-title">Last 14 days</h3><p>${points.length} energy check-ins, read from <code>MoodEntry</code> nodes in this graph.</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <div class="trend-chart">${energySparkline(points)}</div>
      <div class="ask-facts trend-facts">
        <div class="ask-fact"><span>Average</span><b>${average.toFixed(1)}<small>of 10</small></b></div>
        <div class="ask-fact"><span>Lowest</span><b>${fmt(lowest)}<small>of 10</small></b></div>
        <div class="ask-fact"><span>Highest</span><b>${fmt(highest)}<small>of 10</small></b></div>
        <div class="ask-fact"><span>Since 14 days ago</span><b>${change >= 0 ? "+" : "−"}${fmt(Math.abs(change))}<small>points</small></b></div>
      </div>
      <p class="modal-note">A trend across check-ins is an observation, not a cause. Evidence is where a pattern gets a window, a sample size and its confounders.</p>
      <div class="modal-actions">
        <button class="btn secondary" data-close>Close</button>
        <button class="btn" id="trend-evidence">Open Evidence →</button>
      </div>`);

    const go = $("#trend-evidence");
    if (go)
      go.addEventListener("click", () => {
        closeModal();
        showPage("evidence");
      });
  }

  function renderEnergyChart(container, daysEl, days) {
    const rows = (days || []).filter((row) => Number.isInteger(row.dayIndex));
    const points = rows
      .map((row, index) => ({ index, value: energyOf(row), date: row.date }))
      .filter((point) => point.value != null);
    if (points.length < 2) {
      container.innerHTML = '<p class="empty" style="padding-top:40px">Not enough energy check-ins yet.</p>';
      if (daysEl) daysEl.innerHTML = "";
      return;
    }

    const W = 600;
    const H = 160;
    const pad = 8;
    const x = (i) => pad + (i / Math.max(1, points.length - 1)) * (W - pad * 2);
    const y = (v) => H - pad - ((v - 1) / 9) * (H - pad * 2);
    const line = points.map((p, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)} ${y(p.value).toFixed(1)}`).join(" ");
    const area = `${line} L${x(points.length - 1).toFixed(1)} ${H - pad} L${x(0).toFixed(1)} ${H - pad} Z`;

    container.innerHTML = `
      <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Energy over time">
        <g stroke="#eeeaf4" stroke-width="1">
          <path d="M0 ${y(10)}H${W}M0 ${y(7)}H${W}M0 ${y(4)}H${W}M0 ${y(1)}H${W}" />
        </g>
        <defs>
          <linearGradient id="energyFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="#a99aef" stop-opacity=".42" />
            <stop offset="1" stop-color="#e8e2ff" stop-opacity=".05" />
          </linearGradient>
        </defs>
        <path d="${area}" fill="url(#energyFill)" />
        <path d="${line}" fill="none" stroke="#7668dc" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
        <g fill="#7668dc" stroke="#fff" stroke-width="3">
          ${points.map((p, i) => `<circle cx="${x(i)}" cy="${y(p.value)}" r="4.2" />`).join("")}
        </g>
      </svg>`;

    if (daysEl) {
      const picks = [0, Math.floor((points.length - 1) / 2), points.length - 1];
      daysEl.innerHTML = picks
        .map((index) => `<span>${esc(fmtShortDate(points[index].date))}</span>`)
        .join("");
    }
  }

  function renderGraphPreview(container) {
    if (!container) return;
    const nodes = [
      { x: 300, y: 92, r: 30, fill: "#7b6cdb", text: "#fff", label: "You" },
      { x: 140, y: 45, r: 22, fill: "#cbbaf5", text: "#51477d", label: "Sleep" },
      { x: 460, y: 42, r: 22, fill: "#f4c8db", text: "#80536a", label: "Mood" },
      { x: 90, y: 142, r: 21, fill: "#c9e0ff", text: "#4e6792", label: "Habits" },
      { x: 505, y: 142, r: 21, fill: "#ffe2c8", text: "#88674f", label: "Activity" },
      { x: 300, y: 164, r: 21, fill: "#d7efe4", text: "#527764", label: "Energy" },
    ];
    container.innerHTML = `
      <svg viewBox="0 0 600 190" role="img" aria-label="Wellness graph preview">
        <g stroke="#c9c1e3" stroke-width="2" fill="none">
          <path d="M300 92L140 45L90 142M300 92L460 42L505 142M300 92L300 164M140 45L460 42M90 142L300 164L505 142" stroke-dasharray="4 5" />
        </g>
        ${nodes
          .map(
            (node) => `
          <circle cx="${node.x}" cy="${node.y}" r="${node.r}" fill="${node.fill}" />
          <text x="${node.x}" y="${node.y + 4}" fill="${node.text}" font-size="10" text-anchor="middle" font-family="Inter, system-ui, sans-serif">${node.label}</text>`
          )
          .join("")}
      </svg>`;
  }

  async function submitCheckin(active, status) {
    if (!active) return;
    let date = active.endDate;
    try {
      const detail =
        state.detail && state.detail.id === active.id
          ? state.detail
          : await api(`/api/experiments/${active.id}`);
      const phase =
        (detail.phasesDetail && detail.phasesDetail[detail.status.includes("baseline") ? "baseline" : "intervention"]) ||
        (detail.phasesDetail && detail.phasesDetail.intervention) ||
        (detail.phasesDetail && detail.phasesDetail.baseline);
      const days = (phase && phase.days) || [];
      if (days.length) date = days[days.length - 1].date;
    } catch (_) {
      /* use endDate */
    }
    try {
      await api(`/api/experiments/${active.id}/checkins`, {
        method: "POST",
        body: JSON.stringify({
          date,
          status,
          adherence: status === "done" ? true : status === "skipped" ? false : null,
        }),
      });
      const note = $("#today-checkin-note") || $("#checkin-note");
      if (note) note.textContent = `Saved ${status} for ${date}.`;
      await loadData();
    } catch (error) {
      const note = $("#today-checkin-note") || $("#checkin-note");
      if (note) note.textContent = `Could not save: ${error.message}`;
    }
  }

  /* ---------------- journal ---------------- */

  function renderJournal() {
    const root = $("#page-journal");
    const data = state.journal;
    const days = (data && data.days) || [];
    if (!days.length) {
      root.innerHTML = `<div class="card"><p class="empty">No journal entries yet. Log a check-in to start.</p></div>`;
      return;
    }

    const phases = Array.from(new Set(days.map((day) => day.phase).filter(Boolean)));
    const habitOptions = Array.from(
      new Set(
        days.flatMap((day) => (day.habits || []).map((item) => item.label || item.type)).filter(Boolean)
      )
    ).sort();
    const filter = { q: "", phase: "all", sleep: false, checkin: false, context: false, habit: "all" };

    root.innerHTML = `
      <div class="journal-head">
        <div>
          <div class="eyebrow">Journal</div>
          <h1>Every day, in one table.</h1>
          <p class="sub">One row per Day node · filter, scan, and open the day in the graph.</p>
        </div>
        <div class="journal-head-actions">
          <span class="pill">${days.length} days</span>
          <button class="btn small" type="button" id="journal-checkin">＋ Check in</button>
        </div>
      </div>

      <div class="journal-shell">
        <aside class="journal-filters">
          <div class="card filter-card">
            <div class="filter-head"><b>Filters</b><button class="link" type="button" id="journal-reset">Reset</button></div>
            <label class="records-search">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="11" cy="11" r="6.4"/><path d="M16 16l4.4 4.4" stroke-linecap="round"/></svg>
              <input id="journal-q" type="search" placeholder="Search days…" autocomplete="off" />
            </label>

            <div class="facet">
              <span class="facet-label">Phase</span>
              <div class="facet-options" id="facet-phase">
                <button type="button" class="on" data-phase="all">All</button>
                ${phases
                  .map(
                    (phase) =>
                      `<button type="button" data-phase="${esc(phase)}">${esc(
                        String(phase).replaceAll("_", " ")
                      )}</button>`
                  )
                  .join("")}
              </div>
            </div>

            <div class="facet">
              <span class="facet-label">Habit</span>
              <select id="facet-habit" class="journal-select">
                <option value="all">Any habit</option>
                ${habitOptions.map((habit) => `<option value="${esc(habit)}">${esc(habit)}</option>`).join("")}
              </select>
            </div>

            <div class="facet">
              <span class="facet-label">Only show</span>
              <label class="facet-check"><input type="checkbox" id="facet-sleep" /> Days with sleep data</label>
              <label class="facet-check"><input type="checkbox" id="facet-checkin" /> Days with a check-in</label>
              <label class="facet-check"><input type="checkbox" id="facet-context" /> Days with context</label>
            </div>

            <div class="filter-foot"><span id="journal-count"></span></div>
          </div>
        </aside>

        <section class="journal-main">
          <div class="journal-tablewrap">
            <table class="journal-table">
              <thead><tr>
                <th>Date</th><th>Phase</th><th>Sleep</th><th>Onset</th><th>Energy</th><th>Stress</th><th>Habits</th><th>Check-in</th><th>Context</th><th></th>
              </tr></thead>
              <tbody id="journal-rows"></tbody>
            </table>
          </div>
        </section>
      </div>`;

    const rows = root.querySelector("#journal-rows");
    const count = root.querySelector("#journal-count");

    const rowHtml = (day) => {
      const habitItems = (day.habits || []).map((item) => item.label || item.type).filter(Boolean);
      const activityItems = (day.activities || []).map((item) => item.type).filter(Boolean);
      const checkins = (day.checkins || []).map((item) => item.status).filter(Boolean);
      const confounders = (day.confounders || [])
        .map((item) => (item.label || item.name || "").replaceAll("_", " "))
        .filter(Boolean);
      const done = checkins.filter((status) => status === "done").length;
      const logged = [...habitItems, ...activityItems];
      const habitHtml = logged.length
        ? logged.slice(0, 2).map((item) => `<span class="chip">${esc(item)}</span>`).join("") +
          (logged.length > 2 ? `<span class="chip more">+${logged.length - 2}</span>` : "")
        : "—";
      const checkHtml = checkins.length
        ? done
          ? `<span class="badge teal">${done} done</span>`
          : `<span class="badge amber">${esc(checkins[0])}</span>`
        : "—";
      const contextHtml = confounders.length
        ? confounders.slice(0, 2).map((item) => `<span class="chip rose">${esc(item)}</span>`).join("") +
          (confounders.length > 2 ? `<span class="chip more">+${confounders.length - 2}</span>` : "")
        : "—";
      return `<tr class="journal-row" data-row="${esc(day.id)}">
          <td class="mono">${esc(day.date)}</td>
          <td>${day.phase ? `<span class="phase-tag">${esc(String(day.phase).replaceAll("_", " "))}</span>` : "—"}</td>
          <td>${day.sleepDuration == null ? "—" : fmtMinutes(day.sleepDuration)}${
            day.sleepQuality == null ? "" : `<small>Q${day.sleepQuality}</small>`
          }</td>
          <td>${day.sleepOnset ? esc(day.sleepOnset) : "—"}</td>
          <td>${day.energy == null ? "—" : `${day.energy}/10`}</td>
          <td>${day.stress == null ? "—" : `${day.stress}/10`}</td>
          <td><div class="cell-chips">${habitHtml}</div></td>
          <td>${checkHtml}</td>
          <td><div class="cell-chips">${contextHtml}</div></td>
          <td><button class="row-expand" type="button" data-expand="${esc(day.id)}" aria-label="Expand day">›</button></td>
        </tr>
        <tr class="journal-detail" data-detail="${esc(day.id)}" hidden><td colspan="10">
          <div class="journal-detail-body">
            <div class="journal-detail-grid">
              <div><span>Sleep</span><b>${day.sleepDuration == null ? "—" : fmtMinutes(day.sleepDuration)}</b><small>${
                day.sleepQuality == null ? "" : `quality ${day.sleepQuality}/10`
              }</small></div>
              <div><span>Onset</span><b>${day.sleepOnset ? esc(day.sleepOnset) : "—"}</b></div>
              <div><span>Energy</span><b>${day.energy == null ? "—" : `${day.energy}/10`}</b></div>
              <div><span>Stress</span><b>${day.stress == null ? "—" : `${day.stress}/10`}</b></div>
            </div>
            <div class="journal-detail-lists">
              <div><span class="eyebrow">Habits &amp; activities</span><div class="cell-chips">${
                logged.map((item) => `<span class="chip">${esc(item)}</span>`).join("") || "—"
              }</div></div>
              <div><span class="eyebrow">Check-ins</span><div class="cell-chips">${
                checkins
                  .map((status) => `<span class="chip ${status === "done" ? "ok" : "warn"}">${esc(status)}</span>`)
                  .join("") || "—"
              }</div></div>
              <div><span class="eyebrow">Context</span><div class="cell-chips">${
                confounders.map((item) => `<span class="chip rose">${esc(item)}</span>`).join("") || "—"
              }</div></div>
            </div>
            <div class="journal-detail-actions"><span class="mono">${esc(day.id)}</span><button class="btn secondary small" type="button" data-journal-day="${esc(day.id)}">Open in graph →</button></div>
          </div>
        </td></tr>`;
    };

    const bindRows = () => {
      rows.querySelectorAll(".journal-row").forEach((row) => {
        row.addEventListener("click", (event) => {
          if (event.target.closest("[data-expand]")) return;
          if (event.target.closest("button")) return;
          const detail = rows.querySelector(`[data-detail="${row.dataset.row}"]`);
          if (!detail) return;
          const open = detail.hidden;
          rows.querySelectorAll(".journal-detail").forEach((item) => {
            item.hidden = true;
          });
          rows.querySelectorAll(".journal-row").forEach((item) => item.classList.remove("selected"));
          detail.hidden = !open;
          row.classList.toggle("selected", open);
        });
      });
      rows.querySelectorAll("[data-expand]").forEach((button) => {
        button.addEventListener("click", () => {
          const row = button.closest(".journal-row");
          if (row) row.click();
        });
      });
      rows.querySelectorAll("[data-journal-day]").forEach((button) => {
        button.addEventListener("click", () => centerNode(button.dataset.journalDay));
      });
    };

    const render = () => {
      const q = filter.q.trim().toLowerCase();
      const list = days.filter((day) => {
        if (filter.phase !== "all" && day.phase !== filter.phase) return false;
        if (filter.sleep && day.sleepDuration == null) return false;
        if (filter.checkin && !(day.checkins || []).length) return false;
        if (filter.context && !(day.confounders || []).length) return false;
        if (filter.habit !== "all") {
          const labels = (day.habits || []).map((item) => item.label || item.type);
          if (!labels.includes(filter.habit)) return false;
        }
        if (q) {
          const hay = [
            day.date,
            ...(day.habits || []).map((item) => item.label || item.type),
            ...(day.activities || []).map((item) => item.type),
            ...(day.confounders || []).map((item) => item.label || item.name),
          ]
            .join(" ")
            .toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });
      rows.innerHTML = list.length
        ? list.map(rowHtml).join("")
        : `<tr><td colspan="10" class="empty" style="padding:24px">No days match these filters.</td></tr>`;
      count.textContent = `${list.length} of ${days.length} days`;
      bindRows();
    };

    const q = root.querySelector("#journal-q");
    q.addEventListener("input", () => {
      filter.q = q.value;
      render();
    });
    root.querySelectorAll("#facet-phase [data-phase]").forEach((button) => {
      button.addEventListener("click", () => {
        filter.phase = button.dataset.phase;
        root.querySelectorAll("#facet-phase button").forEach((item) => item.classList.toggle("on", item === button));
        render();
      });
    });
    const habitSelect = root.querySelector("#facet-habit");
    habitSelect.addEventListener("change", () => {
      filter.habit = habitSelect.value;
      render();
    });
    [
      ["#facet-sleep", "sleep"],
      ["#facet-checkin", "checkin"],
      ["#facet-context", "context"],
    ].forEach(([selector, key]) => {
      const input = root.querySelector(selector);
      input.addEventListener("change", () => {
        filter[key] = input.checked;
        render();
      });
    });
    root.querySelector("#journal-reset").addEventListener("click", () => {
      filter.q = "";
      filter.phase = "all";
      filter.sleep = false;
      filter.checkin = false;
      filter.context = false;
      filter.habit = "all";
      root.querySelector("#journal-q").value = "";
      root.querySelector("#facet-habit").value = "all";
      root.querySelectorAll("#facet-phase button").forEach((item) => item.classList.toggle("on", item.dataset.phase === "all"));
      root.querySelector("#facet-sleep").checked = false;
      root.querySelector("#facet-checkin").checked = false;
      root.querySelector("#facet-context").checked = false;
      render();
    });
    root.querySelector("#journal-checkin").addEventListener("click", () => openCheckinModal());
    render();
  }

  /* ---------------- evidence ---------------- */

  function renderEvidence() {
    const root = $("#page-evidence");
    const p = state.pattern;
    if (!p) {
      root.innerHTML = `<div class="card"><p class="empty">No pattern data.</p></div>`;
      return;
    }
    const deltaOnset = p.deltaOnsetMin;
    const deltaEnergy = p.deltaEnergy;
    const ci =
      p.ciOnset && p.ciOnset.low != null
        ? `likely range ${fmtNumber(p.ciOnset.low)} to ${fmtNumber(p.ciOnset.high)} min`
        : "";
    const next = state.next[0];
    const resultInsight =
      state.insights.find((insight) => String(insight.claimType || "").includes("experiment")) ||
      state.insights[0];
    const nextCard = next
      ? `<div class="card nexttest">
          <div class="cardhead"><div><h3>What to test next</h3><p>An untested hypothesis</p></div><span class="pill indigo">next</span></div>
          <p class="next-statement">${esc(next.statement)}</p>
          <p class="note mt-8">${esc((next.reasons || []).join(" · "))}</p>
          <button class="btn small mt-12" type="button" data-open-hypothesis="${esc(next.id)}">Design this experiment →</button>
        </div>`
      : `<div class="card nexttest"><p class="note">No untested hypothesis yet.</p></div>`;
    const resultCard = resultInsight
      ? `<div class="card resultmini">
          <div class="cardhead"><div><h3>Stored experiment</h3><p>Locked plan, same graph</p></div><span class="badge teal">${esc(resultInsight.status || "stored")}</span></div>
          <p class="note">${esc(resultInsight.summary)}</p>
          <button class="btn secondary small mt-12" type="button" data-go="experiments">Open experiment →</button>
        </div>`
      : `<div class="card resultmini"><p class="note">No experiment result yet.</p></div>`;

    root.innerHTML = `
      <div class="head">
        <div>
          <div class="eyebrow">Your evidence</div>
          <h1>What your data is telling you.</h1>
          <p class="sub">A careful look at one pattern, with the exact days behind it.</p>
        </div>
        <div class="head-actions">
          <button class="btn secondary" type="button" data-go="relate">Query the graph →</button>
          <button class="btn" type="button" data-go="experiments">Turn it into an experiment →</button>
        </div>
      </div>

      <div class="hero">
        <div class="balance">
          <div class="balance-copy">
            <div class="eyebrow">Observed association</div>
            <h2>Afternoon caffeine and sleep.</h2>
            <p>${esc(p.summary)}</p>
            <span class="badge indigo">Association, not proof</span>
          </div>
          <div class="tip">✦ &nbsp; <b>${p.missing} incomplete days</b><br />Missing days are excluded, never scored as zero.</div>
        </div>
        <div class="dailycard">
          <div class="cardtop">The numbers <small>${esc(p.window.startDate)} to ${esc(p.window.endDate)}</small></div>
          <div class="metrics" style="grid-template-columns:1fr 1fr; margin:16px 0 0">
            <div class="metric"><div class="metrichead">Caffeine days</div><div class="value">${p.n.caffeineDays}</div><div class="foot">${p.n.onsetCaffeine} with sleep data</div></div>
            <div class="metric"><div class="metrichead">No caffeine</div><div class="value">${p.n.noCaffeineDays}</div><div class="foot">${p.n.onsetNoCaffeine} with sleep data</div></div>
            <div class="metric"><div class="metrichead">Onset difference</div><div class="value">${deltaOnset == null ? "—" : `${deltaOnset > 0 ? "+" : ""}${fmtNumber(deltaOnset)} min`}</div><div class="foot">${esc(ci)}</div></div>
            <div class="metric"><div class="metrichead">Energy difference</div><div class="value">${deltaEnergy == null ? "—" : `${deltaEnergy > 0 ? "+" : ""}${fmtNumber(deltaEnergy, 1)}`}</div><div class="foot">${deltaEnergy != null && deltaEnergy < 0 ? "Lower with caffeine" : "Higher with caffeine"}</div></div>
          </div>
          <div class="dailyfoot">A comparison in one person's data, not a controlled trial.</div>
        </div>
      </div>

      <div class="honesty-bar">
        <span class="honesty-dot"></span>
        <p><b>Observational, not causal.</b> Travel, illness, late exercise and stress can all move sleep and energy. This association is never turned into a causal claim.</p>
        <span class="badge indigo">association, not proof</span>
      </div>

      <div class="evidence-layout">
        <div class="card path-card">
          <div class="cardhead">
            <div><h3>Your evidence path</h3><p>Every point is a day · hover to inspect, click to pin</p></div>
            <span class="badge">${state.evidence ? state.evidence.days.length : 0} days</span>
          </div>
          <div class="timeline-wrap" id="evidence-timeline"></div>
        </div>
        <div class="evidence-side">
          ${nextCard}
          ${resultCard}
        </div>
      </div>

      <details class="card" id="evidence-records" style="margin-top:14px">
        <summary class="eyebrow" style="cursor:pointer;margin:0">Supporting records</summary>
        <div id="evidence-records-body"></div>
      </details>`;

    if (state.evidence) {
      WellLoopGraph.renderTimeline($("#evidence-timeline"), state.evidence.days);
    }
    const details = $("#evidence-records");
    if (details) {
      details.addEventListener("toggle", () => {
        if (details.open && state.evidence && !$("#evidence-records-body").dataset.rendered) {
          WellLoopGraph.renderEvidenceTable($("#evidence-records-body"), state.evidence.days);
          $("#evidence-records-body").dataset.rendered = "1";
        }
      });
    }
    bindGo(root);
  }

  /* ---------------- experiments ---------------- */

  function renderExperiments() {
    const root = $("#page-experiments");
    const experiments = state.experiments || [];
    const detail = state.detail;

    const list = experiments
      .map(
        (exp) => `
        <button class="exp-item${exp.id === state.selectedId ? " active" : ""}" data-select="${esc(exp.id)}" type="button">
          <div class="row between">
            <h4>${esc(exp.name)}</h4>
            ${statusPill(exp.status)}
          </div>
          <p class="note">${esc(exp.behaviour || "")}</p>
          <div class="row mt-8">
            <span class="badge">${esc(exp.startDate)} to ${esc(exp.endDate)}</span>
            ${exp.result ? `<span class="badge teal">result ${esc(exp.result.status)}</span>` : `<span class="badge amber">no result yet</span>`}
          </div>
        </button>`
      )
      .join("");

    const total = experiments.length;
    const running = experiments.filter((exp) => String(exp.status || "").includes("in_progress")).length;
    const evaluated = experiments.filter((exp) => exp.result).length;
    const checkins = detail && detail.checkins ? detail.checkins.length : 0;
    const adherence =
      detail && detail.result && detail.result.adherenceRate != null
        ? Math.round(detail.result.adherenceRate * 100)
        : null;
    const nextHyp = (state.next || [])[0];
    const plan = state.plan;
    const tested = (plan && plan.tested) || [];
    const recommended = plan && plan.recommended;

    root.innerHTML = `
      <div class="head">
        <div>
          <div class="eyebrow">Your experiments</div>
          <h1>Small experiments, real answers.</h1>
          <p class="sub">One loop: hypothesise, lock the plan, run a baseline, intervene, evaluate.</p>
        </div>
        <button class="btn" type="button" id="new-experiment-cta">＋ &nbsp; New experiment</button>
      </div>

      <div class="exp-kpis">
        <div class="kpi"><span>Experiments</span><b>${total}</b><small>${running} running now</small></div>
        <div class="kpi"><span>Evaluated</span><b>${evaluated}</b><small>with a stored result</small></div>
        <div class="kpi"><span>Check-ins</span><b>${checkins}</b><small>in the selected plan</small></div>
        <div class="kpi"><span>Adherence</span><b>${adherence == null ? "—" : `${adherence}%`}</b><small>selected experiment</small></div>
      </div>

      <div class="pagegrid exp-grid">
        <div class="exp-side">
          <div class="card">
            <div class="cardhead"><div><h3>Your experiments</h3><p>Curiosity, not pressure</p></div><span class="badge">${total}</span></div>
            <div class="exp-list">${list || `<p class="empty">No experiments.</p>`}</div>
          </div>

          ${
            tested.length
              ? `<div class="card exp-learned">
                  <div class="eyebrow">Learning so far</div>
                  <p class="note">${esc((plan && plan.summary) || "")}</p>
                  <div class="plan-list">${tested
                    .map(
                      (item) => `<div class="plan-item">
                        <div class="row between"><b>${esc(item.experimentName)}</b>${
                          item.resultStatus
                            ? `<span class="badge ${item.conclusive ? "teal" : "amber"}">${
                                item.conclusive ? "consistent" : "inconclusive"
                              }</span>`
                            : `<span class="badge amber">running</span>`
                        }</div>
                        <p class="note">${esc(item.conclusion)}</p>
                      </div>`
                    )
                    .join("")}</div>
                </div>`
              : ""
          }

          ${
            recommended
              ? `<div class="card exp-next">
                  <div class="eyebrow">Test next</div>
                  <h3>${esc(recommended.statement)}</h3>
                  <p class="note mt-8">${esc((recommended.reasons || []).join(" · "))}</p>
                  <div class="plan-design">
                    <span><b>${recommended.design.baselineDays}</b> baseline</span>
                    <span><b>${recommended.design.interventionDays}</b> intervention</span>
                    <span><b>${esc(
                      String(recommended.design.primaryOutcome || "").replaceAll("_", " ")
                    )}</b> primary</span>
                  </div>
                  <button class="btn small mt-12" type="button" data-open-hypothesis="${esc(
                    recommended.hypothesisId
                  )}">Design this experiment →</button>
                </div>`
              : nextHyp
                ? `<div class="card exp-next">
                    <div class="eyebrow">What to test next</div>
                    <h3>${esc(nextHyp.statement)}</h3>
                    <p class="note mt-8">${esc((nextHyp.reasons || []).join(" · "))}</p>
                    <button class="btn small mt-12" type="button" data-open-hypothesis="${esc(
                      nextHyp.id
                    )}">Design this experiment →</button>
                  </div>`
                : ""
          }

          <div class="card exp-guide">
            <div class="eyebrow">How it works</div>
            <h3>One loop, five steps</h3>
            <ol>
              <li><b>Hypothesise.</b> Pick one behaviour and one outcome.</li>
              <li><b>Lock the plan.</b> Baseline and intervention lengths are fixed up front.</li>
              <li><b>Check in daily.</b> One tap, stored in the same graph.</li>
              <li><b>Evaluate.</b> Compare the phases and store the result.</li>
              <li><b>Export.</b> Keep or share the PDF report.</li>
            </ol>
          </div>
        </div>

        <div class="detail-stack" id="experiment-detail">${detail ? renderExperimentDetail(detail) : `<div class="card"><p class="empty">Select an experiment.</p></div>`}</div>
      </div>`;

    $$("[data-select]", root).forEach((button) => {
      button.addEventListener("click", () => selectExperiment(button.dataset.select));
    });
    $("#new-experiment-cta").addEventListener("click", () => openNewExperimentModal());
    if (detail) bindExperimentDetail(detail);
    bindGo(root);
  }

  function openNewExperimentModal(hypothesis = "") {
    openModal(`
      <div class="modal-head">
        <div><div class="eyebrow">New experiment</div><h3 id="modal-title">Design a small test</h3><p>Hypothesis, behaviour and a locked plan, stored in the same graph.</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <form id="create-experiment">
        <div class="fields">
          <div class="field full"><label>Name</label><input name="name" required value="Screen curfew" /></div>
          <div class="field full"><label>Hypothesis</label><textarea name="hypothesis" rows="2" required>${esc(
            hypothesis || "Screen time after 22:00 may be associated with later sleep onset."
          )}</textarea></div>
          <div class="field full"><label>Behaviour</label><input name="behaviour" value="No screens after 22:00" /></div>
          <div class="field"><label>Baseline days</label><input type="number" name="baselineDays" value="14" min="1" max="90" /></div>
          <div class="field"><label>Intervention days</label><input type="number" name="interventionDays" value="21" min="1" max="120" /></div>
          <div class="field full"><label>Start date (inside the seeded store)</label><input type="date" name="startDate" value="${defaultStartDate()}" /></div>
          <div class="field full"><label>Confounders</label><input name="confounders" value="travel, illness, late exercise, high stress" /></div>
        </div>
        <div class="modal-actions"><button class="btn secondary" type="button" data-close>Cancel</button><button class="btn" type="submit">Create experiment</button></div>
        <p class="error" id="create-error"></p>
      </form>`);
    const form = $("#modal-box #create-experiment");
    if (form) form.addEventListener("submit", createExperiment);
  }

  const cleanConfounder = (value) => {
    const text = String(value || "")
      .replaceAll("_", " ")
      .replace(/^unusually\s+/i, "")
      .replace(/\s+day$/i, "")
      .trim()
      .toLowerCase();
    return text ? text.charAt(0).toUpperCase() + text.slice(1) : "";
  };

  const joinList = (items) => {
    const list = items.filter(Boolean);
    if (!list.length) return "";
    if (list.length === 1) return list[0];
    return `${list.slice(0, -1).join(", ")} and ${list[list.length - 1]}`;
  };

  function experimentNarrative(detail) {
    const result = detail.result || {};
    const phases = detail.phasesDetail || {};
    const base = phases.baseline || {};
    const inter = phases.intervention || {};
    const deltaOnset = result.deltaOnsetMin;
    const deltaEnergy = result.deltaEnergy;
    const adherence = result.adherenceRate;
    const confounders = Array.from(
      new Set(
        [
          ...(result.confounders || []),
          ...(detail.confounders || []).map((item) => item.label || item.name),
        ].filter(Boolean)
      )
    ).map(cleanConfounder).filter(Boolean);

    const rows = [];

    const baseInt =
      base.meanOnset != null && inter.meanOnset != null
        ? ` (from ${fmtNumber(base.meanOnset)} to ${fmtNumber(inter.meanOnset)} minutes after 10 PM)`
        : "";
    let sleepText;
    if (deltaOnset == null) {
      sleepText = `<b>Sleep:</b> Not enough complete days to compare sleep yet.`;
    } else if (Math.abs(deltaOnset) < 1) {
      sleepText = `<b>Sleep:</b> Sleep onset was about the same during the intervention${baseInt}.`;
    } else {
      sleepText = `<b>Sleep ${deltaOnset < 0 ? "improved" : "got later"}:</b> You fell asleep <b>${fmtNumber(
        Math.abs(deltaOnset)
      )} minutes ${deltaOnset < 0 ? "faster" : "later"}</b> during the intervention${baseInt}.`;
    }
    const ci =
      result.ciLow == null || result.ciHigh == null
        ? ""
        : `likely range ${fmtNumber(result.ciLow)} to ${fmtNumber(result.ciHigh)} min`;
    rows.push(
      `<li><span class="result-dot sleep"></span><div>${sleepText}${ci ? `<small>${esc(ci)}</small>` : ""}</div></li>`
    );

    let energyText;
    if (deltaEnergy == null) {
      energyText = `<b>Next-day energy:</b> Not enough data for a comparison.`;
    } else if (Math.abs(deltaEnergy) < 0.05) {
      energyText = `<b>Next-day energy:</b> About the same as baseline.`;
    } else {
      const means =
        base.meanEnergy != null && inter.meanEnergy != null
          ? ` (from ${fmtNumber(base.meanEnergy, 1)} to ${fmtNumber(inter.meanEnergy, 1)})`
          : "";
      energyText = `<b>Next-day energy:</b> ${deltaEnergy > 0 ? "Improved" : "Lowered"}${
        Math.abs(deltaEnergy) < 1 ? " slightly" : ""
      } by <b>${fmtNumber(Math.abs(deltaEnergy), 1)} points</b>${means}.`;
    }
    rows.push(`<li><span class="result-dot energy"></span><div>${energyText}</div></li>`);

    const done = inter.adherence && inter.adherence.done;
    const skipped = inter.adherence && inter.adherence.skipped;
    const unknown = inter.adherence && inter.adherence.unknown;
    const adherenceText =
      adherence == null
        ? `<b>Adherence:</b> No check-ins were logged for the intervention window.`
        : `<b>Adherence:</b> You followed the intervention <b>${Math.round(adherence * 100)}%</b> of the time.`;
    const adherenceDetail =
      done != null ? `<small>done ${done}, skipped ${skipped || 0}, unknown ${unknown || 0}</small>` : "";
    rows.push(
      `<li><span class="result-dot adherence"></span><div>${adherenceText}${adherenceDetail}</div></li>`
    );

    const factorsText = confounders.length
      ? `<b>Other factors:</b> ${esc(joinList(confounders))} may have influenced the results.`
      : `<b>Other factors:</b> No confounders were flagged in this window.`;
    rows.push(`<li><span class="result-dot factors"></span><div>${factorsText}</div></li>`);

    let overall;
    if (result.status === "inconclusive") {
      overall =
        "There is not enough clean data for a confident conclusion yet. Keep logging, or extend the intervention window.";
    } else if (deltaOnset == null && deltaEnergy == null) {
      overall = "Evaluate when the intervention window has enough complete days.";
    } else {
      const parts = [];
      if (deltaOnset != null && deltaOnset < 0) parts.push("helped you fall asleep faster");
      else if (deltaOnset != null && deltaOnset > 0) parts.push("did not help sleep timing");
      if (deltaEnergy != null && deltaEnergy > 0.05) parts.push("with a small improvement in next-day energy");
      else if (deltaEnergy != null && deltaEnergy < -0.05) parts.push("with lower next-day energy");
      const conf = confounders.length ? " However, other factors may also have affected the results." : "";
      overall = `The intervention appears to have ${parts.join(", ") || "produced a result stored in the graph"}.${conf}`;
    }

    return `<ul class="result-lines">${rows.join("")}</ul>
      <div class="result-overall"><span>Overall</span><p>${esc(overall)}</p></div>`;
  }

  function openPdfPreview(detail) {
    const id = encodeURIComponent(detail.id);
    openModal(
      `
      <div class="modal-head">
        <div><div class="eyebrow">PDF report</div><h3 id="modal-title">${esc(detail.name)}</h3><p>Charts, the phase table and every day behind the result. Scroll to read.</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <p class="modal-note">The preview uses your browser's PDF viewer. If it stays blank, <a href="/api/export/experiment/${id}.pdf" target="_blank" rel="noreferrer">open it in a new tab</a> or download it below.</p>
      <div class="pdf-preview"><iframe title="PDF report preview" src="/api/export/experiment/${id}.pdf"></iframe></div>
      <div class="modal-actions">
        <a class="btn secondary" href="/api/export/experiment/${id}.csv" download>CSV</a>
        <a class="btn secondary" href="/api/export/experiment/${id}.md" target="_blank" rel="noreferrer">Markdown</a>
        <a class="btn" href="/api/export/experiment/${id}.pdf?download=1" download>Download PDF</a>
      </div>`,
      { wide: true }
    );
  }

  function renderExperimentDetail(detail) {
    const result = detail.result || {};
    const plan = detail.plan || {};

    return `
      <div class="card accent">
        <div class="row between">
          <div>
            <div class="eyebrow">Experiment</div>
            <h3 style="font-size:20px">${esc(detail.name)}</h3>
            <p class="note">${esc(detail.behaviour || "")} · ${esc(detail.startDate)} to ${esc(detail.endDate)}</p>
          </div>
          ${statusPill(detail.status)}
        </div>
        <div class="row mt-12">
          <span class="badge">plan locked ${esc((plan.lockedAt || detail.lockedAt || "").slice(0, 10))}</span>
          <span class="badge">at least ${esc(plan.minN ?? "—")} nights</span>
          <span class="badge">primary ${esc(detail.primaryOutcome || "sleep_onset_min")}</span>
        </div>
        <div class="eyebrow mt-16">Phase comparison</div>
        <div id="phase-comparison"></div>
      </div>

      <div class="card result-card">
        <div class="row between">
          <div>
            <div class="eyebrow">Result</div>
            <h3 style="font-size:19px">${esc(
              result.status === "evaluated"
                ? "Evaluated"
                : result.status === "inconclusive"
                  ? "Inconclusive"
                  : "Not evaluated"
            )}</h3>
          </div>
          ${result.status ? statusPill(result.status) : ""}
        </div>
        ${
          result.status
            ? experimentNarrative(detail)
            : `<p class="note mt-8">Evaluate when the intervention window has enough complete days.</p>`
        }
        <div class="result-adherence">
          <div class="eyebrow">Adherence over time</div>
          <div id="adherence"></div>
        </div>
        <div class="row mt-12">
          <button class="btn small" id="evaluate" type="button">Evaluate now</button>
          <button class="btn secondary small" id="daily-checkin" type="button">Daily check-in</button>
          <button class="btn secondary small" id="focus-experiment" type="button">Focus in graph</button>
        </div>
        <p class="error" id="evaluate-error"></p>
      </div>

      <div class="card export-card">
        <div class="cardhead">
          <div><h3>Take this with you</h3><p>A report you can keep or share</p></div>
          <span class="pill derived">PDF · MD · CSV · JSON</span>
        </div>
        <p class="note">Download a <b>PDF report</b> with a sleep-onset chart, the phase table and every day behind the result. Use Markdown or CSV when you want to keep working in your own notes or a spreadsheet.</p>
        <div class="export-actions">
          <button class="btn" id="preview-pdf" type="button">Preview PDF</button>
          <a class="btn secondary" href="/api/export/experiment/${encodeURIComponent(detail.id)}.pdf?download=1" download>Download PDF</a>
          <a class="btn secondary" href="/api/export/experiment/${encodeURIComponent(detail.id)}.md" target="_blank" rel="noreferrer">Markdown</a>
          <a class="btn secondary" href="/api/export/experiment/${encodeURIComponent(detail.id)}.csv" download>CSV</a>
          <a class="btn secondary" href="/api/export/experiment/${encodeURIComponent(detail.id)}.json" download>JSON</a>
        </div>
        <div class="export-use">
          <div class="eyebrow">What to do with it</div>
          <ul>
            <li>Share it with a clinician, coach or friend when you talk about sleep and energy.</li>
            <li>Keep it as a dated record, then re-export after more days to compare like with like.</li>
            <li>Bring the CSV into a spreadsheet if you want to check the numbers yourself.</li>
          </ul>
        </div>
      </div>`;
  }

  function bindExperimentDetail(detail) {
    WellLoopGraph.renderPhaseComparison($("#phase-comparison"), detail);
    WellLoopGraph.renderAdherence($("#adherence"), detail.checkins || []);

    const evaluate = $("#evaluate");
    if (evaluate) {
      evaluate.addEventListener("click", async () => {
        evaluate.disabled = true;
        try {
          const result = await api(`/api/experiments/${encodeURIComponent(detail.id)}/evaluate`, {
            method: "POST",
          });
          toast("Evaluation stored");
          openResultModal(result, detail.name, detail.id);
          await loadData();
        } catch (error) {
          $("#evaluate-error").textContent = error.message;
        } finally {
          evaluate.disabled = false;
        }
      });
    }

    const previewPdf = $("#preview-pdf");
    if (previewPdf) previewPdf.addEventListener("click", () => openPdfPreview(detail));

    const focus = $("#focus-experiment");
    if (focus) {
      focus.addEventListener("click", () => centerNode(detail.id));
    }

    const daily = $("#daily-checkin");
    if (daily) {
      daily.addEventListener("click", () => openCheckinModal(detail.id));
    }
  }

  async function selectExperiment(id) {
    state.selectedId = id;
    try {
      state.detail = await api(`/api/experiments/${encodeURIComponent(id)}`);
    } catch (_) {
      state.detail = null;
    }
    renderExperiments();
    if (state.graphView) state.graphView.select(id);
  }

  function defaultStartDate() {
    const maxDate = (state.minmax && state.minmax.maxDate) || "2026-12-10";
    const d = new Date(maxDate + "T00:00:00");
    d.setDate(d.getDate() - 34);
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
  }

  function prefillExperiment(hypothesis) {
    showPage("experiments");
    openNewExperimentModal(hypothesis || "");
  }

  async function createExperiment(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const error = $("#create-error");
    error.textContent = "";
    try {
      const created = await api("/api/experiments", {
        method: "POST",
        body: JSON.stringify({
          name: data.get("name"),
          hypothesis: data.get("hypothesis"),
          behaviour: data.get("behaviour"),
          baselineDays: Number(data.get("baselineDays")),
          interventionDays: Number(data.get("interventionDays")),
          startDate: data.get("startDate") || null,
          confounders: String(data.get("confounders") || "")
            .split(",")
            .map((value) => value.trim())
            .filter(Boolean),
        }),
      });
      state.selectedId = created.id;
      closeModal();
      toast("Experiment created");
      await loadData();
      showPage("experiments");
    } catch (err) {
      error.textContent = err.message;
    }
  }

  /* ---------------- relate ---------------- */

  function schemaMapHtml(labels) {
    const counts = Object.fromEntries((labels || []).map((row) => [row.label, row.count]));
    const column = (title, names) =>
      `<div class="schema-col"><h4>${esc(title)}</h4>${names
        .map(
          (name) =>
            `<button type="button" class="schema-chip" data-schema-label="${esc(name)}"><span>${esc(
              name
            )}</span><b>${counts[name] ?? 0}</b></button>`
        )
        .join("")}</div>`;
    const edges = [
      ["Person", "HAS_DAY", "Day"],
      ["Day", "HAS_SLEEP", "SleepSession"],
      ["Day", "HAS_HABIT", "HabitEvent"],
      ["Day", "HAS_MOOD", "MoodEntry"],
      ["CheckIn", "FOR_DAY", "Day"],
      ["Day", "NEXT_DAY", "Day"],
      ["Experiment", "HAS_PHASE", "ExperimentPhase"],
      ["ExperimentPhase", "INCLUDES_DAY", "Day"],
      ["Experiment", "HAS_RESULT", "ExperimentResult"],
      ["ExperimentResult", "DERIVED_FROM", "EvidenceWindow"],
      ["EvidenceWindow", "CONTAINS", "Day"],
      ["Insight", "SUPPORTED_BY", "EvidenceWindow"],
      ["Experiment", "TESTS", "Hypothesis"],
      ["Insight", "GENERATED_FROM", "Hypothesis"],
      ["Confounder", "AFFECTS", "ExperimentPhase"],
    ];
    return `<div class="schema-map">
        ${column("Daily context", ["Person", "Day", "SleepSession", "HabitEvent", "MoodEntry", "ActivitySession", "CheckIn", "CoverageWindow"])}
        ${column("Experiment", ["Experiment", "ExperimentPhase", "AnalysisPlan", "ExperimentResult"])}
        ${column("Evidence", ["Insight", "Hypothesis", "EvidenceWindow", "Confounder", "DataSource"])}
      </div>
      <div class="schema-edges">${edges
        .map(
          ([from, type, to]) =>
            `<span class="schema-edge"><b>${esc(from)}</b><i>${esc(type)}</i><b>${esc(to)}</b></span>`
        )
        .join("")}</div>`;
  }

  function highlightLabel(label) {
    const ids = (state.graph?.nodes || []).filter((node) => node.label === label).map((node) => String(node.id));
    if (!ids.length) {
      toast(`No ${label} nodes in this graph.`);
      return;
    }
    openRelateGraph(ids, `${label} · ${ids.length} nodes`);
    toast(`${label}: ${ids.length} nodes highlighted`);
  }

  function openPrivacyModal() {
    openModal(`
      <div class="modal-head">
        <div><div class="eyebrow">Boundary</div><h3 id="modal-title">Privacy &amp; limits</h3><p>What this demo is, and what it is not.</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <ul class="modal-list">
        <li><b>Single file.</b> One <code>.rl</code> store; there is no server to deploy and no cloud account.</li>
        <li><b>Synthetic.</b> The demo store contains no real person. Judges can inspect every node.</li>
        <li><b>No auth or encryption.</b> Relate is embedded and single-process. Wellness data deserves protection; this demo does not claim it.</li>
        <li><b>Not medical.</b> Associations and experiment results are self-observation, not diagnosis or treatment.</li>
        <li><b>Read-only AI.</b> The MCP surface can read the graph and cannot write to it.</li>
      </ul>
      <div class="modal-actions"><button class="btn" data-close>Got it</button></div>`);
  }

  function pathNodeLabel(node) {
    const props = node.props || {};
    if (node.label === "Day") return `Day · ${props.date || ""}`;
    if (node.label === "HabitEvent") return `Habit · ${props.label || props.type || ""} · ${props.time || ""}`;
    if (node.label === "SleepSession") return `Sleep · ${props.onsetTime || ""}`;
    if (node.label === "MoodEntry") return `Mood · energy ${props.energy ?? ""}`;
    return `${node.label} · ${props.name || props.id || node.id}`;
  }

  function bindPathExplorer() {
    const from = $("#path-from");
    const to = $("#path-to");
    if (!from || !to) return;
    const wanted = [
      "Person",
      "Day",
      "HabitEvent",
      "SleepSession",
      "MoodEntry",
      "Experiment",
      "ExperimentPhase",
      "ExperimentResult",
      "Insight",
      "EvidenceWindow",
      "Hypothesis",
    ];
    const nodes = (state.graph?.nodes || []).filter(
      (node) => wanted.includes(node.label) && node.props && node.props.id
    );
    const groups = new Map();
    nodes.forEach((node) => {
      if (!groups.has(node.label)) groups.set(node.label, []);
      groups.get(node.label).push(node);
    });
    const options = Array.from(groups.entries())
      .map(
        ([label, list]) =>
          `<optgroup label="${esc(label)}">${list
            .map((node) => `<option value="${esc(node.props.id)}">${esc(pathNodeLabel(node))}</option>`)
            .join("")}</optgroup>`
      )
      .join("");
    from.innerHTML = options;
    to.innerHTML = options;
    from.value = nodes.some((node) => node.props.id === "exp-caffeine-2pm")
      ? "exp-caffeine-2pm"
      : from.options[0]?.value || "";
    to.value = nodes.some((node) => node.props.id === "insight-caffeine-sleep-energy")
      ? "insight-caffeine-sleep-energy"
      : to.options[to.options.length - 1]?.value || "";

    $("#path-run").addEventListener("click", async () => {
      const result = $("#path-result");
      const a = from.value;
      const b = to.value;
      if (!a || !b) return;
      result.innerHTML = `<p class="note">Finding a path…</p>`;
      try {
        const data = await api(
          `/api/relate/path?from_id=${encodeURIComponent(a)}&to_id=${encodeURIComponent(b)}`
        );
        if (!data.found || !(data.nodes || []).length) {
          result.innerHTML = `<p class="note">No path found between those nodes.</p>`;
          return;
        }
        result.innerHTML = `<div class="path-chips">${data.nodes
          .map(
            (node, index) =>
              `${index ? '<span class="path-arrow">→</span>' : ""}<span class="path-chip"><b>${esc(
                node.label
              )}</b>${esc(String(node.name ?? "").slice(0, 30))}</span>`
          )
          .join("")}</div>
          <p class="note mt-8">${data.rels.length} hops · ${data.ms} ms · ${esc(
            (data.rels || []).map((rel) => rel.type).join(" → ")
          )}</p>`;
        const ids = data.nodes.map((node) => String(node.id));
        openRelateGraph(ids, `Shortest path · ${data.rels.length} hops`);
        toast(`${ids.length} nodes in the path`);
      } catch (error) {
        result.innerHTML = `<p class="error">${esc(error.message)}</p>`;
      }
    });
  }

  function bindSemanticSearch() {
    const form = $("#semantic-form");
    const input = $("#semantic-q");
    const results = $("#semantic-results");
    if (!form || !input || !results) return;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const query = input.value.trim();
      if (!query) return;
      results.innerHTML = `<p class="note">Searching…</p>`;
      try {
        const rows = await api(`/api/semantic?q=${encodeURIComponent(query)}&limit=6`);
        if (!rows.length) {
          results.innerHTML = `<p class="note">No close matches.</p>`;
          return;
        }
        results.innerHTML = `<div class="semantic-list">${rows
          .map((row) => {
            const nodeId = state.nodeLookup.get(String(row.id)) || "";
            const outcome = row.outcomeDays
              ? `${row.outcomeDays} nights · ${fmtClock(row.outcomeOnset)} mean onset`
              : "";
            return `<button type="button" class="semantic-item" data-semantic-id="${esc(nodeId)}">
              <span class="semantic-label">${esc(row.label || "HabitEvent")}</span>
              <span class="semantic-meta">${esc(
                [
                  [row.notes, row.time].filter(Boolean).join(" · ") || row.type || "",
                  outcome,
                ]
                  .filter(Boolean)
                  .join(" · ")
              )}</span>
              <b>${Number(row.score).toFixed(2)}</b>
            </button>`;
          })
          .join("")}</div><p class="note mt-8">Score = cosine similarity between 256-dimension hashed-trigram vectors (offline and deterministic). It catches shared wording such as “walk” and “evening walk”; it is not a pretrained semantic model, so it will miss unrelated synonyms.</p>`;
        $$("[data-semantic-id]", results).forEach((button) => {
          if (!button.dataset.semanticId) return;
          button.addEventListener("click", () => {
            const ids = expandWithNeighbors([button.dataset.semanticId]);
            openRelateGraph(ids, "Semantic matches");
            toast(`${ids.length} nodes highlighted`);
          });
        });
      } catch (error) {
        results.innerHTML = `<p class="error">${esc(error.message)}</p>`;
      }
    });
  }

  function askFacts(facts) {
    if (!facts || !facts.length) return "";
    return `<div class="ask-facts">${facts
      .map(
        (fact) => `<div class="ask-fact"><span>${esc(fact.label)}</span><b>${esc(fact.value)}</b>${
          fact.sub ? `<small>${esc(fact.sub)}</small>` : ""
        }</div>`
      )
      .join("")}</div>`;
  }

  function askTable(table) {
    if (!table || !table.rows || !table.rows.length) return "";
    return `<div class="ask-tablewrap"><table class="ask-table">
      <thead><tr>${table.columns.map((column) => `<th>${esc(column)}</th>`).join("")}</tr></thead>
      <tbody>${table.rows
        .map((row) => `<tr>${row.map((cell) => `<td>${esc(cell)}</td>`).join("")}</tr>`)
        .join("")}</tbody>
    </table></div>`;
  }

  function renderAskResult(data) {
    const result = $("#ask-result");
    if (!result) return;
    const paragraphs = String(data.answer || "")
      .split(/\n\n+/)
      .map((paragraph) => `<p>${esc(paragraph)}</p>`)
      .join("");
    const nodes = data.nodeIds || [];
    const queries = data.queries || [];
    const llm = data.llm || {};
    const llmBlock = llm.used
      ? `<div class="ask-llm"><span class="eyebrow">Rewritten by ${esc(llm.provider)} · ${esc(
          llm.model
        )}</span><p>${esc(llm.text)}</p><small>Rewrites the deterministic result only. It adds no new facts.</small></div>`
      : `<p class="ask-llm-off">Deterministic answer.${
          llm.reason ? ` OpenCode LLM unavailable — ${esc(llm.reason)}` : " OpenCode LLM not configured."
        }</p>`;
    result.hidden = false;
    result.innerHTML = `
      <div class="ask-answer">
        <div class="ask-answer-head">
          <div><span class="badge indigo">${esc(data.intentLabel || "Investigation")}</span><h3>${esc(
            data.title || "Answer"
          )}</h3></div>
          <span class="mono">${data.ms} ms</span>
        </div>
        <div class="ask-prose">${paragraphs || `<p>${esc(data.answer || "")}</p>`}</div>
        ${askFacts(data.facts)}
        ${askTable(data.table)}
        <div class="ask-actions">
          ${
            nodes.length
              ? `<button class="btn secondary small" type="button" id="ask-graph">Highlight ${nodes.length} node${
                  nodes.length === 1 ? "" : "s"
                } in graph →</button>`
              : ""
          }
          <span class="note">${queries.length} read-only ${
            queries.length === 1 ? "query" : "queries"
          } · exact Cypher and timing below</span>
        </div>
        <div class="ask-queries">${queries
          .map(
            (query, index) => `
          <details class="ask-query"${index === 0 ? " open" : ""}>
            <summary><b>${esc(query.label || "Query")}</b><span>${query.rowCount} rows · ${
              query.ms
            } ms</span></summary>
            <pre>${esc(query.cypher)}</pre>
          </details>`
          )
          .join("")}</div>
        ${llmBlock}
      </div>`;
    const graph = $("#ask-graph");
    if (graph)
      graph.addEventListener("click", () => {
        const lookup = state.nodeLookup || new Map();
        const seeds = nodes.map((id) => lookup.get(String(id)) || String(id));
        const ids = expandWithNeighbors(seeds);
        openRelateGraph(ids, "Ask the graph");
        toast(`${ids.length} nodes highlighted`);
      });
  }

  function renderAgentResult(data) {
    const result = $("#ask-result");
    if (!result) return;
    const answer = data.answer || {};
    const claims = data.claims || [];
    const kinds = [...new Set(claims.map((claim) => claim.kind))];
    const steps = (data.steps || [])
      .map((step) => `${step.ok ? "ok " : "err"} ${step.tool} ${step.ms == null ? "" : step.ms + " ms"}`)
      .join("\n");
    const count = (value) => {
      if (value == null) return "—";
      if (typeof value === "object") return String(Object.values(value).reduce((sum, item) => sum + Number(item || 0), 0));
      return String(value);
    };
    result.hidden = false;
    result.innerHTML = `
      <div class="ask-answer">
        <div class="ask-answer-head">
          <div>
            <span class="badge indigo">${esc(data.framework || "agent")}${kinds.length ? " · " + esc(kinds.join(" + ")) : ""}</span>
            <h3>${esc(answer.title || "Investigation")}</h3>
          </div>
          <span class="mono">${data.budget ? data.budget.stepsUsed : 0} tools · ${Math.round(data.ms || 0)} ms</span>
        </div>
        <div class="ask-prose"><p>${esc(answer.summary || "")}</p></div>
        ${
          claims.length
            ? `<div class="ask-facts">${claims
                .map(
                  (claim) => `<div class="ask-fact"><span>${esc(claim.kind)}</span><b>${esc(
                    claim.nText || count(claim.n)
                  )}</b><small>${esc(
                    (claim.sources || []).length ? `${claim.sources.length} source dates` : "no source dates"
                  )}</small></div>`
                )
                .join("")}</div>`
            : ""
        }
        <div class="ask-prose"><p><b>What this does not show.</b> ${esc((answer.limits || []).join(" · "))}</p></div>
        <p class="note">${esc(answer.next || "")}</p>
        ${
          answer.proposal
            ? `<div class="proposal-box">
                <div class="proposal-head"><b>${esc(answer.proposal.name || "Experiment proposal")}</b><span class="pill derived">pending approval</span></div>
                <p class="note">Nothing is created until you approve. Approving creates the experiment with the plan locked as drafted.</p>
                <div class="row mt-8">
                  <button class="btn small" type="button" id="proposal-approve" data-proposal="${esc(
                    answer.proposal.id
                  )}">Approve and create</button>
                  <button class="btn secondary small" type="button" id="proposal-reject" data-proposal="${esc(
                    answer.proposal.id
                  )}">Not now</button>
                </div>
                <p class="note" id="proposal-status"></p>
              </div>`
            : ""
        }
        <details class="ask-query"><summary><b>Tool trace</b><span>${(data.steps || []).length} calls</span></summary><pre>${esc(
          steps
        )}</pre></details>
      </div>`;

    const approve = $("#proposal-approve");
    if (approve)
      approve.addEventListener("click", async () => {
        approve.disabled = true;
        const note = $("#proposal-status");
        try {
          const created = await api(
            `/api/agent/proposals/${encodeURIComponent(approve.dataset.proposal)}/approve`,
            { method: "POST", body: "{}" }
          );
          if (note)
            note.textContent = `Created ${created.experimentId || "the experiment"}. Open Experiments to see the locked plan.`;
        } catch (error) {
          if (note) note.textContent = error.message;
          approve.disabled = false;
        }
      });
    const reject = $("#proposal-reject");
    if (reject)
      reject.addEventListener("click", async () => {
        reject.disabled = true;
        const note = $("#proposal-status");
        try {
          await api(`/api/agent/proposals/${encodeURIComponent(reject.dataset.proposal)}/reject`, {
            method: "POST",
            body: JSON.stringify({ reason: "not now" }),
          });
          if (note) note.textContent = "Proposal dismissed. Nothing was created.";
        } catch (error) {
          if (note) note.textContent = error.message;
          reject.disabled = false;
        }
      });
  }

  function bindAsk() {
    const form = $("#ask-form");
    const input = $("#ask-q");
    const suggestions = $("#ask-suggestions");
    if (!form || !input) return;
    let loadingTicker = null;

    const run = async (question, intent) => {
      const text = String(question || "").trim();
      if (!text) {
        input.focus();
        return;
      }
      input.value = text;
      // Suggestion chips carry an intent (fast, curated). Free text goes to the
      // investigation agent, which picks and sequences the tools itself.
      const usesAgent = !intent;
      const result = $("#ask-result");
      const button = form.querySelector('button[type="submit"]');
      const label = button ? button.textContent : "";
      if (button) {
        button.disabled = true;
        button.textContent = usesAgent ? "Investigating…" : "Reading…";
      }
      if (result) {
        result.hidden = false;
        const startedAt = Date.now();
        const title = usesAgent ? "Planning an investigation…" : "Reading the graph…";
        const detail = usesAgent
          ? "Selecting read-only tools, then computing the answer"
          : "Running read-only Cypher and computing the answer";
        result.innerHTML = `
          <div class="ask-loading" role="status" aria-live="polite">
            <span class="spinner" aria-hidden="true"></span>
            <div>
              <b>${title}</b>
              <small id="ask-loading-note">${detail} · 0s</small>
            </div>
          </div>`;
        result.scrollIntoView({ behavior: "smooth", block: "start" });
        loadingTicker = setInterval(() => {
          const note = $("#ask-loading-note");
          if (note) {
            const seconds = Math.max(1, Math.round((Date.now() - startedAt) / 1000));
            note.textContent = `${detail} · ${seconds}s`;
          }
        }, 400);
      }
      try {
        const data = usesAgent
          ? await api("/api/agent/investigate", {
              method: "POST",
              body: JSON.stringify({ question: text }),
            })
          : await api("/api/ask", {
              method: "POST",
              body: JSON.stringify({ question: text, intent }),
            });
        if (usesAgent) renderAgentResult(data);
        else renderAskResult(data);
        if (result) result.scrollIntoView({ behavior: "smooth", block: "start" });
      } catch (error) {
        if (result) result.innerHTML = `<p class="error">${esc(error.message)}</p>`;
      } finally {
        if (loadingTicker) {
          clearInterval(loadingTicker);
          loadingTicker = null;
        }
        if (button) {
          button.disabled = false;
          button.textContent = label || "Ask →";
        }
      }
    };

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      run(input.value, null);
    });

    api("/api/ask/suggestions")
      .then((items) => {
        if (!suggestions) return;
        suggestions.innerHTML = items
          .map(
            (item) => `<button type="button" class="ask-chip" data-ask-q="${esc(
              item.question
            )}" data-ask-intent="${esc(item.intent)}">${esc(item.question)}</button>`
          )
          .join("");
        suggestions.querySelectorAll("[data-ask-q]").forEach((button) => {
          button.addEventListener("click", () => run(button.dataset.askQ, button.dataset.askIntent));
        });
      })
      .catch(() => {
        if (suggestions) suggestions.innerHTML = "";
      });
  }

  function openImportModal() {
    openModal(`
      <div class="modal-head">
        <div><div class="eyebrow">Import</div><h3 id="modal-title">Bring your own days</h3><p>Merge sleep, mood, habits and activity into the same graph.</p></div>
        <button class="modal-x" data-close aria-label="Close">×</button>
      </div>
      <p class="modal-copy">Choose a CSV or JSON file. Templates: <a href="/import-template.json" download>JSON</a> · <a href="/samples/import-sample.csv" download>CSV</a>. Dates must be <code>YYYY-MM-DD</code>; habits and activity are separated by <code>;</code>.</p>
      <div class="field" style="margin-bottom:12px"><label>CSV or JSON file</label><input type="file" id="import-file" accept=".csv,.json,text/csv,application/json" /></div>
      <button class="btn secondary small" id="import-sample" type="button">Load the bundled 10-day sample →</button>
      <div class="modal-note">This writes to the current <code>${esc(dbLabel(state.health?.db || "examples/demo.rl"))}</code> store. The demo data stays; your days join the same timeline.</div>
      <div class="modal-actions"><button class="btn secondary" data-close>Cancel</button><button class="btn" id="import-run" disabled>Import</button></div>
      <p class="error" id="import-error"></p>`);
    const file = $("#import-file");
    const run = $("#import-run");
    if (!file || !run) return;

    const doImport = async (payload) => {
      run.disabled = true;
      run.textContent = "Importing…";
      try {
        const result = await api("/api/import", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        closeModal();
        toast(`Imported ${result.imported} days`);
        await loadData();
      } catch (error) {
        $("#import-error").textContent = error.message;
        run.disabled = false;
        run.textContent = "Import";
      }
    };

    file.addEventListener("change", () => {
      run.disabled = !file.files.length;
    });
    run.addEventListener("click", async () => {
      const chosen = file.files[0];
      if (!chosen) return;
      const text = await chosen.text();
      const isCsv = /\.csv$/i.test(chosen.name) || !text.trim().startsWith("{");
      if (isCsv) {
        await doImport({ csv: text, displayName: "Imported CSV" });
        return;
      }
      try {
        await doImport(JSON.parse(text));
      } catch (error) {
        $("#import-error").textContent = `That file is not valid JSON: ${error.message}`;
      }
    });
    const sample = $("#import-sample");
    if (sample)
      sample.addEventListener("click", async () => {
        try {
          const response = await fetch("/samples/import-sample.json");
          await doImport(await response.json());
        } catch (error) {
          $("#import-error").textContent = error.message;
        }
      });
  }

  function renderRelate() {
    const root = $("#page-relate");
    state.relateGraphView = null;
    const labels = state.schema || [];
    const relCounts = {};
    (state.graph?.links || []).forEach((link) => {
      relCounts[link.type] = (relCounts[link.type] || 0) + 1;
    });
    const rels = Object.entries(relCounts).sort((a, b) => b[1] - a[1]);
    const propCounts = {};
    (state.graph?.nodes || []).forEach((node) =>
      Object.keys(node.props || {}).forEach((key) => {
        propCounts[key] = (propCounts[key] || 0) + 1;
      })
    );
    const props = Object.entries(propCounts).sort((a, b) => b[1] - a[1]);
    const storeLabel = dbLabel(state.health ? state.health.db : "examples/demo.rl");

    const bars = (rows) => {
      const max = Math.max(1, ...rows.map((row) => row.count));
      return `<div class="schema-list">${rows
        .map(
          (row) => `<div class="schema-row">
            <span class="schema-name">${esc(row.name)}</span>
            <span class="schema-bar"><i style="width:${Math.max(6, (row.count / max) * 100)}%"></i></span>
            <b>${row.count}</b>
          </div>`
        )
        .join("")}</div>`;
    };

    const schemaFor = (tab) => {
      if (tab === "rels") {
        return bars(rels.map(([name, count]) => ({ name, count })));
      }
      if (tab === "props") {
        return bars(props.map(([name, count]) => ({ name, count })));
      }
      return bars(labels.map((row) => ({ name: row.label, count: row.count })));
    };

    root.innerHTML = `
      <div class="relate-top">
        <div class="relate-title">
          <h1>The graph underneath.</h1>
          <span class="relate-sub">One local Relate store · daily context, experiment lifecycle and evidence chain</span>
        </div>
        <div class="relate-actions">
          <span class="pill derived">Relate ${esc(state.health?.relate || "")}</span>
          <button class="btn small secondary" type="button" id="import-data-cta">Import</button>
          <button class="btn small secondary" type="button" data-go="run">Run queries</button>
          <a class="btn small secondary" href="/demo/wellloop-3d.html" target="_blank" rel="noreferrer">3D</a>
          <button class="btn small" type="button" data-go="graph">Open graph →</button>
        </div>
      </div>

      <div class="relate-meta">
        <span><b>${state.health ? state.health.nodes : "—"}</b> nodes</span>
        <span><b>${state.health ? state.health.relationships : "—"}</b> relationships</span>
        <span><b>${labels.length}</b> labels</span>
        <span><b>${rels.length}</b> types</span>
        <span class="mono">${esc(storeLabel)}</span>
      </div>

      <div class="relate-split" id="relate-split">
        <div class="relate-main">
        <div class="relate-layout">
        <div class="card console-card ask-card" id="ask-card">
          <div class="console-head">
            <div>
              <div class="eyebrow">Ask the graph</div>
              <h2>Question in, evidence out.</h2>
              <p>One box for both. <b>Ask</b> returns the answer, the evidence and the model's prose; <b>Cypher</b> shows the same model's query, lets you edit it, and runs it read-only against <code>${esc(storeLabel)}</code>.</p>
            </div>
            <div class="console-head-actions">
              <span class="pill derived" id="ask-mode">graph-grounded</span>
              <span class="pill">read-only</span>
              <button id="highlight-query" class="btn secondary small" type="button" disabled>Highlight in graph →</button>
            </div>
          </div>
          <div class="seg" id="ask-tabs" role="tablist">
            <button type="button" class="on" data-ask-tab="ask" role="tab">Ask</button>
            <button type="button" data-ask-tab="cypher" role="tab">Cypher console</button>
          </div>
          <div class="ask-panel" data-ask-panel="ask">
            <form class="ask-form" id="ask-form">
              <input id="ask-q" placeholder="Ask anything — e.g. why has my energy been declining?" autocomplete="off" />
              <button class="btn" type="submit">Ask →</button>
            </form>
            <p class="note" style="margin-top:8px">Free text runs a bounded investigation; the suggestions below are curated fast paths.</p>
            <div class="ask-suggestions" id="ask-suggestions"><span class="note">Loading suggested questions…</span></div>
            <div id="ask-result" class="ask-result" hidden></div>
          </div>
          <div class="ask-panel" data-ask-panel="cypher" hidden>
          <div class="nl-bar">
            <form id="nl-form" class="nl-form">
              <input id="nl-q" placeholder="Ask in English… e.g. which days had late screens and later sleep?" autocomplete="off" />
              <button class="btn small" type="submit">Generate Cypher ✦</button>
            </form>
            <div class="nl-meta">
              <span id="ai-status" class="badge">checking model…</span>
              <span id="nl-note" class="note"></span>
            </div>
          </div>
          <div class="console-body">
            <div id="relate-queries" class="query-list"></div>
            <div class="query-output">
              <div class="query-bar">
                <textarea id="relate-cypher" class="query-cypher" spellcheck="false" aria-label="Cypher query"></textarea>
                <div class="query-bar-actions">
                  <button id="run-query" class="btn small" type="button">Run ▶</button>
                  <button id="copy-query" class="btn ghost small" type="button">Copy</button>
                </div>
              </div>
              <div id="relate-meta" class="query-meta"></div>
              <div id="relate-table" class="query-table"></div>
            </div>
          </div>
        </div>
      </div>

      <div class="card path-explorer-card">
        <div class="cardhead"><div><h3>What connects these two?</h3><p>A shortest path, highlighted in the graph</p></div><span class="pill">shortestPath</span></div>
        <div class="path-form">
          <div class="field"><label>From</label><select id="path-from"></select></div>
          <div class="field"><label>To</label><select id="path-to"></select></div>
          <button class="btn small" id="path-run" type="button">Find path →</button>
        </div>
        <div id="path-result" class="path-result"><p class="note">Pick two nodes to see how they are connected.</p></div>
      </div>

      <div class="card semantic-card">
        <div class="cardhead"><div><h3>Semantic search</h3><p>256-dim hashed trigrams · shared wording, not a pretrained model</p></div><span class="pill derived">VECTOR INDEX</span></div>
        <form class="semantic-form" id="semantic-form">
          <input id="semantic-q" placeholder="Try “coffee”, “walk” or “screen”" autocomplete="off" />
          <button class="btn small" type="submit">Search →</button>
        </form>
        <div id="semantic-results" class="semantic-results"><p class="note">Nearest habit events by cosine similarity.</p></div>
      </div>

      <div class="relate-lower">
        <details class="card relate-system">
          <summary>
            <div>
              <div class="eyebrow">System</div>
              <h3>Schema, MCP &amp; limits</h3>
            </div>
            <span class="pill">details</span>
          </summary>
          <div class="relate-system-body">
            <div class="card schema-map-card">
              <div class="cardhead"><div><h3>Schema map</h3><p>Click a label to highlight every node with it</p></div><span class="badge">${labels.length} labels</span></div>
              ${schemaMapHtml(labels)}
              <details class="schema-details">
                <summary class="eyebrow">Labels · relationships · properties</summary>
                <div class="seg" id="schema-tabs">
                  <button type="button" class="on" data-tab="labels">Labels</button>
                  <button type="button" data-tab="rels">Relationships</button>
                  <button type="button" data-tab="props">Properties</button>
                </div>
                <div id="schema-body" class="schema-body">${schemaFor("labels")}</div>
                <div class="schema-rule">
                  <div class="eyebrow">Temporal rule</div>
                  <p>A sleep session belongs to the <b>wake-up day</b>, so caffeine today → sleep tonight → energy tomorrow is a real path.</p>
                  <code>(:Day)-[:NEXT_DAY]-&gt;(:Day)</code>
                  <p class="mt-8">Evidence is a path too: <code>(:Insight)-[:SUPPORTED_BY]-&gt;(:EvidenceWindow)-[:CONTAINS]-&gt;(:Day)</code></p>
                </div>
              </details>
            </div>

            <div class="card mcp-card">
              <div class="cardhead"><div><h3>Read-only MCP</h3><p>An AI can read, never rewrite</p></div><span class="pill derived">stdio</span></div>
              <p class="note">Relate serves the same file read-only, plus the product tools in <code>wellloop/mcp/server.py</code>.</p>
              <pre class="mcp-cmd">relate serve --mcp stdio --database examples/demo.rl --read-only</pre>
              <div class="mcp-tools"><code>get_daily_context</code><code>get_pattern</code><code>explain_insight</code><code>list_experiments</code><code>get_experiment</code><code>what_to_test_next</code></div>
            </div>

            <div class="card privacy-card">
              <div class="cardhead"><div><h3>Privacy &amp; limits</h3><p>What this demo is, and is not</p></div><span class="pill">local</span></div>
              <ul class="limit-list">
                <li><b>Single file.</b> One <code>.rl</code> store, no cloud.</li>
                <li><b>Synthetic.</b> No real person in the demo.</li>
                <li><b>No auth or encryption.</b> Relate is embedded; the file stays local.</li>
                <li><b>Wellness, not diagnosis.</b> Associations are not causal claims.</li>
              </ul>
              <button class="btn secondary small mt-12" type="button" id="privacy-details">Read the full boundary →</button>
            </div>
          </div>
        </details>
      </div>
        </div>
        <aside class="relate-canvas" id="relate-canvas">
          <div class="relate-canvas-head">
            <div><div class="eyebrow">Live graph</div><b id="relate-canvas-title">Whole graph</b></div>
            <div class="relate-canvas-actions">
              <button class="btn ghost small" id="relate-canvas-fit" type="button">Fit</button>
              <button class="btn secondary small" id="relate-canvas-close" type="button">Clear</button>
            </div>
          </div>
          <div class="relate-legend" aria-label="Legend">
            <span><i style="background:#b7a3f0"></i>Days</span>
            <span><i style="background:#8fb6f5"></i>Sleep</span>
            <span><i style="background:#f6a97e"></i>Habits</span>
            <span><i style="background:#f28bb8"></i>Energy</span>
            <span><i style="background:#6fd3ad"></i>Check-ins</span>
            <span><i style="background:#6656c9"></i>Experiments</span>
            <span><i style="background:#5cc4b0"></i>Evidence</span>
            <span><i style="background:#ef8fa0"></i>Context</span>
          </div>
          <div id="relate-graph-root" class="relate-graph-root"></div>
          <div class="relate-node-panel" id="relate-node-panel" hidden></div>
        </aside>
      </div>`;

    const schemaBody = $("#schema-body");
    $$("#schema-tabs [data-tab]").forEach((button) => {
      button.addEventListener("click", () => {
        $$("#schema-tabs [data-tab]").forEach((item) => item.classList.toggle("on", item === button));
        schemaBody.innerHTML = schemaFor(button.dataset.tab);
      });
    });

    const copy = $("#copy-query");
    if (copy) {
      copy.addEventListener("click", async () => {
        const text = $("#relate-cypher")?.value || "";
        try {
          await navigator.clipboard.writeText(text);
          copy.textContent = "Copied";
          toast("Query copied");
          setTimeout(() => (copy.textContent = "Copy"), 1200);
        } catch (_) {
          copy.textContent = "Select manually";
        }
      });
    }

    renderQueryList();
    bindGo(root);

    $$("[data-schema-label]").forEach((button) => {
      button.addEventListener("click", () => highlightLabel(button.dataset.schemaLabel));
    });
    const privacy = $("#privacy-details");
    if (privacy) privacy.addEventListener("click", openPrivacyModal);
    const importCta = $("#import-data-cta");
    if (importCta) importCta.addEventListener("click", openImportModal);
    const askTabs = $$("#ask-tabs [data-ask-tab]");
    askTabs.forEach((button) => {
      button.addEventListener("click", () => {
        askTabs.forEach((item) => item.classList.toggle("on", item === button));
        $$("[data-ask-panel]").forEach((panel) => {
          panel.hidden = panel.dataset.askPanel !== button.dataset.askTab;
        });
      });
    });
    bindPathExplorer();
    bindSemanticSearch();
    bindAsk();
    bindConsole();

    const initRelateGraph = (tries = 0) => {
      const view = ensureRelateGraph();
      if (view) {
        view.fit();
        return;
      }
      if (tries < 20) setTimeout(() => initRelateGraph(tries + 1), 200);
    };
    requestAnimationFrame(() => initRelateGraph());

    const canvasClose = $("#relate-canvas-close");
    if (canvasClose) canvasClose.addEventListener("click", closeRelateGraph);
    const canvasFit = $("#relate-canvas-fit");
    if (canvasFit)
      canvasFit.addEventListener("click", () => state.relateGraphView && state.relateGraphView.fit());

    const highlight = $("#highlight-query");
    if (highlight) {
      highlight.addEventListener("click", () => {
        const ids = expandWithNeighbors(idsFromRows(state.lastQueryResult && state.lastQueryResult.rows));
        if (!ids.length) {
          toast("This query returns no node ids to highlight.");
          return;
        }
        openRelateGraph(ids, "Query results");
        toast(`${ids.length} nodes highlighted`);
      });
    }

    if (!state.activeQuery && state.queries.length) {
      runQuery(state.queries[0].id);
    }
  }

  function idsFromRows(rows) {
    const lookup = state.nodeLookup || new Map();
    const ids = new Set();
    (rows || []).forEach((row) => {
      Object.values(row).forEach((value) => {
        (Array.isArray(value) ? value : [value]).forEach((item) => {
          if (item == null) return;
          const key = String(item);
          if (lookup.has(key)) ids.add(lookup.get(key));
        });
      });
    });
    return Array.from(ids);
  }

  function expandWithNeighbors(ids) {
    const links = (state.graph && state.graph.links) || [];
    const seed = new Set((ids || []).map(String));
    const expanded = new Set(seed);
    links.forEach((link) => {
      const source = String(link.source && typeof link.source === "object" ? link.source.id : link.source);
      const target = String(link.target && typeof link.target === "object" ? link.target.id : link.target);
      if (seed.has(source)) expanded.add(target);
      if (seed.has(target)) expanded.add(source);
    });
    return Array.from(expanded);
  }

  function renderQueryList() {
    const list = $("#relate-queries");
    if (!list) return;
    list.innerHTML = state.queries
      .map(
        (query) => `
        <button type="button" class="query-item${query.id === state.activeQuery ? " active" : ""}" data-query="${esc(query.id)}">
          <b>${esc(query.title)}</b>
          <span>${esc(query.description)}</span>
        </button>`
      )
      .join("");
    $$(".query-item", list).forEach((button) => {
      button.addEventListener("click", () => runQuery(button.dataset.query));
    });
  }

  async function runQuery(id) {
    state.activeQuery = id;
    renderQueryList();
    const cypher = $("#relate-cypher");
    const meta = $("#relate-meta");
    const table = $("#relate-table");
    if (!cypher) return;
    cypher.value = "-- running…";
    meta.textContent = "";
    table.innerHTML = "";
    state.queryParams = {};
    try {
      const result = await api(`/api/relate/query/${encodeURIComponent(id)}`);
      cypher.value = result.cypher;
      renderQueryResult(result, `${result.title} · preset`);
    } catch (error) {
      cypher.value = "-- query failed";
      meta.textContent = error.message;
    }
  }

  function renderQueryResult(result, label = "Query") {
    const meta = $("#relate-meta");
    const table = $("#relate-table");
    if (!meta || !table) return;
    meta.textContent = `${result.count} rows · ${result.returned ?? result.count} shown · ${result.ms} ms · read-only · ${label}`;
    if (!result.rows.length) {
      table.innerHTML = `<p class="empty" style="padding:12px">No rows.</p>`;
      state.lastQueryResult = result;
      const highlightButton = $("#highlight-query");
      if (highlightButton) highlightButton.disabled = true;
      return;
    }
    const value = (raw) => {
      if (raw == null) return "—";
      if (typeof raw === "object") return JSON.stringify(raw);
      return String(raw);
    };
    const rowIds = result.rows.map((row) => idsFromRows([row]));
    table.innerHTML = `<table>
      <thead><tr>${result.columns.map((column) => `<th>${esc(column)}</th>`).join("")}</tr></thead>
      <tbody>${result.rows
        .map(
          (row, index) =>
            `<tr data-row="${index}" class="${rowIds[index].length ? "clickable" : ""}">${result.columns
              .map((column) => {
                const text = value(row[column]);
                const short = text.length > 120 ? text.slice(0, 117) + "…" : text;
                return `<td title="${esc(text)}">${esc(short)}</td>`;
              })
              .join("")}</tr>`
        )
        .join("")}</tbody>
    </table>`;
    table.querySelectorAll("tbody tr").forEach((tr) => {
      if (!tr.classList.contains("clickable")) return;
      tr.addEventListener("click", () => {
        const ids = expandWithNeighbors(rowIds[Number(tr.dataset.row)]);
        if (!ids.length) return;
        openRelateGraph(ids, "Query row");
      });
    });
    state.lastQueryResult = result;
    const highlightButton = $("#highlight-query");
    if (highlightButton) highlightButton.disabled = !idsFromRows(result.rows).length;
  }

  async function runCypher() {
    const cypher = $("#relate-cypher");
    const meta = $("#relate-meta");
    if (!cypher) return;
    const text = cypher.value.trim();
    if (!text) return;
    if (meta) meta.textContent = "running…";
    try {
      const result = await api("/api/relate/run", {
        method: "POST",
        body: JSON.stringify({ cypher: text, limit: 100, params: state.queryParams || {} }),
      });
      cypher.value = result.cypher;
      const params = state.queryParams || {};
      renderQueryResult(
        result,
        Object.keys(params).length ? "edited Cypher · stored parameters applied" : "edited Cypher"
      );
    } catch (error) {
      if (meta) meta.textContent = `query failed · ${error.message}`;
    }
  }

  async function askCypher() {
    const input = $("#nl-q");
    const note = $("#nl-note");
    const status = $("#ai-status");
    const cypher = $("#relate-cypher");
    if (!input || !cypher) return;
    const question = input.value.trim();
    if (!question) return;
    if (note) note.textContent = "asking the model…";
    try {
      const result = await api("/api/relate/nl", {
        method: "POST",
        body: JSON.stringify({ question }),
      });
      if (!result.ok) {
        if (note) note.textContent = result.error || "Could not generate a query.";
        return;
      }
      cypher.value = result.cypher;
      state.queryParams = result.params || {};
      if (note) {
        note.textContent = result.note || `Generated by ${result.provider} · ${result.model} in ${result.ms} ms`;
      }
      if (status && result.source === "curated") {
        status.textContent = "curated fallback • model unavailable";
        status.classList.remove("teal");
        status.classList.add("amber");
      }
      await runCypher();
    } catch (error) {
      if (note) note.textContent = `generation failed · ${error.message}`;
    }
  }

  function bindConsole() {
    const run = $("#run-query");
    if (run) run.addEventListener("click", runCypher);
    const form = $("#nl-form");
    if (form)
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        askCypher();
      });
    const cypher = $("#relate-cypher");
    if (cypher)
      cypher.addEventListener("keydown", (event) => {
        if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
          event.preventDefault();
          runCypher();
        }
      });
    const status = $("#ai-status");
    if (!status) return;
    api("/api/ai/status")
      .then((value) => {
        if (value.available) {
          status.textContent = `OpenCode reachable · ${value.provider} / ${value.model}`;
          status.classList.remove("amber");
          status.classList.add("teal");
          status.title = "The endpoint answered. A generation can still fail if its credentials expired; the console then falls back to a curated query.";
        } else {
          status.textContent = "AI unavailable · curated fallback";
          status.classList.remove("teal");
          status.classList.add("amber");
          status.title = value.reason || "";
        }
      })
      .catch(() => {
        status.textContent = "AI status unknown";
        status.classList.add("amber");
      });
  }

  /* ---------------- load ---------------- */

  async function loadData() {
    const [health, today, journal, pattern, insights, experiments, next, minmax, graph, schema, queries] =
      await Promise.all([
        api("/api/health"),
        api("/api/today"),
        api("/api/journal?limit=60"),
        api("/api/patterns?windowDays=90"),
        api("/api/insights"),
        api("/api/experiments"),
        api("/api/next"),
        api("/api/minmax"),
        api("/api/graph"),
        api("/api/schema"),
        api("/api/relate/queries"),
      ]);
    state.health = health;
    state.today = today;
    state.journal = journal;
    state.pattern = pattern;
    state.insights = insights;
    state.experiments = experiments;
    state.next = next;
    state.minmax = minmax;
    state.graph = graph;
    state.schema = schema;
    state.queries = queries;

    try {
      state.evidence = await api("/api/insights/insight-caffeine-sleep-energy/evidence");
    } catch (_) {
      state.evidence = null;
    }

    try {
      state.plan = await api("/api/next/plan");
    } catch (_) {
      state.plan = null;
    }

    if (!state.selectedId) {
      const evaluated = experiments.find((exp) => exp.status === "evaluated" && exp.result);
      const withResult = experiments.find((exp) => exp.result);
      const active = experiments.find((exp) =>
        ["baseline_in_progress", "intervention_in_progress"].includes(exp.status)
      );
      state.selectedId = (evaluated || withResult || active || experiments[0] || {}).id || null;
    }
    if (state.selectedId) {
      try {
        state.detail = await api(`/api/experiments/${encodeURIComponent(state.selectedId)}`);
      } catch (_) {
        state.detail = null;
      }
    }

    $("#top-date").textContent = today ? `Today, ${fmtShortDate(today.date)}` : "Today";
    const graphSub = $("#graph-sub");
    if (graphSub) {
      graphSub.textContent = `${health.nodes} nodes · ${health.relationships} relationships · Relate ${health.relate} · one file`;
    }

    buildSearchIndex();
    renderToday();
    renderJournal();
    renderEvidence();
    renderExperiments();
    renderRelate();
    showPage(state.page);
  }

  async function init() {
    bindShell();
    const hash = location.hash.replace("#", "");
    if (hash === "ask") {
      state.page = "relate";
      state.askTab = true;
    } else if (["today", "journal", "evidence", "experiments", "graph", "relate", "run"].includes(hash)) {
      state.page = hash;
    }
    try {
      await loadData();
      if (state.askTab) {
        const tab = document.querySelector('#ask-tabs [data-ask-tab="ask"]');
        if (tab) tab.click();
        const input = $("#ask-q");
        if (input) input.focus();
        state.askTab = false;
      }
    } catch (error) {
      $("#page-today").innerHTML = `<div class="card"><h3>Could not load WellLoop</h3><p class="error">${esc(
        error.message
      )}</p><p class="note">Run <code>make sample</code>, then reload.</p></div>`;
      showPage("today");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
