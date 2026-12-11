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
    selectedId: null,
    detail: null,
    show3d: false,
    graph: null,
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

  function bindTabs() {
    $$(".tabs button").forEach((button) => {
      button.addEventListener("click", () => showView(button.dataset.view));
    });
    const hash = location.hash.replace("#", "");
    if (["today", "evidence", "experiment"].includes(hash)) showView(hash);
  }

  function showView(name) {
    $$(".tabs button").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
    $$(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${name}`));
    location.hash = name;
    if (name === "experiment" && state.show3d) render3d();
  }

  function renderToday() {
    const root = $("#view-today");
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
    if (t.coverage.length) {
      t.coverage.forEach((c) => {
        contextItems.push(
          `<li><span class="dot grey"></span><span>${esc(c.metric)}: ${esc(c.state.replaceAll("_", " "))}</span></li>`
        );
      });
    }
    if (t.lateEntry) {
      contextItems.push(
        `<li><span class="dot indigo"></span><span>Energy was entered late (recorded ${esc(t.lateEntry ? "after the day" : "")}).</span></li>`
      );
    }
    if (t.checkins.length) {
      t.checkins.forEach((c) => {
        contextItems.push(
          `<li><span class="dot"></span><span>${esc(c.experiment || "Experiment")}: ${esc(c.status)}</span></li>`
        );
      });
    }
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
           <button class="btn accent" data-checkin="done">Done today</button>
           <button class="btn secondary" data-checkin="skipped">Skipped</button>
           <button class="btn secondary" data-checkin="unknown">Unknown</button>
         </div>
         <p class="note mt-8" id="checkin-note"></p>`
      : `<p class="note">No experiment is active. Open the Experiment Studio to start one.</p>`;

    root.innerHTML = `
      <div class="grid">
        <div class="card span-8">
          <div class="row between">
            <div>
              <div class="eyebrow">Sample day</div>
              <h2>${esc(fmtDate(t.date))}</h2>
              <p class="note">Wake-up day attribution: sleep and morning energy are attached to this date.</p>
            </div>
            <span class="badge teal">${esc(t.weekday || "")}</span>
          </div>
          <div class="stats mt-16">
            <div class="stat"><div class="value">${t.sleepDuration == null ? "—" : fmtMinutes(t.sleepDuration)}</div><div class="label">sleep duration</div><div class="note">${t.sleepQuality == null ? "missing" : `quality ${t.sleepQuality}/10`}</div></div>
            <div class="stat"><div class="value">${t.sleepOnset ? esc(t.sleepOnset) : "—"}</div><div class="label">sleep onset</div><div class="note">${t.onsetMin == null ? "missing" : `${t.onsetMin} min after 22:00`}</div></div>
            <div class="stat"><div class="value">${t.energy == null ? "—" : esc(t.energy)}</div><div class="label">energy</div><div class="note">${t.energy == null ? "not logged" : "morning check-in"}</div></div>
            <div class="stat"><div class="value">${t.stress == null ? "—" : esc(t.stress)}</div><div class="label">stress</div><div class="note">${t.stress == null ? "not logged" : "self-reported"}</div></div>
          </div>
          <div class="eyebrow mt-24">Your context</div>
          <ul class="list">${contextItems.join("")}</ul>
        </div>

        <div class="card span-4">
          ${activeBlock}
          <hr style="border:0;border-top:1px solid var(--line);margin:18px 0" />
          <div class="eyebrow">Next best test</div>
          ${
            state.next.length
              ? `<h3>${esc(state.next[0].statement)}</h3>
                 <p class="note">${esc(state.next[0].reasons.join(" · ") || "")}</p>
                 <button class="btn secondary small mt-12" data-use-hypothesis="${esc(state.next[0].id)}">Use this hypothesis</button>`
              : `<p class="note">No untested hypothesis. Add one in the studio.</p>`
          }
        </div>

        <div class="card span-12">
          <div class="row between">
            <div>
              <div class="eyebrow">Data quality</div>
              <h3>${state.pattern ? state.pattern.window.nDays : "—"} days in the evidence window</h3>
            </div>
            <div class="row">
              <span class="badge teal">${state.pattern ? state.pattern.window.nDays - state.pattern.missing : "—"} with outcomes</span>
              <span class="badge amber">${state.pattern ? state.pattern.missing : "—"} incomplete</span>
            </div>
          </div>
          <p class="note mt-8">Missing days are excluded from comparisons, never scored as zero. Look for the <b>×</b> marks on the evidence timeline.</p>
        </div>
      </div>`;

    $$("[data-checkin]", root).forEach((button) => {
      button.addEventListener("click", () => submitCheckin(active, button.dataset.checkin));
    });
    $$("[data-use-hypothesis]", root).forEach((button) => {
      button.addEventListener("click", () => {
        const item = state.next.find((n) => n.id === button.dataset.useHypothesis);
        prefillExperiment(item ? item.statement : "");
        showView("experiment");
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
      $("#checkin-note").textContent = `Saved ${status} for ${date}.`;
      await loadData();
    } catch (error) {
      $("#checkin-note").textContent = `Could not save: ${error.message}`;
    }
  }

  function renderEvidence() {
    const root = $("#view-evidence");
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
        <div class="card" style="margin-bottom:12px">
          <div class="row between">
            <div>
              <div class="eyebrow">${esc(i.type || "insight")}</div>
              <h3>${esc(i.summary.split(".")[0])}.</h3>
            </div>
            ${statusPill(i.claimType || i.status)}
          </div>
          <p class="note mt-8">${esc(i.summary)}</p>
          <div class="row mt-8">
            ${(i.windows || [])
              .map(
                (w) =>
                  `<span class="badge">${esc(w.phase || "window")} · n=${esc(w.sampleSize ?? "—")} · ${esc(w.startDate || "")} to ${esc(w.endDate || "")}</span>`
              )
              .join("")}
          </div>
        </div>`
      )
      .join("");

    root.innerHTML = `
      <div class="grid">
        <div class="card span-8">
          <div class="row between">
            <div>
              <div class="eyebrow">Association in your own data</div>
              <h2>Afternoon caffeine and sleep</h2>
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
          <div class="row mt-16">
            <span class="badge">${esc(p.window.startDate)} to ${esc(p.window.endDate)}</span>
            <span class="badge amber">${p.missing} incomplete days</span>
            <button class="btn secondary small" id="show-records">Supporting records</button>
          </div>
          <p class="note mt-12">${esc(p.limitations.join(" "))}</p>
        </div>
        <div class="card span-4">
          <div class="eyebrow">What this is not</div>
          <h3>An association, not proof.</h3>
          <p class="note mt-8">The comparison is observational. Travel, illness, late exercise and stress can all move sleep and energy.</p>
          <div class="eyebrow mt-24">Next test</div>
          ${
            state.next.length
              ? `<p class="note"><b>${esc(state.next[0].statement)}</b></p>
                 <p class="note">${esc(state.next[0].reasons.join(" · ") || "")}</p>
                 <button class="btn accent small mt-8" data-use-hypothesis="${esc(state.next[0].id)}">Design this experiment</button>`
              : `<p class="note">No untested hypothesis.</p>`
          }
          <div class="eyebrow mt-24">Experiment results</div>
          ${insightCards || `<p class="note">No experiment result yet.</p>`}
        </div>
        <div class="card span-12">
          <div class="row between">
            <div>
              <div class="eyebrow">Evidence path</div>
              <h3>Every point is a day in the graph</h3>
            </div>
            <span class="note">${state.evidence ? state.evidence.days.length : 0} days</span>
          </div>
          <div class="timeline-wrap" id="timeline"></div>
        </div>
        <div class="card span-12" id="records-card">
          <div class="eyebrow">Supporting records</div>
          <p class="note">Each row is reachable from the insight through <code>SUPPORTED_BY → EvidenceWindow → CONTAINS → Day</code>.</p>
          <div id="records"></div>
        </div>
      </div>`;

    if (state.evidence) {
      WellLoopGraph.renderTimeline($("#timeline"), state.evidence.days);
      WellLoopGraph.renderEvidenceTable($("#records"), state.evidence.days);
    }
    $("#show-records").addEventListener("click", () => {
      $("#records-card").scrollIntoView({ behavior: "smooth", block: "start" });
    });
    $$("[data-use-hypothesis]", root).forEach((button) => {
      button.addEventListener("click", () => {
        const item = state.next.find((n) => n.id === button.dataset.useHypothesis);
        prefillExperiment(item ? item.statement : "");
        showView("experiment");
      });
    });
  }

  function renderExperiment() {
    const root = $("#view-experiment");
    const experiments = state.experiments || [];
    const detail = state.detail;
    const list = experiments
      .map((e) => {
        const selected = e.id === state.selectedId ? "style=\"border-color:var(--accent)\"" : "";
        return `<button class="card" ${selected} data-select="${esc(e.id)}" style="width:100%;text-align:left;cursor:pointer;margin-bottom:10px">
          <div class="row between">
            <h3>${esc(e.name)}</h3>
            ${statusPill(e.status)}
          </div>
          <p class="note">${esc(e.behaviour || "")}</p>
          <div class="row mt-8">
            <span class="badge">${esc(e.startDate)} to ${esc(e.endDate)}</span>
            ${e.result ? `<span class="badge teal">result ${esc(e.result.status)}</span>` : `<span class="badge amber">no result yet</span>`}
          </div>
        </button>`;
      })
      .join("");

    const detailHtml = detail ? renderExperimentDetail(detail) : `<p class="empty">Select an experiment.</p>`;

    root.innerHTML = `
      <div class="grid">
        <div class="card span-4">
          <div class="eyebrow">Your experiments</div>
          <h2>Experiment Studio</h2>
          <p class="note">One loop: hypothesise, lock the plan, run a baseline, intervene, evaluate.</p>
          <div class="mt-16">${list || `<p class="empty">No experiments.</p>`}</div>
          <hr style="border:0;border-top:1px solid var(--line);margin:18px 0" />
          <div class="eyebrow">New experiment</div>
          <form id="create-experiment">
            <label>Name</label>
            <input name="name" required value="Screen curfew" />
            <label class="mt-8">Hypothesis</label>
            <textarea name="hypothesis" required>Screen time after 22:00 may be associated with later sleep onset.</textarea>
            <label class="mt-8">Behaviour</label>
            <input name="behaviour" value="No screens after 22:00" />
            <div class="form-grid">
              <div><label>Baseline days</label><input type="number" name="baselineDays" value="14" min="1" max="90" /></div>
              <div><label>Intervention days</label><input type="number" name="interventionDays" value="21" min="1" max="120" /></div>
              <div class="full"><label>Start date (inside the seeded store)</label><input type="date" name="startDate" value="${defaultStartDate()}" /></div>
            </div>
            <label class="mt-8">Confounders</label>
            <input name="confounders" value="travel, illness, late exercise, high stress" />
            <div class="row end mt-12"><button class="btn accent" type="submit">Create experiment</button></div>
            <p class="error" id="create-error"></p>
          </form>
        </div>
        <div class="span-8" id="experiment-detail">${detailHtml}</div>
      </div>`;

    $$("[data-select]", root).forEach((button) => {
      button.addEventListener("click", () => selectExperiment(button.dataset.select));
    });
    $("#create-experiment").addEventListener("submit", createExperiment);
    if (detail) bindExperimentDetail(detail);

    if (state.show3d) render3d();
  }

  function renderExperimentDetail(detail) {
    const result = detail.result || {};
    const plan = detail.plan || {};
    const confounders = (detail.confounders || [])
      .map((c) => `<span class="badge red">${esc(c.label || c.name)} · ${esc(c.phase)}</span>`)
      .join("");
    const checkinOptions = (detail.phasesDetail && detail.phasesDetail.intervention && detail.phasesDetail.intervention.days) ||
      (detail.phasesDetail && detail.phasesDetail.baseline && detail.phasesDetail.baseline.days) ||
      [];
    const lastDay = checkinOptions.length ? checkinOptions[checkinOptions.length - 1].date : detail.endDate;

    return `
      <div class="card">
        <div class="row between">
          <div>
            <div class="eyebrow">Experiment</div>
            <h2>${esc(detail.name)}</h2>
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
        <hr style="border:0;border-top:1px solid var(--line);margin:18px 0" />
        <div class="eyebrow">Phase comparison</div>
        <div id="phase-comparison"></div>
      </div>

      <div class="card mt-16">
        <div class="row between">
          <div>
            <div class="eyebrow">Result</div>
            <h3>${esc(result.status || "not evaluated")}</h3>
          </div>
          ${result.status ? statusPill(result.status) : ""}
        </div>
        <p class="note mt-8">${esc(result.summary || "Evaluate when the intervention window has enough complete days.")}</p>
        <div class="row mt-12">
          <button class="btn accent small" id="evaluate">Evaluate now</button>
          <a class="btn secondary small" href="/api/export/experiment/${encodeURIComponent(detail.id)}.md" target="_blank" rel="noreferrer">Export card</a>
          <button class="toggle-3d ${state.show3d ? "active" : ""}" id="toggle-3d">${state.show3d ? "Hide" : "Open"} 3D experiment ribbon</button>
        </div>
        <p class="error" id="evaluate-error"></p>
      </div>

      <div class="card mt-16" id="graph3d-card" style="${state.show3d ? "" : "display:none"}">
        <div class="row between">
          <div>
            <div class="eyebrow">3D experiment ribbon</div>
            <h3>Date × outcome × phase</h3>
          </div>
          <span class="note">drag to orbit · scroll to zoom</span>
        </div>
        <div id="graph3d-container" class="mt-12"></div>
      </div>

      <div class="card mt-16">
        <div class="eyebrow">Adherence</div>
        <div id="adherence"></div>
      </div>

      <div class="card mt-16">
        <div class="eyebrow">Daily check-in</div>
        <form id="checkin-form" class="form-grid">
          <div><label>Date</label><input type="date" name="date" value="${esc(lastDay)}" /></div>
          <div><label>Adherence</label><select name="status"><option value="done">Done</option><option value="skipped">Skipped</option><option value="unknown">Unknown</option></select></div>
          <div class="full"><label>Note</label><input name="notes" placeholder="optional context" /></div>
          <div class="full row end"><button class="btn secondary" type="submit">Save check-in</button></div>
          <p class="error full" id="checkin-error"></p>
        </form>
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
    const toggle = $("#toggle-3d");
    if (toggle) {
      toggle.addEventListener("click", () => {
        state.show3d = !state.show3d;
        const card = $("#graph3d-card");
        if (card) card.style.display = state.show3d ? "" : "none";
        toggle.classList.toggle("active", state.show3d);
        toggle.textContent = `${state.show3d ? "Hide" : "Open"} 3D experiment ribbon`;
        if (state.show3d) render3d();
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

  async function render3d() {
    const container = $("#graph3d-container");
    if (!container) return;
    if (!state.graph) {
      try {
        state.graph = await api("/api/graph");
      } catch (error) {
        container.innerHTML = `<div class="fallback">Could not load the graph: ${esc(error.message)}</div>`;
        return;
      }
    }
    WellLoop3D.render(container, state.graph);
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
      await loadData();
    } catch (err) {
      error.textContent = err.message;
    }
  }

  async function selectExperiment(id) {
    state.selectedId = id;
    try {
      state.detail = await api(`/api/experiments/${encodeURIComponent(id)}`);
    } catch (_) {
      state.detail = null;
    }
    renderExperiment();
  }

  async function loadData() {
    const [health, today, pattern, insights, experiments, next, minmax] = await Promise.all([
      api("/api/health"),
      api("/api/today"),
      api("/api/patterns?windowDays=90"),
      api("/api/insights"),
      api("/api/experiments"),
      api("/api/next"),
      api("/api/minmax"),
    ]);
    state.health = health;
    state.today = today;
    state.pattern = pattern;
    state.insights = insights;
    state.experiments = experiments;
    state.next = next;
    state.minmax = minmax;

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

    $("#store-meta").textContent = `${health.nodes} nodes · ${health.relationships} relationships · Relate ${health.relate}`;
    setBanner(`${health.person} · ${health.db.split("/").pop()}`);
    renderToday();
    renderEvidence();
    renderExperiment();
  }

  async function init() {
    bindTabs();
    try {
      await loadData();
    } catch (error) {
      $("#view-today").innerHTML = `<div class="card"><h2>Could not load WellLoop</h2><p class="error">${esc(error.message)}</p><p class="note">Run <code>make sample</code>, then reload.</p></div>`;
      setBanner("API unavailable");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
