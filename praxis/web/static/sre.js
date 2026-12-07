// Agent calibration: how far to trust an RCA agent, drawn from /api/sre.
//
// Read-only. Every number is computed by praxis.sre and arrives finished; this
// file only draws it. A group with too few reviewed reports draws no point.

(function () {
  const { esc, factorBars } = window.charts;
  const { panel, empty, api } = window.praxisUi;
  const view = document.getElementById("view");

  const pct = (value) => `${Math.round(Number(value) * 100)}%`;

  // Stated confidence on x, how often the agent was right on y. The diagonal is
  // a perfectly calibrated agent; a point below it claimed more than it earned.
  function reliability(groups) {
    const size = 300;
    const pad = 34;
    const left = 52;
    const span = size - pad - left;
    const x = (v) => left + Number(v) * span;
    const y = (v) => size - pad - Number(v) * (size - pad * 2);
    const ticks = [0, 0.25, 0.5, 0.75, 1]
      .map(
        (t) => `<line x1="${x(t)}" y1="${y(0)}" x2="${x(t)}" y2="${y(1)}" stroke="var(--line)"/>
          <line x1="${x(0)}" y1="${y(t)}" x2="${x(1)}" y2="${y(t)}" stroke="var(--line)"/>
          <text x="${x(t)}" y="${size - 14}" text-anchor="middle" fill="var(--text-faint)"
            font-size="10">${pct(t)}</text>
          <text x="${left - 6}" y="${y(t) + 3}" text-anchor="end" fill="var(--text-faint)"
            font-size="10">${pct(t)}</text>`,
      )
      .join("");
    const points = groups
      .filter((g) => g.measured)
      .map((g) => {
        const colour = g.lean === "calibrated" ? "var(--teal)" : "var(--violet)";
        return `<line x1="${x(g.mean_stated)}" y1="${y(g.mean_stated)}" x2="${x(g.mean_stated)}"
            y2="${y(g.hit_rate)}" stroke="${colour}" stroke-width="1.5" stroke-dasharray="3 3"/>
          <circle cx="${x(g.mean_stated)}" cy="${y(g.hit_rate)}" r="6" fill="${colour}"/>
          <text x="${x(g.mean_stated) + 10}" y="${y(g.hit_rate) + 4}" fill="var(--text)"
            font-size="11">${esc(g.alert_class)}</text>`;
      })
      .join("");
    const label = groups
      .filter((g) => g.measured)
      .map((g) => `${g.alert_class}: stated ${pct(g.mean_stated)}, right ${pct(g.hit_rate)}`)
      .join("; ");
    return `<svg class="chart sre-chart" viewBox="0 0 ${size} ${size}" width="100%" role="img"
        aria-label="Stated confidence against hit rate. ${esc(label)}">
        ${ticks}
        <line x1="${x(0)}" y1="${y(0)}" x2="${x(1)}" y2="${y(1)}" stroke="var(--line-strong)"
          stroke-width="1.2"/>
        ${points}
        <text x="${(left + size) / 2}" y="${size - 2}" text-anchor="middle" fill="var(--text-faint)"
          font-size="10.5">stated confidence</text>
        <text x="10" y="${size / 2 - 6}" text-anchor="middle" fill="var(--text-faint)" font-size="10.5"
          transform="rotate(-90 10 ${size / 2 - 6})">how often right</text>
      </svg>
      <p class="panel-note">On the line is calibrated. Below it, the agent claimed more than it
        earned.</p>`;
  }

  // The plain version first: two bars per alert class, said against earned.
  function saidVsRight(groups) {
    const measured = groups.filter((g) => g.measured);
    if (!measured.length) return "";
    const bar = (label, value, cls) =>
      `<div class="sre-row"><span class="sre-label">${label}</span>
        <span class="sre-track"><span class="sre-fill ${cls}" style="width:${pct(value)}"></span></span>
        <span class="sre-value">${pct(value)}</span></div>`;
    return measured
      .map(
        (g) => `<div class="sre-pair"><h4>${esc(g.alert_class)}</h4>
          ${bar("agent said", g.mean_stated, "said")}
          ${bar("actually right", g.hit_rate, "right")}
          <p class="panel-note" style="padding:var(--s2) 0 0">When this agent says
            ${pct(g.mean_stated)} sure, it has been right ${pct(g.hit_rate)} of the time
            (${g.reviewed} reviewed incidents). Trust it about ${pct(g.hit_rate)}.</p></div>`,
      )
      .join("");
  }

  function badge(group) {
    if (!group.measured) {
      const short = 5 - group.reviewed;
      return `<span class="tag tag-low">${group.reviewed} reviewed, ${short} short, no number</span>`;
    }
    return `<span class="sre-badge">stated ${pct(group.mean_stated)} → calibrated
      ${pct(group.hit_rate)} <span class="faint">(n=${group.reviewed})</span></span>`;
  }

  function groupCard(group) {
    const lean = group.lean ? `<span class="tag tag-medium">${esc(group.lean)}</span>` : "";
    const brier = group.brier ? `Brier ${Number(group.brier).toFixed(3)}` : "";
    const mttr = group.mttr ? esc(group.mttr.describe) : "";
    return `<article class="item">
        <div class="item-id">${esc(group.agent)}</div>
        <h3>${esc(group.alert_class)} ${lean}</h3>
        <div style="margin-top:10px">${badge(group)}</div>
        <div class="item-meta"><span>${group.reports} reports</span><span>${brier}</span></div>
        <p class="panel-note" style="padding:var(--s3) 0 0">${mttr}</p>
      </article>`;
  }

  function verdict(confirmed) {
    if (confirmed === null) return '<span class="faint">not reviewed</span>';
    return confirmed
      ? '<span class="is-holding">✓ right</span>'
      : '<span class="is-breached">✗ wrong</span>';
  }

  const RESULT = {
    held: ["is-holding", "✓ held"],
    breached: ["is-breached", "✗ breached"],
    unverifiable: ["is-unverified", "? unverifiable"],
  };

  function checkChips(checks) {
    return checks
      .map((c) => {
        const [cls, text] = RESULT[c.result] || ["", c.result];
        return `<div title="${esc(c.reason)}"><span class="${cls}">${text}</span>
          ${esc(c.statement)}</div>`;
      })
      .join("");
  }

  function incidentTable(incidents) {
    const rows = incidents
      .map(
        (i) => `<tr>
          <td><span class="item-id">${esc(i.id)}</span><br>${esc(i.service)}</td>
          <td>${esc(i.diagnosis)}<br><span class="faint">${esc(i.alert_class)}</span></td>
          <td class="num">${pct(i.stated_confidence)}</td>
          <td>${verdict(i.confirmed)}</td>
          <td>${checkChips(i.checks)}</td>
        </tr>`,
      )
      .join("");
    return `<div class="scroller"><table class="table">
        <thead><tr><th>Incident</th><th>Diagnosis</th><th class="num">Stated</th>
          <th>Review</th><th>Assumptions after the fact</th></tr></thead>
        <tbody>${rows}</tbody></table></div>`;
  }

  async function agents() {
    const data = await api("/api/sre");
    if (!data.available) {
      view.innerHTML = empty(
        `No RCA reports to read (${data.source}). ${data.error ?? ""} Set PRAXIS_SRE_REPORTS ` +
          "or run praxis serve --sre-reports <file>.",
      );
      return;
    }
    const o = data.outcomes;
    const measured = data.groups.filter((g) => g.measured);
    const bars = data.groups.map((g) => g.mttr).filter(Boolean);
    view.innerHTML =
      `<div class="list-head"><h2>${data.incidents.length} incidents</h2>
        <span class="faint">${measured.length} of ${data.groups.length} groups have enough
          reviewed reports to speak · refuses below n=${data.minimum_sample} ·
          ${o.held} held, ${o.breached} breached, ${o.unverifiable} unverifiable</span></div>` +
      `<div class="grid">
        <div class="stack">
          ${panel("What the agent said, against what it earned", saidVsRight(data.groups) + reliability(data.groups))}
        </div>
        <div class="stack span-rest">
          ${panel("Time-to-mitigate estimates", `<div class="bars">${factorBars(bars)}</div>`)}
        </div>
      </div>
      <div class="cards-grid" style="margin-top:var(--s4)">${data.groups.map(groupCard).join("")}</div>
      <div style="margin-top:var(--s4)">
        ${panel("Incidents and what the telemetry said afterwards", incidentTable(data.incidents))}
      </div>
      <p class="panel-note">Measures the agent's diagnoses against later telemetry. It does not
        prove what caused an incident. Source: ${esc(data.source)}.</p>`;
  }

  window.views = { ...(window.views || {}), agents };
})();
