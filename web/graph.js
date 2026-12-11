(function () {
  "use strict";

  const esc = (value) =>
    String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");

  const fmtDate = (iso) => {
    if (!iso) return "";
    const d = new Date(iso + "T00:00:00");
    return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
  };

  const hasNextOutcome = (row) =>
    Object.prototype.hasOwnProperty.call(row, "nextOnsetMin");
  const onsetOf = (row) =>
    hasNextOutcome(row) ? row.nextOnsetMin : row.onsetMin;
  const energyOf = (row) =>
    hasNextOutcome(row) ? row.nextEnergy : row.energy;

  const onsetLabel = (v) => {
    if (v == null) return "missing";
    const total = 22 * 60 + Number(v);
    const hh = Math.floor(total / 60) % 24;
    const mm = Math.round(total % 60);
    return `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
  };

  function renderTimeline(container, days) {
    const rows = (days || [])
      .filter((d) => Number.isInteger(d.dayIndex))
      .sort((a, b) => a.dayIndex - b.dayIndex);
    if (!rows.length) {
      container.innerHTML = '<p class="empty">No evidence days to plot.</p>';
      return;
    }

    const W = 1000;
    const H = 268;
    const ml = 46;
    const mr = 18;
    const onsetTop = 26;
    const onsetBottom = 136;
    const energyTop = 176;
    const energyBottom = 236;

    const minI = rows[0].dayIndex;
    const maxI = rows[rows.length - 1].dayIndex;
    const x = (i) => ml + ((i - minI) / Math.max(1, maxI - minI)) * (W - ml - mr);

    const onsetValues = rows.map(onsetOf).filter((v) => v != null);
    const yMin = Math.max(0, Math.min(...onsetValues) - 20);
    const yMax = Math.max(...onsetValues) + 20;
    const yOnset = (v) => onsetBottom - ((v - yMin) / Math.max(1, yMax - yMin)) * (onsetBottom - onsetTop);
    const yEnergy = (v) => energyBottom - (v / 10) * (energyBottom - energyTop);

    const parts = [];
    parts.push(
      `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Sleep onset and next-day energy across the evidence window">`
    );
    parts.push(`<defs>
      <linearGradient id="evOnsetGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#8a78ed" stop-opacity="0.28"/>
        <stop offset="100%" stop-color="#8a78ed" stop-opacity="0"/>
      </linearGradient>
      <linearGradient id="evEnergyGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#f28bb8" stop-opacity="0.24"/>
        <stop offset="100%" stop-color="#f28bb8" stop-opacity="0"/>
      </linearGradient>
    </defs>`);

    // onset guides
    [0, 60, 120, 180]
      .filter((v) => v >= yMin && v <= yMax)
      .forEach((v) => {
        const yy = yOnset(v);
        parts.push(`<line x1="${ml}" y1="${yy.toFixed(1)}" x2="${W - mr}" y2="${yy.toFixed(1)}" stroke="#ece6f4" stroke-dasharray="2 5" />`);
        parts.push(`<text x="${ml - 8}" y="${(yy + 3.5).toFixed(1)}" text-anchor="end" font-size="10" fill="#a49db1">${onsetLabel(v)}</text>`);
      });

    // energy guides
    [2, 5, 8].forEach((v) => {
      const yy = yEnergy(v);
      parts.push(`<line x1="${ml}" y1="${yy.toFixed(1)}" x2="${W - mr}" y2="${yy.toFixed(1)}" stroke="#ece6f4" stroke-dasharray="2 5" />`);
      parts.push(`<text x="${ml - 8}" y="${(yy + 3.5).toFixed(1)}" text-anchor="end" font-size="10" fill="#a49db1">${v}</text>`);
    });

    parts.push(`<text x="${ml}" y="${onsetTop - 8}" font-size="10" font-weight="800" letter-spacing="0.08em" fill="#8274c5">NEXT-NIGHT SLEEP ONSET</text>`);
    parts.push(`<text x="${ml}" y="${energyTop - 10}" font-size="10" font-weight="800" letter-spacing="0.08em" fill="#c96b8f">NEXT-DAY ENERGY / 10</text>`);

    const areaPath = (getter, yFn, bottom) => {
      const pts = rows
        .filter((r) => getter(r) != null)
        .map((r) => `${x(r.dayIndex).toFixed(1)},${yFn(getter(r)).toFixed(1)}`);
      if (pts.length < 2) return "";
      return `M${pts[0].split(",")[0]},${bottom} L${pts.join(" L")} L${pts[pts.length - 1].split(",")[0]},${bottom} Z`;
    };
    const linePath = (getter, yFn) => {
      let d = "";
      let drawing = false;
      rows.forEach((r) => {
        const v = getter(r);
        if (v == null) {
          drawing = false;
          return;
        }
        d += `${drawing ? " L" : " M"}${x(r.dayIndex).toFixed(1)},${yFn(v).toFixed(1)}`;
        drawing = true;
      });
      return d;
    };

    parts.push(`<path d="${areaPath(onsetOf, yOnset, onsetBottom)}" fill="url(#evOnsetGrad)" />`);
    parts.push(`<path d="${areaPath(energyOf, yEnergy, energyBottom)}" fill="url(#evEnergyGrad)" />`);
    parts.push(`<path d="${linePath(onsetOf, yOnset)}" fill="none" stroke="#7b6cdb" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />`);
    parts.push(`<path d="${linePath(energyOf, yEnergy)}" fill="none" stroke="#e2779f" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />`);

    // month labels
    let lastMonth = "";
    rows.forEach((r) => {
      const month = r.date.slice(0, 7);
      if (month === lastMonth) return;
      lastMonth = month;
      const label = new Date(r.date + "T00:00:00").toLocaleDateString(undefined, { month: "short" });
      parts.push(`<text x="${x(r.dayIndex).toFixed(1)}" y="${H - 6}" text-anchor="middle" font-size="10" fill="#a49db1">${esc(label)}</text>`);
    });

    // points
    rows.forEach((r) => {
      const v = onsetOf(r);
      const e = energyOf(r);
      const px = x(r.dayIndex);
      const cls = r.caffeine ? "caf" : "nocaf";
      if (v != null) {
        parts.push(`<circle class="ev-pt ${cls}" cx="${px.toFixed(1)}" cy="${yOnset(v).toFixed(1)}" r="3.6" data-i="${r.dayIndex}" />`);
      } else {
        parts.push(`<text x="${px.toFixed(1)}" y="${onsetBottom + 1}" text-anchor="middle" font-size="11" fill="#c9c2d8">×</text>`);
      }
      if (e != null) {
        parts.push(`<circle class="ev-pt-e ${cls}" cx="${px.toFixed(1)}" cy="${yEnergy(e).toFixed(1)}" r="3" data-i="${r.dayIndex}" />`);
      }
    });

    parts.push(`<line id="ev-cursor" x1="${ml}" y1="${onsetTop}" x2="${ml}" y2="${energyBottom}" stroke="#a79ad4" stroke-width="1.2" stroke-dasharray="3 3" opacity="0" />`);
    parts.push("</svg>");

    const pick = rows.filter((r) => r.caffeine).slice(-1)[0] || rows[rows.length - 1];
    const detailHtml = (r) => {
      const onset = onsetOf(r);
      const energy = energyOf(r);
      return `<div class="ev-detail-head">
          <b>${esc(fmtDate(r.date))}</b>
          <span class="ev-chip ${r.caffeine ? "caf" : "nocaf"}">${r.caffeine ? "afternoon caffeine" : "no afternoon caffeine"}</span>
        </div>
        <div class="ev-detail-grid">
          <div><span>Next-night onset</span><b>${onsetLabel(onset)}</b></div>
          <div><span>Next-day energy</span><b>${energy == null ? "missing" : `${energy} / 10`}</b></div>
          <div><span>Habits</span><b>${esc((r.habits || []).join(", ") || "—")}</b></div>
        </div>`;
    };

    container.innerHTML = `
      <div class="ev-chart">${parts.join("")}<div class="ev-tip" hidden></div></div>
      <div class="ev-legend">
        <span><i class="ev-swatch caf"></i>caffeine day</span>
        <span><i class="ev-swatch nocaf"></i>no caffeine</span>
        <span><i class="ev-swatch missing"></i>missing outcome</span>
        <span class="ev-legend-note">Hover a day to inspect it</span>
      </div>
      <div class="ev-detail">${detailHtml(pick)}</div>`;

    const svg = container.querySelector("svg");
    const tip = container.querySelector(".ev-tip");
    const cursor = container.querySelector("#ev-cursor");
    const detail = container.querySelector(".ev-detail");
    if (!svg || !tip || !cursor || !detail) return;

    const point = svg.createSVGPoint();
    const nearest = (event) => {
      point.x = event.clientX;
      point.y = event.clientY;
      const loc = point.matrixTransform(svg.getScreenCTM().inverse());
      const target = minI + ((loc.x - ml) / (W - ml - mr)) * (maxI - minI);
      return rows.reduce(
        (best, row) => (Math.abs(row.dayIndex - target) < Math.abs(best.dayIndex - target) ? row : best),
        rows[0]
      );
    };
    const showTip = (event, row) => {
      const onset = onsetOf(row);
      const energy = energyOf(row);
      tip.innerHTML = `<b>${esc(fmtDate(row.date))}</b><span>${row.caffeine ? "afternoon caffeine" : "no caffeine"}</span><span>onset ${onsetLabel(onset)} · energy ${energy == null ? "missing" : energy}</span>`;
      tip.hidden = false;
      const rect = container.getBoundingClientRect();
      let left = event.clientX - rect.left + 14;
      if (left + 190 > rect.width) left = event.clientX - rect.left - 200;
      tip.style.left = `${Math.max(8, left)}px`;
      tip.style.top = `${Math.max(8, event.clientY - rect.top - 8)}px`;
    };

    svg.addEventListener("mousemove", (event) => {
      const row = nearest(event);
      cursor.setAttribute("x1", x(row.dayIndex).toFixed(1));
      cursor.setAttribute("x2", x(row.dayIndex).toFixed(1));
      cursor.setAttribute("opacity", "1");
      showTip(event, row);
    });
    svg.addEventListener("mouseleave", () => {
      tip.hidden = true;
      cursor.setAttribute("opacity", "0");
    });
    svg.addEventListener("click", (event) => {
      detail.innerHTML = detailHtml(nearest(event));
    });
  }

  function renderEvidenceTable(container, days) {
    const rows = (days || [])
      .filter((d) => Number.isInteger(d.dayIndex))
      .sort((a, b) => b.dayIndex - a.dayIndex);
    if (!rows.length) {
      container.innerHTML = '<p class="empty">No supporting records.</p>';
      return;
    }
    const body = rows
      .map((r) => {
        const onset = onsetOf(r);
        const energy = energyOf(r);
        return `<tr>
          <td>${esc(r.date)}</td>
          <td>${r.caffeine ? '<span class="badge amber">caffeine</span>' : '<span class="badge teal">no caffeine</span>'}</td>
          <td>${onset == null ? '<span class="badge red">missing</span>' : `${onset} min`}</td>
          <td>${energy == null ? '<span class="badge red">missing</span>' : energy}</td>
          <td>${esc((r.habits || []).join(", ") || "—")}</td>
        </tr>`;
      })
      .join("");
    container.innerHTML = `<table>
      <thead><tr><th>Day</th><th>Caffeine</th><th>Next sleep onset</th><th>Next energy</th><th>Habits</th></tr></thead>
      <tbody>${body}</tbody>
    </table>`;
  }

  function renderAdherence(container, checkins) {
    const rows = (checkins || []).slice().sort((a, b) => (a.date || "").localeCompare(b.date || ""));
    if (!rows.length) {
      container.innerHTML = '<p class="empty">No check-ins yet.</p>';
      return;
    }
    const cells = rows
      .map(
        (c) =>
          `<div class="cell ${esc(c.status)}" title="${esc(c.date)} · ${esc(c.status)}${c.notes ? " · " + esc(c.notes) : ""}"></div>`
      )
      .join("");
    container.innerHTML = `<div class="heatmap">${cells}</div>
      <div class="legend">
        <span><i class="swatch" style="background:#0d7c6b"></i>done</span>
        <span><i class="swatch" style="background:#b45309"></i>skipped</span>
        <span><i class="swatch" style="background:#d1d5db"></i>unknown</span>
      </div>`;
  }

  function renderPhaseComparison(container, detail) {
    const stats = detail.phasesDetail || {};
    const baseline = stats.baseline;
    const intervention = stats.intervention;
    if (!baseline || !intervention) {
      container.innerHTML = '<p class="empty">No phase data.</p>';
      return;
    }
    const result = detail.result || {};
    const delta = result.deltaOnsetMin;
    const deltaText =
      delta == null
        ? "Not evaluated"
        : `${delta > 0 ? "+" : ""}${Number(delta).toFixed(0)} min`;
    const direction =
      delta == null ? "" : delta < 0 ? "earlier during intervention" : "later during intervention";
    const ci =
      result.ciLow == null || result.ciHigh == null
        ? ""
        : `likely range ${Number(result.ciLow).toFixed(0)} to ${Number(result.ciHigh).toFixed(0)} min`;

    const phaseCard = (name, s) => `
      <div class="phase-card">
        <h4>${esc(name)}</h4>
        <div class="big">${s.meanOnset == null ? "—" : Number(s.meanOnset).toFixed(0)}</div>
        <div class="note">minutes after 22:00 · ${s.n} nights logged</div>
        <div class="note">energy ${s.meanEnergy == null ? "—" : Number(s.meanEnergy).toFixed(1)} · missing ${s.missingDays}</div>
      </div>`;

    container.innerHTML = `
      <div class="two-col">
        ${phaseCard("Baseline", baseline)}
        ${phaseCard("Intervention", intervention)}
      </div>
      <div class="row between mt-12">
        <div>
          <div class="eyebrow" style="margin:0">Change</div>
          <div style="font-family:ui-serif,Georgia,serif;font-size:24px;font-weight:600">${deltaText}</div>
          <div class="note">${esc(direction)}${ci ? " · " + esc(ci) : ""}</div>
        </div>
        <div style="text-align:right">
          <div class="eyebrow" style="margin:0">Adherence</div>
          <div style="font-family:ui-serif,Georgia,serif;font-size:24px;font-weight:600">${result.adherenceRate == null ? "—" : Math.round(result.adherenceRate * 100) + "%"}</div>
          <div class="note">${esc((intervention.adherence && `done ${intervention.adherence.done}, skipped ${intervention.adherence.skipped}, unknown ${intervention.adherence.unknown}`) || "")}</div>
        </div>
      </div>`;
  }

  window.WellLoopGraph = {
    renderTimeline,
    renderEvidenceTable,
    renderAdherence,
    renderPhaseComparison,
    fmtDate,
  };
})();
