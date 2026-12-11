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

  function renderTimeline(container, days) {
    const rows = (days || [])
      .filter((d) => Number.isInteger(d.dayIndex))
      .sort((a, b) => a.dayIndex - b.dayIndex);
    if (!rows.length) {
      container.innerHTML = '<p class="empty">No evidence days to plot.</p>';
      return;
    }

    const W = 960;
    const H = 330;
    const ml = 52;
    const mr = 18;
    const mt = 18;
    const topBottom = 170;
    const bottomTop = 210;
    const bottomBottom = 292;

    const minI = rows[0].dayIndex;
    const maxI = rows[rows.length - 1].dayIndex;
    const x = (i) =>
      ml + ((i - minI) / Math.max(1, maxI - minI)) * (W - ml - mr);

    const onsetValues = rows.map(onsetOf).filter((v) => v != null);
    const yMin = Math.max(0, Math.min(...onsetValues) - 20);
    const yMax = Math.max(...onsetValues) + 20;
    const yOnset = (v) =>
      topBottom - ((v - yMin) / Math.max(1, yMax - yMin)) * (topBottom - mt);

    const yEnergy = (v) => bottomBottom - (v / 10) * (bottomBottom - bottomTop);

    const parts = [];
    parts.push(
      `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Sleep onset and next-day energy over time">`
    );

    // onset grid
    for (let v = Math.ceil(yMin / 60) * 60; v <= yMax; v += 60) {
      const yy = yOnset(v);
      const label =
        v === 0 ? "22:00" : v === 60 ? "23:00" : v === 120 ? "00:00" : v === 180 ? "01:00" : `${v}m`;
      parts.push(
        `<line x1="${ml}" y1="${yy}" x2="${W - mr}" y2="${yy}" stroke="#e2ddd2" stroke-dasharray="2 4" />`
      );
      parts.push(
        `<text x="${ml - 8}" y="${yy + 4}" text-anchor="end" font-size="10" fill="#66757a">${label}</text>`
      );
    }

    // energy grid
    for (let v = 2; v <= 10; v += 2) {
      const yy = yEnergy(v);
      parts.push(
        `<line x1="${ml}" y1="${yy}" x2="${W - mr}" y2="${yy}" stroke="#e2ddd2" stroke-dasharray="2 4" />`
      );
      parts.push(
        `<text x="${ml - 8}" y="${yy + 4}" text-anchor="end" font-size="10" fill="#66757a">${v}</text>`
      );
    }

    parts.push(
      `<text x="${ml}" y="${mt - 4}" font-size="11" font-weight="700" fill="#66757a">NEXT-NIGHT SLEEP ONSET</text>`
    );
    parts.push(
      `<text x="${ml}" y="${bottomTop - 14}" font-size="11" font-weight="700" fill="#66757a">NEXT-DAY ENERGY / 10</text>`
    );

    // onset line
    const linePoints = rows
      .map((r) => {
        const v = onsetOf(r);
        return v == null ? null : `${x(r.dayIndex)},${yOnset(v)}`;
      })
      .filter(Boolean)
      .join(" ");
    parts.push(
      `<polyline points="${linePoints}" fill="none" stroke="#0d7c6b" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" opacity="0.75" />`
    );

    // points
    rows.forEach((r) => {
      const v = onsetOf(r);
      const e = energyOf(r);
      const xx = x(r.dayIndex);
      const color = r.caffeine ? "#b45309" : "#0d7c6b";
      const tip = `${fmtDate(r.date)} · ${r.caffeine ? "afternoon caffeine" : "no afternoon caffeine"} · onset ${v == null ? "missing" : `${v}m`} · energy ${e == null ? "missing" : e}`;
      if (v != null) {
        parts.push(
          `<circle cx="${xx}" cy="${yOnset(v)}" r="${r.caffeine ? 4 : 3}" fill="${color}"><title>${esc(tip)}</title></circle>`
        );
      } else {
        parts.push(
          `<text x="${xx}" y="${topBottom + 12}" text-anchor="middle" font-size="11" fill="#9ca3af"><title>${esc(tip)}</title>×</text>`
        );
      }
      if (e != null) {
        parts.push(
          `<circle cx="${xx}" cy="${yEnergy(e)}" r="3" fill="${r.caffeine ? "#d97706" : "#4f46e5"}"><title>${esc(tip)}</title></circle>`
        );
      }
    });

    // x labels
    const step = Math.max(1, Math.round(rows.length / 8));
    rows.forEach((r, idx) => {
      if (idx % step !== 0 && idx !== rows.length - 1) return;
      parts.push(
        `<text x="${x(r.dayIndex)}" y="${H - 12}" text-anchor="middle" font-size="10" fill="#66757a">${esc(fmtDate(r.date))}</text>`
      );
    });

    // caffeine ticks along the baseline
    rows.forEach((r) => {
      if (!r.caffeine) return;
      parts.push(
        `<line x1="${x(r.dayIndex)}" y1="${H - 30}" x2="${x(r.dayIndex)}" y2="${H - 24}" stroke="#b45309" stroke-width="2" />`
      );
    });

    parts.push("</svg>");
    container.innerHTML =
      parts.join("") +
      `<div class="legend">
        <span><i class="swatch" style="background:#b45309"></i>afternoon caffeine</span>
        <span><i class="swatch" style="background:#0d7c6b"></i>no afternoon caffeine</span>
        <span><i class="swatch" style="background:#4f46e5"></i>next-day energy</span>
        <span>× missing outcome</span>
      </div>`;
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
        : `95% CI ${Number(result.ciLow).toFixed(0)} to ${Number(result.ciHigh).toFixed(0)} min`;

    const phaseCard = (name, s) => `
      <div class="phase-card">
        <h4>${esc(name)}</h4>
        <div class="big">${s.meanOnset == null ? "—" : Number(s.meanOnset).toFixed(0)}</div>
        <div class="note">minutes after 22:00 · n=${s.n}</div>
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
