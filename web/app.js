(function () {
  "use strict";

  const state = {
    health: null,
    today: null,
    pattern: null,
    insights: [],
    experiments: [],
    next: [],
    minmax: null,
    evidence: null,
    graph: null,
    schema: [],
    queries: [],
    selectedId: null,
    detail: null,
    panel: "today",
    lastPanel: "today",
    graphView: null,
    searchIndex: [],
    searchHits: [],
    searchActive: -1,
    activeQuery: null,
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
    const d = new Date(iso + "T00:00:00");
    return d.toLocaleDateString(undefined, {
      weekday: "short",
      month: "short",
      day: "numeric",
    });
  };

  const fmtMinutes = (minutes) => {
    if (minutes == null) return "—";
    const h = Math.floor(minutes / 60);
    const m = Math.round(minutes % 60);
    return `${h}h ${m}m`;
  };

  const fmtNumber = (value, digits = 0) =>
    value == null ? "—" : Number(value).toFixed(digits);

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

  function setBanner(message) {
    const el = $("#footer-health");
    if (el) el.textContent = message;
  }

  /* ---------------- shell ---------------- */

  function bindShell() {
    $$(".rail-btn[data-panel]").forEach((button) => {
      button.addEventListener("click", () => showPanel(button.dataset.panel));
    });

    $("#panel-close").addEventListener("click", () => showPanel("graph"));

    $("#panel-toggle").addEventListener("click", () => {
      const panel = $("#panel");
      if (panel.dataset.open === "false") showPanel(state.lastPanel || "today");
      else showPanel("graph");
    });

    $("#console-toggle").addEventListener("click", () => toggleConsole());
    $("#console-close").addEventListener("click", () => toggleConsole(false));

    $("#graph-search").addEventListener("input", onSearchInput);
    $("#graph-search").addEventListener("keydown", onSearchKey);
    $("#graph-search").addEventListener("focus", () => {
      if ($("#graph-search").value.trim()) onSearchInput();
    });

    document.addEventListener("click", (event) => {
      if (!event.target.closest(".search-wrap")) hideSearch();
    });

    document.addEventListener("keydown", (event) => {
      const tag = (event.target.tagName || "").toLowerCase();
      const typing = tag === "input" || tag === "textarea" || tag === "select";
      if (event.key === "/" && !typing) {
        event.preventDefault();
        $("#graph-search").focus();
      }
      if (event.key === "Escape") {
        hideSearch();
        if (!$("#console").hidden) toggleConsole(false);
        else if (!$("#panel").dataset.open !== "false") {
          /* keep panel */
        }
      }
    });

    const hash = location.hash.replace("#", "");
    if (["graph", "today", "evidence", "experiment", "schema"].includes(hash)) {
      state.panel = hash;
      state.lastPanel = hash === "graph" ? "today" : hash;
    }
  }

  function showPanel(name) {
    state.panel = name;
    if (name !== "graph") state.lastPanel = name;
    $$(".rail-btn[data-panel]").forEach((button) => {
      button.classList.toggle("active", button.dataset.panel === name);
    });
    const panel = $("#panel");
    if (name === "graph") {
      panel.dataset.open = "false";
      document.body.classList.remove("panel-open");
      history.replaceState(null, "", "#graph");
      return;
    }
    panel.dataset.open = "true";
    document.body.classList.add("panel-open");
    history.replaceState(null, "", `#${name}`);

    const meta = {
      today: ["Your day", "Today"],
      evidence: ["Association", "Evidence"],
      experiment: ["N-of-1 loop", "Experiments"],
      schema: ["Connected context", "Schema"],
    }[name] || ["Relate graph", name];

    $("#panel-eyebrow").textContent = meta[0];
    $("#panel-title").textContent = meta[1];

    if (name === "today") renderToday();
    if (name === "evidence") renderEvidence();
    if (name === "experiment") renderExperiment();
    if (name === "schema") renderSchema();
  }

  /* ---------------- graph ---------------- */

  function renderGraph() {
    const root = $("#graph-root");
    if (!state.graph) {
      $("#graph-fallback").hidden = false;
      return;
    }
    $("#graph-fallback").hidden = true;
    state.graphView = WellLoop3D.render(root, state.graph, { layout: "timeline" });
  }

  function focusNode(id) {
    if (!state.graphView) return;
    state.graphView.select(String(id));
    hideSearch();
  }

  function centerNode(id) {
    if (!state.graphView) return;
    state.graphView.select(String(id));
    state.graphView.focus(String(id));
    hideSearch();
  }

  /* ---------------- search ---------------- */

  function buildSearchIndex() {
    state.searchIndex = (state.graph?.nodes || []).map((node) => {
      const props = node.props || {};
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

  function onSearchInput() {
    const query = $("#graph-search").value.trim().toLowerCase();
    const results = $("#search-results");
    if (!query) {
      hideSearch();
      return;
    }
    state.searchHits = state.searchIndex
      .filter((item) => item.text.toLowerCase().includes(query))
      .slice(0, 12);
    state.searchActive = state.searchHits.length ? 0 : -1;

    results.innerHTML = state.searchHits.length
      ? state.searchHits
          .map(
            (hit, index) => `
        <button type="button" class="search-hit${index === state.searchActive ? " active" : ""}" data-id="${esc(hit.id)}">
          <span class="tag">${esc(hit.label)}</span>
          <span class="text">${esc(hit.text)}</span>
        </button>`
          )
          .join("")
      : `<div class="search-empty">No node matches “${esc($("#graph-search").value.trim())}”.</div>`;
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

  /* ---------------- today ---------------- */

  function renderToday() {
    const root = $("#panel-body");
    const t = state.today;
    if (!t) {
      root.innerHTML = `<div class="card"><p class="empty">No daily context found. Run <code>make sample</code>.</p></div>`;
      return;
    }

    const active = state.experiments.find((e) =>
      ["baseline_in_progress", "intervention_in_progress"].includes(e.status)
    );

    const contextItems = [];
    if (t.habits.length) {
      contextItems.push(
        `<li><span class="dot amber"></span><span>${t.habits.map(esc).join(", ")}</span></li>`
      );
    }
    if (t.confounders.length) {
      contextItems.push(
        `<li><span class="dot red"></span><span>${t.confounders.map((c) => esc(c.label)).join(", ")}</span></li>`
      );
    }
    (t.coverage || []).forEach((c) => {
      contextItems.push(
        `<li><span class="dot grey"></span><span>${esc(c.metric)}: ${esc(
          String(c.state).replaceAll("_", " ")
        )}</span></li>`
      );
    });
    if (t.lateEntry) {
      contextItems.push(
        `<li><span class="dot indigo"></span><span>Energy was entered late (after the day).</span></li>`
      );
    }
    (t.checkins || []).forEach((c) => {
      contextItems.push(
        `<li><span class="dot teal"></span><span>${esc(c.experiment || "Experiment")}: ${esc(c.status)}</span></li>`
      );
    });
    if (!contextItems.length) {
      contextItems.push(`<li><span class="dot grey"></span><span>No habits or context logged.</span></li>`);
    }

    const activeBlock = active
      ? `<div class="row between">
           <div>
             <div class="eyebrow">Active experiment</div>
             <h3>${esc(active.name)}</h3>
             <p class="note">${esc(active.behaviour || "")} · ${esc(active.startDate)} to ${esc(active.endDate)}</p>
           </div>
           ${statusPill(active.status)}
         </div>
         <div class="row mt-12">
           <button class="btn accent small" data-checkin="done">Done today</button>
           <button class="btn secondary small" data-checkin="skipped">Skipped</button>
           <button class="btn secondary small" data-checkin="unknown">Unknown</button>
         </div>
         <p class="note mt-8" id="checkin-note"></p>`
      : `<p class="note">No experiment is active. Open Experiments to start one.</p>`;

    root.innerHTML = `
      <div class="card accent">
        <div class="row between">
          <div>
            <div class="eyebrow">Sample day</div>
            <h2 style="margin:2px 0 4px;font-family:var(--serif);font-size:25px">${esc(fmtDate(t.date))}</h2>
            <p class="note">Sleep and morning energy are attributed to the wake-up day.</p>
          </div>
          <span class="badge teal">${esc(t.weekday || "")}</span>
        </div>
        <div class="stats mt-12">
          <div class="stat"><div class="value">${t.sleepDuration == null ? "—" : fmtMinutes(t.sleepDuration)}</div><div class="label">sleep duration</div><div class="note">${t.sleepQuality == null ? "missing" : `quality ${t.sleepQuality}/10`}</div></div>
          <div class="stat"><div class="value">${t.sleepOnset ? esc(t.sleepOnset) : "—"}</div><div class="label">sleep onset</div><div class="note">${t.onsetMin == null ? "missing" : `${t.onsetMin} min after 22:00`}</div></div>
          <div class="stat"><div class="value">${t.energy == null ? "—" : esc(t.energy)}</div><div class="label">energy</div><div class="note">${t.energy == null ? "not logged" : "morning check-in"}</div></div>
          <div class="stat"><div class="value">${t.stress == null ? "—" : esc(t.stress)}</div><div class="label">stress</div><div class="note">${t.stress == null ? "not logged" : "self-reported"}</div></div>
        </div>
      </div>

      <div class="card">
        <div class="eyebrow">Your context</div>
        <ul class="list mt-8">${contextItems.join("")}</ul>
      </div>

      <div class="card">${activeBlock}</div>

      <div class="card">
        <div class="eyebrow">Next best test</div>
        ${
          state.next.length
            ? `<h3 class="mt-8">${esc(state.next[0].statement)}</h3>
               <p class="note">${esc((state.next[0].reasons || []).join(" · "))}</p>
               <button class="btn secondary small mt-12" data-use-hypothesis="${esc(state.next[0].id)}">Use this hypothesis</button>`
            : `<p class="note mt-8">No untested hypothesis. Add one in Experiments.</p>`
        }
      </div>

      <div class="card">
        <div class="row between">
          <div>
            <div class="eyebrow">Data quality</div>
            <h3>${state.pattern ? state.pattern.window.nDays : "—"} days in the evidence window</h3>
          </div>
          <div class="row">
            <span class="badge teal">${state.pattern ? state.pattern.window.nDays - state.pattern.missing : "—"} complete</span>
            <span class="badge amber">${state.pattern ? state.pattern.missing : "—"} incomplete</span>
          </div>
        </div>
        <p class="note mt-8">Missing days are excluded from comparisons, never scored as zero. The <b>×</b> marks on the evidence timeline are gaps, not zeros.</p>
      </div>`;

    $$("[data-checkin]", root).forEach((button) => {
      button.addEventListener("click", () => submitCheckin(active, button.dataset.checkin));
    });
    $$("[data-use-hypothesis]", root).forEach((button) => {
      button.addEventListener("click", () => {
        const item = state.next.find((n) => n.id === button.dataset.useHypothesis);
        showPanel("experiment");
        prefillExperiment(item ? item.statement : "");
      });
    });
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
      const note = $("#checkin-note");
      if (note) note.textContent = `Saved ${status} for ${date}.`;
      await loadData();
    } catch (error) {
      const note = $("#checkin-note");
      if (note) note.textContent = `Could not save: ${error.message}`;
    }
  }

  /* ---------------- evidence ---------------- */

  function renderEvidence() {
    const root = $("#panel-body");
    const p = state.pattern;
    if (!p) {
      root.innerHTML = `<div class="card"><p class="empty">No pattern data.</p></div>`;
      return;
    }
    const deltaOnset = p.deltaOnsetMin;
    const deltaEnergy = p.deltaEnergy;
    const onsetDirection =
      deltaOnset == null ? "" : deltaOnset > 0 ? "later with caffeine" : "earlier with caffeine";
    const energyDirection =
      deltaEnergy == null ? "" : deltaEnergy < 0 ? "lower with caffeine" : "higher with caffeine";
    const ci =
      p.ciOnset && p.ciOnset.low != null
        ? `95% CI ${fmtNumber(p.ciOnset.low)} to ${fmtNumber(p.ciOnset.high)} min`
        : "";

    const insightCards = state.insights
      .map(
        (i) => `
        <div class="card tight">
          <div class="row between">
            <div>
              <div class="eyebrow">${esc(i.type || "insight")}</div>
              <h4>${esc(i.summary.split(".")[0])}.</h4>
            </div>
            ${statusPill(i.claimType || i.status)}
          </div>
          <p class="note mt-8">${esc(i.summary)}</p>
          <div class="row mt-8">
            ${(i.windows || [])
              .map(
                (w) =>
                  `<span class="badge">${esc(w.phase || "window")} · n=${esc(w.sampleSize ?? "—")}</span>`
              )
              .join("")}
          </div>
        </div>`
      )
      .join("");

    root.innerHTML = `
      <div class="card accent">
        <div class="row between">
          <div>
            <div class="eyebrow">Association in your own data</div>
            <h2 style="margin:2px 0 4px;font-family:var(--serif);font-size:24px">Afternoon caffeine and sleep</h2>
          </div>
          ${statusPill(p.claimType)}
        </div>
        <p class="evidence-summary">${esc(p.summary)}</p>
        <div class="metrics">
          <div class="metric"><div class="k">Caffeine days</div><div class="v">${p.n.caffeineDays}</div><div class="s">n=${p.n.onsetCaffeine} with sleep</div></div>
          <div class="metric"><div class="k">No-caffeine days</div><div class="v">${p.n.noCaffeineDays}</div><div class="s">n=${p.n.onsetNoCaffeine} with sleep</div></div>
          <div class="metric"><div class="k">Onset difference</div><div class="v">${deltaOnset == null ? "—" : `${deltaOnset > 0 ? "+" : ""}${fmtNumber(deltaOnset)} min`}</div><div class="s">${esc(onsetDirection)}${ci ? ` · ${esc(ci)}` : ""}</div></div>
          <div class="metric"><div class="k">Energy difference</div><div class="v">${deltaEnergy == null ? "—" : `${deltaEnergy > 0 ? "+" : ""}${fmtNumber(deltaEnergy, 1)}`}</div><div class="s">${esc(energyDirection)}</div></div>
        </div>
        <div class="row mt-12">
          <span class="badge">${esc(p.window.startDate)} to ${esc(p.window.endDate)}</span>
          <span class="badge amber">${p.missing} incomplete days</span>
        </div>
        <p class="note mt-8">${esc((p.limitations || []).join(" "))}</p>
      </div>

      <div class="card">
        <div class="eyebrow">What this is not</div>
        <h3 class="mt-8">An association, not proof.</h3>
        <p class="note mt-8">The comparison is observational. Travel, illness, late exercise and stress can all move sleep and energy.</p>
        <div class="eyebrow mt-16">Next test</div>
        ${
          state.next.length
            ? `<p class="note mt-8"><b>${esc(state.next[0].statement)}</b></p>
               <p class="note">${esc((state.next[0].reasons || []).join(" · "))}</p>
               <button class="btn accent small mt-8" data-use-hypothesis="${esc(state.next[0].id)}">Design this experiment</button>`
            : `<p class="note mt-8">No untested hypothesis.</p>`
        }
      </div>

      <div class="card">
        <div class="eyebrow">Experiment results</div>
        <div class="mt-8">${insightCards || `<p class="note">No experiment result yet.</p>`}</div>
      </div>

      <div class="card">
        <div class="row between">
          <div>
            <div class="eyebrow">Evidence path</div>
            <h3>Every point is a day in the graph</h3>
          </div>
          <span class="note">${state.evidence ? state.evidence.days.length : 0} days</span>
        </div>
        <div class="timeline-wrap" id="timeline"></div>
      </div>

      <details class="card" id="records-details">
        <summary class="eyebrow" style="cursor:pointer">Supporting records · SUPPORTED_BY → CONTAINS → Day</summary>
        <div id="records"></div>
      </details>`;

    if (state.evidence) {
      WellLoopGraph.renderTimeline($("#timeline"), state.evidence.days);
    }
    const details = $("#records-details");
    if (details) {
      details.addEventListener("toggle", () => {
        if (details.open && state.evidence && !$("#records").dataset.rendered) {
          WellLoopGraph.renderEvidenceTable($("#records"), state.evidence.days);
          $("#records").dataset.rendered = "1";
        }
      });
    }
    $$("[data-use-hypothesis]", root).forEach((button) => {
      button.addEventListener("click", () => {
        const item = state.next.find((n) => n.id === button.dataset.useHypothesis);
        showPanel("experiment");
        prefillExperiment(item ? item.statement : "");
      });
    });
  }

  /* ---------------- experiments ---------------- */

  function renderExperiment() {
    const root = $("#panel-body");
    const experiments = state.experiments || [];
    const detail = state.detail;

    const list = experiments
      .map(
        (e) => `
        <button class="exp-item${e.id === state.selectedId ? " active" : ""}" data-select="${esc(e.id)}" type="button">
          <div class="row between">
            <h4>${esc(e.name)}</h4>
            ${statusPill(e.status)}
          </div>
          <p class="note">${esc(e.behaviour || "")}</p>
          <div class="row mt-8">
            <span class="badge">${esc(e.startDate)} to ${esc(e.endDate)}</span>
            ${e.result ? `<span class="badge teal">result ${esc(e.result.status)}</span>` : `<span class="badge amber">no result yet</span>`}
          </div>
        </button>`
      )
      .join("");

    root.innerHTML = `
      <div class="card">
        <div class="eyebrow">Your experiments</div>
        <p class="note mt-8">One loop: hypothesise, lock the plan, run a baseline, intervene, evaluate.</p>
        <div class="exp-list mt-12">${list || `<p class="empty">No experiments.</p>`}</div>
      </div>
      <div id="experiment-detail">${detail ? renderExperimentDetail(detail) : `<div class="card"><p class="empty">Select an experiment.</p></div>`}</div>
      <details class="card" id="new-experiment">
        <summary class="eyebrow" style="cursor:pointer">New experiment</summary>
        <form id="create-experiment" class="mt-12">
          <label>Name</label>
          <input name="name" required value="Screen curfew" />
          <label class="mt-8">Hypothesis</label>
          <textarea name="hypothesis" required>Screen time after 22:00 may be associated with later sleep onset.</textarea>
          <label class="mt-8">Behaviour</label>
          <input name="behaviour" value="No screens after 22:00" />
          <div class="form-grid mt-8">
            <div><label>Baseline days</label><input type="number" name="baselineDays" value="14" min="1" max="90" /></div>
            <div><label>Intervention days</label><input type="number" name="interventionDays" value="21" min="1" max="120" /></div>
            <div class="full"><label>Start date (inside the seeded store)</label><input type="date" name="startDate" value="${defaultStartDate()}" /></div>
          </div>
          <label class="mt-8">Confounders</label>
          <input name="confounders" value="travel, illness, late exercise, high stress" />
          <div class="row end mt-12"><button class="btn accent" type="submit">Create experiment</button></div>
          <p class="error" id="create-error"></p>
        </form>
      </details>`;

    $$("[data-select]", root).forEach((button) => {
      button.addEventListener("click", () => selectExperiment(button.dataset.select));
    });
    $("#create-experiment").addEventListener("submit", createExperiment);
    if (detail) bindExperimentDetail(detail);
  }

  function renderExperimentDetail(detail) {
    const result = detail.result || {};
    const plan = detail.plan || {};
    const confounders = (detail.confounders || [])
      .map((c) => `<span class="badge red">${esc(c.label || c.name)} · ${esc(c.phase)}</span>`)
      .join("");
    const checkinOptions =
      (detail.phasesDetail && detail.phasesDetail.intervention && detail.phasesDetail.intervention.days) ||
      (detail.phasesDetail && detail.phasesDetail.baseline && detail.phasesDetail.baseline.days) ||
      [];
    const lastDay = checkinOptions.length ? checkinOptions[checkinOptions.length - 1].date : detail.endDate;

    return `
      <div class="card accent">
        <div class="row between">
          <div>
            <div class="eyebrow">Experiment</div>
            <h3 style="font-size:18px">${esc(detail.name)}</h3>
            <p class="note">${esc(detail.behaviour || "")} · ${esc(detail.startDate)} to ${esc(detail.endDate)}</p>
          </div>
          ${statusPill(detail.status)}
        </div>
        <div class="row mt-12">
          <span class="badge">plan locked ${esc((plan.lockedAt || detail.lockedAt || "").slice(0, 10))}</span>
          <span class="badge">min n=${esc(plan.minN ?? "—")}</span>
          <span class="badge">primary ${esc(detail.primaryOutcome || "sleep_onset_min")}</span>
        </div>
        ${confounders ? `<div class="row mt-8">${confounders}</div>` : ""}
        <div class="eyebrow mt-16">Phase comparison</div>
        <div id="phase-comparison"></div>
      </div>

      <div class="card">
        <div class="row between">
          <div>
            <div class="eyebrow">Result</div>
            <h3>${esc(result.status || "not evaluated")}</h3>
          </div>
          ${result.status ? statusPill(result.status) : ""}
        </div>
        <p class="note mt-8">${esc(result.summary || "Evaluate when the intervention window has enough complete days.")}</p>
        <div class="row mt-12">
          <button class="btn accent small" id="evaluate" type="button">Evaluate now</button>
          <a class="btn secondary small" href="/api/export/experiment/${encodeURIComponent(detail.id)}.md" target="_blank" rel="noreferrer">Export card</a>
          <button class="btn secondary small" id="focus-experiment" type="button">Focus in graph</button>
        </div>
        <p class="error" id="evaluate-error"></p>
      </div>

      <div class="card">
        <div class="eyebrow">Adherence</div>
        <div id="adherence"></div>
      </div>

      <details class="card">
        <summary class="eyebrow" style="cursor:pointer">Daily check-in</summary>
        <form id="checkin-form" class="form-grid mt-12">
          <div><label>Date</label><input type="date" name="date" value="${esc(lastDay)}" /></div>
          <div><label>Adherence</label><select name="status"><option value="done">Done</option><option value="skipped">Skipped</option><option value="unknown">Unknown</option></select></div>
          <div class="full"><label>Note</label><input name="notes" placeholder="optional context" /></div>
          <div class="full row end"><button class="btn secondary" type="submit">Save check-in</button></div>
          <p class="error full" id="checkin-error"></p>
        </form>
      </details>`;
  }

  function bindExperimentDetail(detail) {
    WellLoopGraph.renderPhaseComparison($("#phase-comparison"), detail);
    WellLoopGraph.renderAdherence($("#adherence"), detail.checkins || []);

    const evaluate = $("#evaluate");
    if (evaluate) {
      evaluate.addEventListener("click", async () => {
        evaluate.disabled = true;
        try {
          await api(`/api/experiments/${encodeURIComponent(detail.id)}/evaluate`, {
            method: "POST",
          });
          await loadData();
        } catch (error) {
          $("#evaluate-error").textContent = error.message;
        } finally {
          evaluate.disabled = false;
        }
      });
    }

    const focus = $("#focus-experiment");
    if (focus) {
      focus.addEventListener("click", () => {
        centerNode(detail.id);
        showPanel("graph");
      });
    }

    const form = $("#checkin-form");
    if (form) {
      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = new FormData(form);
        try {
          await api(`/api/experiments/${encodeURIComponent(detail.id)}/checkins`, {
            method: "POST",
            body: JSON.stringify({
              date: data.get("date"),
              status: data.get("status"),
              adherence: data.get("status") === "done" ? true : data.get("status") === "skipped" ? false : null,
              notes: data.get("notes") || "",
            }),
          });
          await loadData();
        } catch (error) {
          $("#checkin-error").textContent = error.message;
        }
      });
    }
  }

  async function selectExperiment(id) {
    state.selectedId = id;
    state.panel = "experiment";
    try {
      state.detail = await api(`/api/experiments/${encodeURIComponent(id)}`);
    } catch (_) {
      state.detail = null;
    }
    renderExperiment();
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
    const details = $("#new-experiment");
    if (details) details.open = true;
    const form = $("#create-experiment");
    if (!form) return;
    if (hypothesis) form.hypothesis.value = hypothesis;
    form.scrollIntoView({ behavior: "smooth", block: "center" });
    form.hypothesis.focus();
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
            .map((s) => s.trim())
            .filter(Boolean),
        }),
      });
      state.selectedId = created.id;
      state.panel = "experiment";
      await loadData();
    } catch (err) {
      error.textContent = err.message;
    }
  }

  /* ---------------- schema ---------------- */

  function renderSchema() {
    const root = $("#panel-body");
    const labels = state.schema || [];
    const relCounts = {};
    (state.graph?.links || []).forEach((link) => {
      relCounts[link.type] = (relCounts[link.type] || 0) + 1;
    });
    const rels = Object.entries(relCounts).sort((a, b) => b[1] - a[1]);
    const propertyKeys = new Set();
    (state.graph?.nodes || []).forEach((node) =>
      Object.keys(node.props || {}).forEach((key) => propertyKeys.add(key))
    );

    root.innerHTML = `
      <div class="card accent">
        <div class="eyebrow">Persistent store</div>
        <h3>One file. No server.</h3>
        <p class="note mt-8">WellLoop uses <b>single-file mode</b>: one person's daily aggregates fit in memory, and one file is portable, inspectable, easy to back up and easy to delete.</p>
        <div class="stats mt-12">
          <div class="stat"><div class="value">${state.health ? state.health.nodes : "—"}</div><div class="label">nodes</div></div>
          <div class="stat"><div class="value">${state.health ? state.health.relationships : "—"}</div><div class="label">relationships</div></div>
          <div class="stat"><div class="value">${labels.length}</div><div class="label">labels</div></div>
          <div class="stat"><div class="value">${rels.length}</div><div class="label">relationship types</div></div>
        </div>
        <p class="note mt-8"><code>${esc(state.health ? state.health.db : "examples/demo.rl")}</code> · Relate ${esc(state.health ? state.health.relate : "")}</p>
      </div>

      <div class="card">
        <div class="row between">
          <div class="eyebrow">Node labels</div>
          <span class="badge teal">${labels.reduce((sum, row) => sum + row.count, 0)} nodes</span>
        </div>
        <table>
          <thead><tr><th>Label</th><th>Nodes</th><th></th></tr></thead>
          <tbody>
            ${labels
              .map(
                (row) => `<tr><td>${esc(row.label)}</td><td>${row.count}</td><td><span class="badge">${esc(
                  groupFor(row.label)
                )}</span></td></tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>

      <div class="card">
        <div class="row between">
          <div class="eyebrow">Relationship types</div>
          <span class="badge teal">${rels.reduce((sum, [, count]) => sum + count, 0)} edges</span>
        </div>
        <table>
          <thead><tr><th>Type</th><th>Count</th></tr></thead>
          <tbody>
            ${rels.map(([type, count]) => `<tr><td>${esc(type)}</td><td>${count}</td></tr>`).join("")}
          </tbody>
        </table>
      </div>

      <div class="card">
        <div class="eyebrow">The temporal rule</div>
        <p class="note mt-8">A sleep session belongs to the <b>wake-up day</b>, so “caffeine today → sleep tonight → energy tomorrow” is a real path:</p>
        <p class="note mt-8"><code>(:Day)-[:NEXT_DAY]-&gt;(:Day)</code></p>
        <p class="note mt-8">Evidence is a path too: <code>(:Insight)-[:SUPPORTED_BY]-&gt;(:EvidenceWindow)-[:CONTAINS]-&gt;(:Day)</code>.</p>
      </div>

      <div class="card">
        <div class="row between">
          <div class="eyebrow">Property keys</div>
          <span class="badge">${propertyKeys.size}</span>
        </div>
        <p class="note mt-8">${Array.from(propertyKeys).sort().map((key) => `<code>${esc(key)}</code>`).join(" ")}</p>
      </div>

      <div class="card">
        <div class="eyebrow">Query it yourself</div>
        <p class="note mt-8">Every number in the app comes from this store. Open the console for read-only Cypher, or run the CLI:</p>
        <pre class="query-cypher mt-8">relate query --database examples/demo.rl --read-only --mode table \
  "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS nodes ORDER BY nodes DESC"</pre>
        <button class="btn accent small mt-12" id="open-console" type="button">Open Relate console</button>
      </div>`;

    $("#open-console").addEventListener("click", () => toggleConsole(true));
  }

  function groupFor(label) {
    const map = {
      Person: "days",
      Day: "days",
      SleepSession: "sleep",
      HabitEvent: "habits",
      ActivitySession: "habits",
      MoodEntry: "energy",
      CheckIn: "check-ins",
      Experiment: "experiments",
      ExperimentPhase: "experiments",
      AnalysisPlan: "experiments",
      ExperimentResult: "experiments",
      EvidenceWindow: "evidence",
      Insight: "evidence",
      Hypothesis: "evidence",
      Confounder: "context",
      CoverageWindow: "context",
      DataSource: "provenance",
      ImportRun: "provenance",
    };
    return map[label] || "other";
  }

  /* ---------------- Relate console ---------------- */

  function toggleConsole(force) {
    const consoleEl = $("#console");
    const open = typeof force === "boolean" ? force : consoleEl.hidden;
    consoleEl.hidden = !open;
    if (open) {
      renderQueryList();
      if (!state.activeQuery && state.queries.length) runQuery(state.queries[0].id);
    }
  }

  function renderQueryList() {
    const list = $("#query-list");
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
    const cypher = $("#query-cypher");
    const meta = $("#query-meta");
    const table = $("#query-table");
    cypher.textContent = "-- running…";
    meta.textContent = "";
    table.innerHTML = "";
    try {
      const result = await api(`/api/relate/query/${encodeURIComponent(id)}`);
      cypher.textContent = result.cypher;
      meta.textContent = `${result.count} rows · ${result.ms} ms · read-only · ${result.title}`;
      if (!result.rows.length) {
        table.innerHTML = `<p class="empty" style="padding:12px">No rows.</p>`;
        return;
      }
      const value = (raw) => {
        if (raw == null) return "—";
        if (typeof raw === "object") return JSON.stringify(raw);
        return String(raw);
      };
      table.innerHTML = `<table>
        <thead><tr>${result.columns.map((column) => `<th>${esc(column)}</th>`).join("")}</tr></thead>
        <tbody>
          ${result.rows
            .map(
              (row) =>
                `<tr>${result.columns
                  .map((column) => {
                    const text = value(row[column]);
                    const short = text.length > 120 ? text.slice(0, 117) + "…" : text;
                    return `<td title="${esc(text)}">${esc(short)}</td>`;
                  })
                  .join("")}</tr>`
            )
            .join("")}
        </tbody>
      </table>`;
    } catch (error) {
      cypher.textContent = "-- query failed";
      meta.textContent = error.message;
    }
  }

  /* ---------------- load ---------------- */

  async function loadData() {
    const [health, today, pattern, insights, experiments, next, minmax, graph, schema, queries] =
      await Promise.all([
        api("/api/health"),
        api("/api/today"),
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

    if (!state.selectedId) {
      const withResult = experiments.find((e) => e.result);
      const active = experiments.find((e) =>
        ["baseline_in_progress", "intervention_in_progress"].includes(e.status)
      );
      state.selectedId = (withResult || active || experiments[0] || {}).id || null;
    }
    if (state.selectedId) {
      try {
        state.detail = await api(`/api/experiments/${encodeURIComponent(state.selectedId)}`);
      } catch (_) {
        state.detail = null;
      }
    }

    $("#store-meta").textContent = `${health.nodes} nodes · ${health.relationships} rels · Relate ${health.relate}`;
    setBanner(`${health.person} · ${health.db.split("/").pop()}`);

    buildSearchIndex();
    showPanel(state.panel);
    renderGraph();
  }

  async function init() {
    bindShell();
    try {
      await loadData();
    } catch (error) {
      $("#graph-fallback").hidden = false;
      $("#panel-body").innerHTML = `<div class="card"><h3>Could not load WellLoop</h3><p class="error">${esc(
        error.message
      )}</p><p class="note">Run <code>make sample</code>, then reload.</p></div>`;
      setBanner("API unavailable");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
