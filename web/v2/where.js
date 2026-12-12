import { get, fmt, fmtPct } from "./data.js";

const TABS = [
  ["compare", "Compare methods"],
  ["run", "Run optimizer"],
  ["matters", "Where it matters"],
  ["money", "Money"],
  ["home", "Home/fleet/depots"],
  ["highways", "Highways"],
  ["road", "Road-distance check"],
];

function barRowHtml(label, fillHtml, valText, accent = false) {
  return `
    <div class="wb-bar-row">
      <span class="wb-bar-lbl${accent ? " accent" : ""}">${label}</span>
      <div class="wb-bar-track">${fillHtml}</div>
      <span class="wb-bar-val tabular-nums${accent ? " accent" : ""}">${valText}</span>
    </div>
  `;
}

async function renderCompare(panel) {
  const [summary, scenarios, baselines, curve] = await Promise.all([
    get("summary"),
    get("scenarios"),
    get("baselines"),
    get("curve"),
  ]);

  const opt = summary.optimize.groups;
  const gLight = opt.light;
  const gCar = opt.car;
  const l300 = gLight.budgets["300"];
  const c90 = gCar.budgets["90"];

  const ruleRange = (b) => {
    const a = [b.B2_demand_proportional * 100, b.B3_uncovered_greedy * 100];
    return [Math.round(Math.min(...a)), Math.round(Math.max(...a))];
  };
  const lRule = ruleRange(l300);
  const cRule = ruleRange(c90);
  const leadPts = Math.round(
    Math.min(l300.VANTAGE_milp * 100 - lRule[1], c90.VANTAGE_milp * 100 - cRule[1])
  );

  const sensRows = [
    ["2W/3W", "light", 300],
    ["Cars", "car", 90],
  ].map(([label, key, bud]) => {
    const grp = scenarios.groups[key];
    const cells = scenarios.setup.intensities.map((m) => {
      const r = grp.runs[`${m.toFixed(1)}_${bud}`];
      const v = Math.round(r.vantage * 100);
      const best = Math.round(Math.max(r.rule_demand, r.rule_uncovered) * 100);
      return { v, best, gap: v - best };
    });
    return { label, cells };
  });

  let blGrp = "light";
  let cvGrp = "light";
  let showGap = false;
  let cvIdx = 4;

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">How much better is the VANTAGE optimiser than simple rules?</h2>
            <p class="wb-card-sub">Share of peak-hour charging demand that can be served with 15 minutes or less average wait, after adding the new plugs. Same judge for all methods. What-if: registry scaled to the full official network.</p>
          </div>
        </div>

        <div style="display:flex;flex-wrap:wrap;gap:20px;margin-bottom:12px;font-size:12px;font-weight:600;color:var(--ink-muted);">
          <span style="display:inline-flex;align-items:center;gap:6px;"><span class="swatch" style="background:#D9D3C5;width:12px;height:12px;"></span>Today</span>
          <span style="display:inline-flex;align-items:center;gap:6px;"><span class="swatch" style="background:rgba(74,106,138,0.25);border:1px solid var(--slate-blue);width:18px;height:12px;"></span>Simple rules (range)</span>
          <span style="display:inline-flex;align-items:center;gap:6px;color:var(--ink);"><span class="swatch" style="background:var(--accent);width:12px;height:12px;"></span>VANTAGE</span>
        </div>

        <div class="wb-bar-group">
          <div>
            <div style="font-size:16px;font-weight:600;color:var(--ink);">2W/3W slow plugs</div>
            <div style="font-size:13px;color:var(--ink-muted);">300 plugs added</div>
          </div>
          <div style="display:flex;flex-direction:column;gap:8px;">
            ${barRowHtml(
              "Today",
              `<div class="wb-bar-fill" style="width:${(gLight.served_share_no_new_plugs * 100).toFixed(1)}%;background:#D9D3C5;"><span class="wb-bar-tip">Today: ${fmtPct(gLight.served_share_no_new_plugs, 0, true)}</span></div>`,
              fmtPct(gLight.served_share_no_new_plugs, 0, true)
            )}
            ${barRowHtml(
              "Simple rules",
              `<div class="wb-bar-band" style="left:${lRule[0]}%;width:${Math.max(1.5, lRule[1] - lRule[0])}%;"><span class="wb-bar-tip">Simple rules: ${lRule[0]}–${lRule[1]}%</span></div>`,
              `${lRule[0]}–${lRule[1]}%`
            )}
            ${barRowHtml(
              "VANTAGE",
              `<div class="wb-bar-fill" style="width:${(l300.VANTAGE_milp * 100).toFixed(1)}%;background:var(--accent);"><span class="wb-bar-tip">VANTAGE: ${fmtPct(l300.VANTAGE_milp, 0, true)}</span></div>`,
              `${fmtPct(l300.VANTAGE_milp, 0, true)} (300 plugs)`,
              true
            )}
          </div>
        </div>

        <div class="wb-bar-group">
          <div>
            <div style="font-size:16px;font-weight:600;color:var(--ink);">Cars fast plugs</div>
            <div style="font-size:13px;color:var(--ink-muted);">90 plugs added</div>
          </div>
          <div style="display:flex;flex-direction:column;gap:8px;">
            ${barRowHtml(
              "Today",
              `<div class="wb-bar-fill" style="width:${(gCar.served_share_no_new_plugs * 100).toFixed(1)}%;background:#D9D3C5;"><span class="wb-bar-tip">Today: ${fmtPct(gCar.served_share_no_new_plugs, 0, true)}</span></div>`,
              fmtPct(gCar.served_share_no_new_plugs, 0, true)
            )}
            ${barRowHtml(
              "Simple rules",
              `<div class="wb-bar-band" style="left:${cRule[0]}%;width:${Math.max(1.5, cRule[1] - cRule[0])}%;"><span class="wb-bar-tip">Simple rules: ${cRule[0]}–${cRule[1]}%</span></div>`,
              `${cRule[0]}–${cRule[1]}%`
            )}
            ${barRowHtml(
              "VANTAGE",
              `<div class="wb-bar-fill" style="width:${(c90.VANTAGE_milp * 100).toFixed(1)}%;background:var(--accent);"><span class="wb-bar-tip">VANTAGE: ${fmtPct(c90.VANTAGE_milp, 0, true)}</span></div>`,
              `${fmtPct(c90.VANTAGE_milp, 0, true)} (90 plugs)`,
              true
            )}
          </div>
        </div>

        <p class="fc-caption" style="margin-top:12px;color:var(--ink);">
          <span class="swatch" style="background:var(--accent);border-radius:50%;margin-right:6px;"></span>
          VANTAGE leads the best simple rule by about ${leadPts} points in both groups.
        </p>
      </section>

      <section class="wb-card wb-col-5">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Does the answer hold if charging use is different? (sensitivity)</h2>
            <p class="wb-card-sub">Charging use is an assumption, so we re-solve at 0.5×, 1× and 2× the baseline sessions per EV. Cells show VANTAGE / best simple rule, % of peak demand served.</p>
          </div>
        </div>

        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;">
          <label class="toggle-row" for="wb-gap-toggle" style="width:100%;font-size:13px;font-weight:600;">
            <span>Show the gap in points</span>
            <input class="toggle-input" id="wb-gap-toggle" type="checkbox">
            <span class="toggle-track" aria-hidden="true"></span>
          </label>
        </div>

        <table class="fc-table tabular-nums">
          <thead>
            <tr>
              <th>Group</th>
              <th class="num">0.5×</th>
              <th class="num">1×</th>
              <th class="num">2×</th>
            </tr>
          </thead>
          <tbody id="wb-sens-tbody"></tbody>
        </table>
      </section>

      <section class="wb-card wb-col-7">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Equal-budget comparison with 4 baselines and 2 ablations (real Delhi data)</h2>
            <p class="wb-card-sub">Same demand, same candidate sites, same judge, same budget. Share of peak demand served, at baseline charging use.</p>
          </div>
          <div class="seg-2" style="width:150px;" role="group" aria-label="Baselines vehicle group">
            <button class="seg-btn active" type="button" data-bl-grp="light">2W/3W</button>
            <button class="seg-btn" type="button" data-bl-grp="car">Cars</button>
          </div>
        </div>
        <div id="wb-bl-bars" style="display:flex;flex-direction:column;gap:10px;"></div>
      </section>

      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Coverage vs budget (diminishing returns)</h2>
          </div>
          <div class="seg-2" style="width:150px;" role="group" aria-label="Curve vehicle group">
            <button class="seg-btn active" type="button" data-cv-grp="light">2W/3W</button>
            <button class="seg-btn" type="button" data-cv-grp="car">Cars</button>
          </div>
        </div>

        <div style="display:grid;grid-template-columns:8fr 4fr;gap:24px;align-items:center;">
          <div>
            <svg id="wb-cv-svg" viewBox="0 0 600 220" style="width:100%;height:220px;display:block;cursor:ew-resize;" aria-label="Coverage vs budget curve"></svg>
          </div>
          <div class="wb-readout-box">
            <div style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;color:var(--ink-muted);">LIVE READOUT</div>
            <div id="wb-cv-readout" class="tabular-nums" style="margin-top:6px;font-family:var(--font-serif);font-size:20px;line-height:26px;font-weight:500;color:var(--ink);"></div>
            <div style="margin-top:12px;display:flex;gap:16px;font-size:12px;font-weight:600;color:var(--ink-muted);">
              <span><span style="color:var(--accent);">—</span> VANTAGE</span>
              <span><span style="color:var(--ink-muted);">—</span> Best simple rule</span>
            </div>
          </div>
        </div>
      </section>

      <footer class="wb-footer-strip">
        <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Assumed</span>
        <span>Indicative decision support. Transformer headroom is synthetic (assumption A-GRID-1).</span>
      </footer>
    </div>
  `;

  // Sensitivity table
  const sensTbody = document.getElementById("wb-sens-tbody");
  function renderSens() {
    sensTbody.innerHTML = sensRows
      .map(
        (r) => `
      <tr>
        <td style="font-weight:600;">${r.label}</td>
        ${r.cells
          .map((c) => {
            const txt = showGap ? `+${c.gap} pts` : `${c.v}% / ${c.best}%`;
            return `<td class="num best">${txt}</td>`;
          })
          .join("")}
      </tr>
    `
      )
      .join("");
  }
  document.getElementById("wb-gap-toggle").addEventListener("change", (e) => {
    showGap = e.target.checked;
    renderSens();
  });
  renderSens();

  // Baselines bars
  const blBarsEl = document.getElementById("wb-bl-bars");
  const BL_METHODS = [
    ["VANTAGE", "VANTAGE optimiser", true],
    ["B1_mop_3km_rule", "B1 3 km rule", false],
    ["B2_follow_demand", "B2 follow demand", false],
    ["B3_cover_uncovered", "B3 cover uncovered", false],
    ["B4_queue_grid_greedy", "B4 queue+grid", false],
    ["ablation_no_queue_model", "No queue model", false],
    ["ablation_no_grid_limit", "No grid limit", false],
  ];
  function renderBaselines() {
    const grp = baselines.groups[blGrp];
    const bud = blGrp === "light" ? "300" : "90";
    const row = grp.budgets[bud];
    blBarsEl.innerHTML = BL_METHODS.map(([k, lbl, isV]) => {
      const pct = Math.round(row[k] * 100);
      return barRowHtml(
        lbl,
        `<div class="wb-bar-fill" style="width:${pct}%;background:${isV ? "var(--accent)" : "#D9D3C5"};"><span class="wb-bar-tip">${lbl}: ${pct}%</span></div>`,
        `${pct}%`,
        isV
      );
    }).join("");
  }
  panel.querySelectorAll("[data-bl-grp]").forEach((btn) => {
    btn.addEventListener("click", () => {
      blGrp = btn.dataset.blGrp;
      panel.querySelectorAll("[data-bl-grp]").forEach((b) => b.classList.toggle("active", b === btn));
      renderBaselines();
    });
  });
  renderBaselines();

  // Coverage vs budget curve + draggable marker
  const cvSvg = document.getElementById("wb-cv-svg");
  const cvReadout = document.getElementById("wb-cv-readout");
  function renderCurve() {
    const pts = curve.groups[cvGrp].points;
    cvIdx = Math.max(0, Math.min(pts.length - 1, cvIdx));
    const W = 600, H = 220, L = 44, R = 16, T = 16, B = 28;
    const iw = W - L - R, ih = H - T - B;
    const maxP = pts[pts.length - 1].plugs || 1;
    const X = (p) => L + (p / maxP) * iw;
    const Y = (v) => T + ih - v * ih;
    const ln = (k) => pts.map((q, i) => `${i ? "L" : "M"}${X(q.plugs).toFixed(1)},${Y(q[k]).toFixed(1)}`).join(" ");
    const cur = pts[cvIdx];
    const mx = X(cur.plugs).toFixed(1);

    let grid = "";
    [0, 0.25, 0.5, 0.75, 1].forEach((t) => {
      const y = Y(t).toFixed(1);
      grid += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="${t === 0 ? "#C9C2B5" : "#EFEAE0"}" stroke-width="1"></line>`;
      grid += `<text x="${L - 8}" y="${Number(y) + 4}" text-anchor="end" fill="#5E5B52" font-size="11" class="tabular-nums">${Math.round(t * 100)}%</text>`;
    });

    cvSvg.innerHTML = `
      ${grid}
      <path d="${ln("b4_greedy")}" fill="none" stroke="#5E5B52" stroke-width="2" stroke-dasharray="4 3"></path>
      <path d="${ln("vantage")}" fill="none" stroke="#0F6B5C" stroke-width="2.5"></path>
      <line x1="${mx}" x2="${mx}" y1="${T}" y2="${T + ih}" stroke="#1C1B18" stroke-dasharray="3 3" stroke-width="1"></line>
      <circle cx="${mx}" cy="${Y(cur.b4_greedy).toFixed(1)}" r="4" fill="#5E5B52" stroke="#FFFFFF" stroke-width="1.5"></circle>
      <circle cx="${mx}" cy="${Y(cur.vantage).toFixed(1)}" r="4.5" fill="#0F6B5C" stroke="#FFFFFF" stroke-width="1.5"></circle>
      <rect x="${Number(mx) - 5}" y="${T + ih - 5}" width="10" height="10" rx="2" fill="#0F6B5C"></rect>
      <text x="${L}" y="${H - 8}" fill="#5E5B52" font-size="11">0</text>
      <text x="${W - R}" y="${H - 8}" text-anchor="end" fill="#5E5B52" font-size="11">${fmt(maxP)} plugs</text>
    `;
    cvReadout.textContent = `At ${fmt(cur.plugs)} plugs: VANTAGE ${fmtPct(cur.vantage, 0, true)} vs rule ${fmtPct(cur.b4_greedy, 0, true)}`;
  }

  let cvDrag = false;
  const pickCvIdx = (clientX) => {
    const rect = cvSvg.getBoundingClientRect();
    const pts = curve.groups[cvGrp].points;
    const t = Math.max(0, Math.min(1, (clientX - rect.left - (44 / 600) * rect.width) / (((600 - 60) / 600) * rect.width)));
    cvIdx = Math.round(t * (pts.length - 1));
    renderCurve();
  };
  cvSvg.addEventListener("mousedown", (e) => {
    cvDrag = true;
    pickCvIdx(e.clientX);
  });
  window.addEventListener("mouseup", () => (cvDrag = false));
  cvSvg.addEventListener("mousemove", (e) => {
    if (cvDrag) pickCvIdx(e.clientX);
  });

  panel.querySelectorAll("[data-cv-grp]").forEach((btn) => {
    btn.addEventListener("click", () => {
      cvGrp = btn.dataset.cvGrp;
      panel.querySelectorAll("[data-cv-grp]").forEach((b) => b.classList.toggle("active", b === btn));
      cvIdx = 4;
      renderCurve();
    });
  });
  renderCurve();
}

async function renderRunOptimizer(panel) {
  let group = "light";
  let mode = "plugs";
  let budget = 300;
  let grid = "1";
  let network = "0";
  let lastRes = null;

  panel.innerHTML = `
    <div class="wb-bento">
      <div class="wb-col-12">
        <h2 class="wb-card-title" style="font-size:24px;line-height:30px;">Run the optimizer now (live)</h2>
        <p class="wb-card-sub">Pick the vehicle type and a budget. The solver runs on the server and returns sites in seconds (target: under 60 s).</p>
      </div>

      <section class="wb-card wb-col-5" style="display:flex;flex-direction:column;justify-content:space-between;gap:20px;">
        <div style="display:flex;flex-direction:column;gap:16px;">
          <div>
            <div class="acc-subhead">Vehicle type</div>
            <div class="seg-2" role="group" aria-label="Vehicle type">
              <button class="seg-btn active" type="button" data-ro-grp="light">2W/3W slow plugs</button>
              <button class="seg-btn" type="button" data-ro-grp="car">Cars fast plugs</button>
            </div>
          </div>

          <div>
            <div class="acc-subhead">Budget in</div>
            <div class="seg-2" role="group" aria-label="Budget mode">
              <button class="seg-btn active" type="button" data-ro-mode="plugs">Plugs</button>
              <button class="seg-btn" type="button" data-ro-mode="crore">Rupees (crore, trenching)</button>
            </div>
          </div>

          <div>
            <div style="display:flex;align-items:center;justify-content:space-between;border:1px solid var(--border-warm);border-radius:var(--radius-sm);background:var(--bg-page);padding:8px 12px;margin-bottom:10px;">
              <button class="map-zoom-btn" id="ro-dec" type="button" style="border:1px solid var(--border-warm);border-radius:4px;background:var(--bg-card);" aria-label="Decrease budget">−</button>
              <div class="tabular-nums"><strong id="ro-bud-val" style="font-family:var(--font-serif);font-size:20px;">300</strong> <span id="ro-bud-unit" style="font-size:13px;color:var(--ink-muted);">plugs</span></div>
              <button class="map-zoom-btn" id="ro-inc" type="button" style="border:1px solid var(--border-warm);border-radius:4px;background:var(--bg-card);" aria-label="Increase budget">+</button>
            </div>
            <input class="plan-range" id="ro-bud-slider" type="range" min="50" max="1000" step="50" value="300" aria-label="Budget slider">
          </div>

          <div>
            <div class="acc-subhead">Grid</div>
            <div class="seg-2" role="group" aria-label="Grid headroom">
              <button class="seg-btn active" type="button" data-ro-grid="1">Central headroom</button>
              <button class="seg-btn" type="button" data-ro-grid="0.5">Tight (headroom ×0.5)</button>
            </div>
          </div>

          <div>
            <div class="acc-subhead">Distance</div>
            <div class="seg-2" role="group" aria-label="Distance mode">
              <button class="seg-btn active" type="button" data-ro-net="0">Straight line × 1.3</button>
              <button class="seg-btn" type="button" data-ro-net="1">Road network</button>
            </div>
          </div>
        </div>

        <div>
          <button class="btn-primary" id="ro-run-btn" type="button" style="width:100%;justify-content:center;border:none;cursor:pointer;">Run optimizer</button>
          <p id="ro-status" class="fc-caption" style="margin-top:8px;min-height:18px;"></p>
        </div>
      </section>

      <section class="wb-card wb-col-7" style="display:flex;flex-direction:column;gap:18px;">
        <div id="ro-bars" style="display:flex;flex-direction:column;gap:10px;">
          ${barRowHtml("Served today", `<div class="wb-bar-fill" style="width:0%;background:#D9D3C5;"></div>`, "–")}
          ${barRowHtml("→ After VANTAGE", `<div class="wb-bar-fill" style="width:0%;background:var(--accent);"></div>`, "–", true)}
          ${barRowHtml("→ Best simple rule", `<div class="wb-bar-fill" style="width:0%;background:#C9C2B5;"></div>`, "–")}
        </div>

        <div style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;padding-top:14px;border-top:1px solid var(--border-warm);">
          <div style="background:var(--bg-page);border-radius:var(--radius-sm);padding:10px;"><div style="font-size:11px;color:var(--ink-muted);font-weight:600;">Plugs</div><div id="ro-k-plugs" class="tabular-nums" style="font-size:16px;font-weight:600;margin-top:2px;">–</div></div>
          <div style="background:var(--bg-page);border-radius:var(--radius-sm);padding:10px;"><div style="font-size:11px;color:var(--ink-muted);font-weight:600;">Sites</div><div id="ro-k-sites" class="tabular-nums" style="font-size:16px;font-weight:600;margin-top:2px;">–</div></div>
          <div style="background:var(--bg-page);border-radius:var(--radius-sm);padding:10px;"><div style="font-size:11px;color:var(--ink-muted);font-weight:600;">Cost (₹ cr)</div><div id="ro-k-cost" class="tabular-nums" style="font-size:16px;font-weight:600;margin-top:2px;">–</div></div>
          <div style="background:var(--bg-page);border-radius:var(--radius-sm);padding:10px;"><div style="font-size:11px;color:var(--ink-muted);font-weight:600;">Solver time</div><div id="ro-k-sec" class="tabular-nums" style="font-size:16px;font-weight:600;margin-top:2px;">–</div></div>
          <div style="background:var(--bg-page);border-radius:var(--radius-sm);padding:10px;"><div style="font-size:11px;color:var(--ink-muted);font-weight:600;">Within 60 s</div><div id="ro-k-ok" style="font-size:16px;font-weight:600;margin-top:2px;color:var(--accent);">–</div></div>
        </div>

        <div style="position:relative;background:var(--bg-page);border:1px solid var(--border-warm);border-radius:var(--radius-md);height:260px;overflow:hidden;">
          <svg id="ro-svg" viewBox="0 0 600 260" style="width:100%;height:100%;display:block;" aria-label="Recommended sites map"></svg>
          <div id="ro-tip" class="map-tooltip hidden"></div>
          <button id="ro-exp-csv" class="export-btn" type="button" disabled style="position:absolute;bottom:10px;right:10px;">Export sites (CSV)</button>
        </div>
      </section>

      <footer class="wb-footer-strip">
        <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>INDICATIVE</span>
        <span>INDICATIVE. What-if full official network; synthetic transformer headroom (A-GRID-1); plug prices from the BRPL booklet 2023, site and trenching costs assumed.</span>
      </footer>
    </div>
  `;

  const slider = document.getElementById("ro-bud-slider");
  const budValEl = document.getElementById("ro-bud-val");
  const budUnitEl = document.getElementById("ro-bud-unit");
  const runBtn = document.getElementById("ro-run-btn");
  const statusEl = document.getElementById("ro-status");
  const svgEl = document.getElementById("ro-svg");
  const tipEl = document.getElementById("ro-tip");
  const expBtn = document.getElementById("ro-exp-csv");

  const syncBudget = (v) => {
    const min = Number(slider.min);
    const max = Number(slider.max);
    budget = Math.max(min, Math.min(max, v));
    slider.value = String(budget);
    budValEl.textContent = String(budget);
  };

  panel.querySelectorAll("[data-ro-grp]").forEach((b) =>
    b.addEventListener("click", () => {
      group = b.dataset.roGrp;
      panel.querySelectorAll("[data-ro-grp]").forEach((x) => x.classList.toggle("active", x === b));
    })
  );
  panel.querySelectorAll("[data-ro-mode]").forEach((b) =>
    b.addEventListener("click", () => {
      mode = b.dataset.roMode;
      panel.querySelectorAll("[data-ro-mode]").forEach((x) => x.classList.toggle("active", x === b));
      if (mode === "crore") {
        slider.min = "1";
        slider.max = "40";
        slider.step = "1";
        budUnitEl.textContent = "crore ₹";
        syncBudget(3);
      } else {
        slider.min = "50";
        slider.max = "1000";
        slider.step = "50";
        budUnitEl.textContent = "plugs";
        syncBudget(300);
      }
    })
  );
  panel.querySelectorAll("[data-ro-grid]").forEach((b) =>
    b.addEventListener("click", () => {
      grid = b.dataset.roGrid;
      panel.querySelectorAll("[data-ro-grid]").forEach((x) => x.classList.toggle("active", x === b));
    })
  );
  panel.querySelectorAll("[data-ro-net]").forEach((b) =>
    b.addEventListener("click", () => {
      network = b.dataset.roNet;
      panel.querySelectorAll("[data-ro-net]").forEach((x) => x.classList.toggle("active", x === b));
    })
  );

  slider.addEventListener("input", () => syncBudget(Number(slider.value)));
  document.getElementById("ro-dec").addEventListener("click", () => syncBudget(budget - Number(slider.step)));
  document.getElementById("ro-inc").addEventListener("click", () => syncBudget(budget + Number(slider.step)));

  runBtn.addEventListener("click", async () => {
    const t0 = performance.now();
    runBtn.disabled = true;
    const timer = setInterval(() => {
      runBtn.textContent = `Solving… ${((performance.now() - t0) / 1000).toFixed(0)} s`;
    }, 250);
    statusEl.textContent = "Running MILP solver on server…";
    try {
      const qs = `group=${group}&${mode === "crore" ? "crore" : "plugs"}=${budget}&grid=${grid}&network=${network}`;
      const res = await fetch(`/api/optimize?${qs}`);
      if (!res.ok) throw new Error((await res.json()).detail || res.status);
      const o = await res.json();
      lastRes = o;
      const nowP = Math.round(o.served_now * 100);
      const aftP = Math.round(o.served_after * 100);
      const ruleP = Math.round(Math.max(o.rule_demand_proportional, o.rule_uncovered_greedy) * 100);
      document.getElementById("ro-bars").innerHTML = `
        ${barRowHtml("Served today", `<div class="wb-bar-fill" style="width:${nowP}%;background:#D9D3C5;"></div>`, `${nowP}%`)}
        ${barRowHtml("→ After VANTAGE", `<div class="wb-bar-fill" style="width:${aftP}%;background:var(--accent);"></div>`, `${aftP}%`, true)}
        ${barRowHtml("→ Best simple rule", `<div class="wb-bar-fill" style="width:${ruleP}%;background:#C9C2B5;"></div>`, `${ruleP}%`)}
      `;
      document.getElementById("ro-k-plugs").textContent = fmt(o.plugs);
      document.getElementById("ro-k-sites").textContent = fmt(o.sites_used);
      document.getElementById("ro-k-cost").textContent = `₹${o.cost_crore}`;
      document.getElementById("ro-k-sec").textContent = `${o.seconds} s`;
      document.getElementById("ro-k-ok").textContent = o.within_60s ? "Yes" : "No";
      statusEl.textContent = `Done in ${((performance.now() - t0) / 1000).toFixed(1)} s (${o.distance_mode}).`;
      expBtn.disabled = false;

      svgEl.innerHTML = o.sites
        .map((s, idx) => {
          const x = (((s.lon - 76.84) / (77.36 - 76.84)) * 560 + 20).toFixed(1);
          const y = (((28.9 - s.lat) / (28.9 - 28.4)) * 220 + 20).toFixed(1);
          const r = (3 + Math.sqrt(s.plugs) * 1.4).toFixed(1);
          return `<circle cx="${x}" cy="${y}" r="${r}" fill="#0F6B5C" fill-opacity="0.85" stroke="#FFFFFF" stroke-width="1.2" data-sidx="${idx}" style="cursor:pointer;"></circle>`;
        })
        .join("");

      svgEl.querySelectorAll("circle").forEach((c) => {
        c.addEventListener("mouseenter", (e) => {
          const s = o.sites[Number(c.dataset.sidx)];
          tipEl.textContent = `${s.kind}, ${s.plugs} plugs`;
          tipEl.classList.remove("hidden");
          const rect = svgEl.getBoundingClientRect();
          tipEl.style.left = `${e.clientX - rect.left + 10}px`;
          tipEl.style.top = `${Math.max(8, e.clientY - rect.top - 30)}px`;
        });
        c.addEventListener("mouseleave", () => tipEl.classList.add("hidden"));
      });
    } catch (err) {
      statusEl.textContent = /Unexpected token|Failed to fetch|NetworkError/i.test(err.message)
        ? "the API is not running"
        : `Error: ${err.message}`;
    } finally {
      clearInterval(timer);
      runBtn.disabled = false;
      runBtn.textContent = "Run optimizer";
    }
  });

  expBtn.addEventListener("click", () => {
    if (!lastRes) return;
    const csv =
      "lat,lon,plugs,kind\n" +
      lastRes.sites.map((s) => `${s.lat},${s.lon},${s.plugs},${s.kind}`).join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = `vantage_live_${group}_${budget}${mode}.csv`;
    a.click();
  });
}

async function renderWhereMatters(panel) {
  const st = await get("states");

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">National view: the charging job by state (top 12 of ${st.states.length}; India ${fmt(st.india_total_evs)} EVs)</h2>
            <p class="wb-card-sub">State-level EV fleet and estimated public + depot charge points needed today.</p>
          </div>
        </div>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>State</th>
                <th class="num">EVs</th>
                <th class="num">2W+3W</th>
                <th class="num">Cars</th>
                <th class="num">Public plugs needed</th>
                <th class="num">Depot plugs</th>
              </tr>
            </thead>
            <tbody>
              ${st.states
                .slice(0, 12)
                .map(
                  (r) => `
                <tr>
                  <td style="font-weight:600;">${r.state}</td>
                  <td class="num">${fmt(r.Total)}</td>
                  <td class="num">${fmt(r["2W"] + r["3W"])}</td>
                  <td class="num">${fmt(r.Car)}</td>
                  <td class="num" style="font-weight:600;color:var(--accent);">${fmt(r.public_plugs_needed)}</td>
                  <td class="num">${fmt(r.depot_plugs_needed)}</td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </section>

      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Delhi districts: new index beside the old ratio</h2>
            <p class="wb-card-sub">Comparing the legacy EVs-per-point ratio with the median Charging Adequacy Index (CAI &lt; 1 = under-served).</p>
          </div>
        </div>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>District</th>
                <th class="num">EVs (by population)</th>
                <th class="num">Old ratio: EVs per charge point</th>
                <th class="num">CAI 2W/3W median</th>
                <th class="num">CAI cars median</th>
              </tr>
            </thead>
            <tbody>
              ${st.districts
                .map((d) => {
                  const ratio =
                    d.legacy_evs_per_point == null
                      ? '<span style="color:var(--gap-red);font-weight:600;">no known stations</span>'
                      : fmt(d.legacy_evs_per_point);
                  const lLow = d.cai_light_median < 1;
                  const cLow = d.cai_car_median < 1;
                  return `
                    <tr>
                      <td style="font-weight:600;">${d.district}</td>
                      <td class="num">${fmt(d.evs_assumed)}</td>
                      <td class="num">${ratio}</td>
                      <td class="num" style="font-weight:600;color:${lLow ? "var(--gap-red)" : "var(--accent)"};">${fmt(d.cai_light_median, 2)}</td>
                      <td class="num" style="font-weight:600;color:${cLow ? "var(--gap-red)" : "var(--accent)"};">${fmt(d.cai_car_median, 2)}</td>
                    </tr>
                  `;
                })
                .join("")}
            </tbody>
          </table>
        </div>
        <p class="fc-caption" style="margin-top:12px;">${st.note}</p>
      </section>
    </div>
  `;
}

async function renderMoney(panel) {
  const [ca, pl] = await Promise.all([get("costaware"), get("plan")]);
  let grp = "ALL";

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Plan by money, not by plug count (trenching inside the budget)</h2>
            <p class="wb-card-sub">Same rupee spend. Left: plan that counts plugs only, then priced. Right: plan that knows each site's cable and civil cost. Share of peak demand served.</p>
          </div>
          <div style="display:flex;align-items:center;gap:12px;">
            <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Assumed</span>
            <div class="fc-chip-group" role="group" aria-label="Filter by vehicle group">
              <button class="fc-cls-chip active" type="button" data-mn-grp="ALL">All</button>
              <button class="fc-cls-chip" type="button" data-mn-grp="light">2W/3W</button>
              <button class="fc-cls-chip" type="button" data-mn-grp="car">Cars</button>
            </div>
          </div>
        </div>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>Type</th>
                <th class="num">Plug budget</th>
                <th class="num">Same spend</th>
                <th class="num">Plug-count plan</th>
                <th class="num">Cost-aware plan</th>
              </tr>
            </thead>
            <tbody id="mn-ca-tbody"></tbody>
          </table>
        </div>
        <p class="fc-caption" style="margin-top:12px;">${ca.note}</p>
      </section>

      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Cost of each plan (hardware type and trenching)</h2>
            <p class="wb-card-sub">Rupee figures are ASSUMPTIONS (C-COST-1 per plug, C-COST-2 trenching per site by type), shown ±40%, not quotes.</p>
          </div>
          <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Assumed</span>
        </div>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>Plan</th>
                <th>Hardware</th>
                <th class="num">Sites</th>
                <th class="num">Plugs</th>
                <th class="num">Total cost</th>
                <th class="num">Trenching share</th>
              </tr>
            </thead>
            <tbody>
              ${Object.entries(pl.plans)
                .map(
                  ([k, v]) => `
                <tr>
                  <td style="font-weight:600;">${k.replace("_", " +")} plugs</td>
                  <td>${v.hardware}</td>
                  <td class="num">${fmt(v.sites)}</td>
                  <td class="num">${fmt(v.plugs)}</td>
                  <td class="num">₹${v.total_cr} cr <span style="color:var(--ink-muted);font-size:12px;">(${v.total_cr_range[0]}–${v.total_cr_range[1]})</span></td>
                  <td class="num">${v.trenching_share_pct}%</td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
        <p class="fc-caption" style="margin-top:12px;">Solver: median ${pl.solver.median_seconds} s, slowest ${pl.solver.max_seconds} s over ${pl.solver.runs} recorded runs (target ${pl.solver.target_seconds} s).</p>
      </section>
    </div>
  `;

  const tbody = document.getElementById("mn-ca-tbody");
  function renderRows() {
    const keys = grp === "ALL" ? Object.keys(ca.groups) : [grp];
    let html = "";
    keys.forEach((g) => {
      const label = g === "light" ? "2W/3W slow" : "Cars fast";
      Object.entries(ca.groups[g].budgets).forEach(([b, x]) => {
        html += `
          <tr>
            <td style="font-weight:600;">${label}</td>
            <td class="num">${b} plugs</td>
            <td class="num">₹${x.spend_cr} cr</td>
            <td class="num">${fmtPct(x.plug_count_plan.served * 100, 1)} <span style="color:var(--ink-muted);font-size:12px;">(${x.plug_count_plan.sites} sites)</span></td>
            <td class="num" style="font-weight:600;color:var(--accent);">${fmtPct(x.cost_aware_plan.served * 100, 1)} <span style="color:var(--ink-muted);font-size:12px;font-weight:400;">(${x.cost_aware_plan.sites} sites, ${x.cost_aware_plan.plugs} plugs)</span></td>
          </tr>
        `;
      });
    });
    tbody.innerHTML = html;
  }

  panel.querySelectorAll("[data-mn-grp]").forEach((btn) => {
    btn.addEventListener("click", () => {
      grp = btn.dataset.mnGrp;
      panel.querySelectorAll("[data-mn-grp]").forEach((b) => b.classList.toggle("active", b === btn));
      renderRows();
    });
  });
  renderRows();
}

async function renderHomeFleetDepots(panel) {
  const [hm, fl, dp] = await Promise.all([get("home"), get("fleet"), get("depots")]);
  let hmGrp = "light";

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-8" style="grid-column:span 8;">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Home charging: how much does it change the picture?</h2>
            <p class="wb-card-sub">Home access and daily need are ASSUMED (A-HOME, A-NEED). More home charging lowers the queue but barely changes coverage, because most of the gap is places with no charger in reach.</p>
          </div>
          <div style="display:flex;align-items:center;gap:10px;">
            <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Assumed</span>
            <div class="seg-2" style="width:140px;" role="group" aria-label="Home charging vehicle group">
              <button class="seg-btn active" type="button" data-hm-grp="light">2W/3W</button>
              <button class="seg-btn" type="button" data-hm-grp="car">Cars</button>
            </div>
          </div>
        </div>
        <div id="hm-body"></div>
      </section>

      <section class="wb-card wb-col-4" style="grid-column:span 4;">
        <div class="wb-card-head">
          <h2 class="wb-card-title">Fleet-only chargers</h2>
        </div>
        <div style="font-family:var(--font-serif);font-size:32px;line-height:38px;font-weight:500;color:var(--ink);" class="tabular-nums">${fl.flagged.length} of ${fl.records}</div>
        <p class="wb-card-sub" style="margin-top:6px;">records flagged by name (${fl.pct_points_removed}% of plugs).</p>
        <p class="fc-caption" style="margin-top:12px;">${fl.kind}.</p>
      </section>

      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Bus and goods depots: plugs by district</h2>
            <p class="wb-card-sub">Total across Delhi: ${fmt(dp.total_now)} depot plugs now → ${fmt(dp.total_2030_base)} in 2030 (base).</p>
          </div>
          <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Assumed</span>
        </div>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>District</th>
                <th class="num">Share of residents</th>
                <th class="num">Depot plugs now</th>
                <th class="num">2030 base</th>
                <th class="num">2030 range</th>
              </tr>
            </thead>
            <tbody>
              ${dp.rows
                .map(
                  (r) => `
                <tr>
                  <td style="font-weight:600;">${r.district}</td>
                  <td class="num">${r.pop_share_pct}%</td>
                  <td class="num">${fmt(r.depot_plugs_now)}</td>
                  <td class="num" style="font-weight:600;color:var(--accent);">${fmt(r.depot_plugs_2030_base)}</td>
                  <td class="num">${fmt(r.range_2030[0])}–${fmt(r.range_2030[1])}</td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
        <p class="fc-caption" style="margin-top:12px;">${dp.kind} ${dp.data_needed}</p>
      </section>
    </div>
  `;

  const hmBody = document.getElementById("hm-body");
  function renderHome() {
    const g = hm.groups[hmGrp];
    const basePct = Math.round(g.baseline_home_access * 100);
    hmBody.innerHTML = `
      <p class="fc-caption" style="margin:0 0 12px;"><b>${g.label}</b> (assumed home access today: ${basePct}%)</p>
      <table class="fc-table ncr-table tabular-nums">
        <thead>
          <tr>
            <th>Home access</th>
            <th class="num">Public load vs baseline</th>
            <th class="num">Peak demand served today</th>
          </tr>
        </thead>
        <tbody>
          ${g.rows
            .map((r) => {
              const isBase = Math.round(r.home_access * 100) === basePct;
              return `
                <tr${isBase ? ' style="background:var(--bg-accent-soft);"' : ""}>
                  <td style="font-weight:600;">${Math.round(r.home_access * 100)}% can charge at home</td>
                  <td class="num">${r.public_load_vs_baseline}×</td>
                  <td class="num" style="font-weight:600;color:var(--accent);">${(Math.round(r.peak_demand_served_today * 1000) / 10).toFixed(1)}%</td>
                </tr>
              `;
            })
            .join("")}
        </tbody>
      </table>
    `;
  }

  panel.querySelectorAll("[data-hm-grp]").forEach((btn) => {
    btn.addEventListener("click", () => {
      hmGrp = btn.dataset.hmGrp;
      panel.querySelectorAll("[data-hm-grp]").forEach((b) => b.classList.toggle("active", b === btn));
      renderHome();
    });
  });
  renderHome();
}

function corridorCardHtml(c, titlePrefix) {
  const W = 900;
  const sx = (km) => (20 + (km / c.length_km) * (W - 40)).toFixed(1);
  const knownDots = (c.known_fast_km || [])
    .map((k) => `<circle cx="${sx(k)}" cy="36" r="5" fill="#9AA7B4"></circle>`)
    .join("");
  const newDots = (c.new_site_km || [])
    .map((k) => `<circle cx="${sx(k)}" cy="36" r="6" fill="#0F6B5C" stroke="#FFFFFF" stroke-width="1.5"></circle>`)
    .join("");
  const wps = (c.waypoints || [])
    .map(
      (w) =>
        `<text x="${sx(w.km)}" y="68" font-size="10" fill="#5E5B52" text-anchor="middle">${w.name.split(" ")[0]}</text>`
    )
    .join("");
  const qRows = Object.entries(c.queue_per_stop || {})
    .map(
      ([k, v]) => `
      <tr>
        <td style="font-weight:600;">${k}</td>
        <td class="num">${fmt(v.ev_per_day)}</td>
        <td class="num">${v.erlangs_per_stop}</td>
        <td class="num" style="font-weight:600;color:var(--accent);">${v.plugs_per_stop}</td>
      </tr>
    `
    )
    .join("");

  return `
    <section class="wb-card wb-col-12">
      <div class="wb-card-head">
        <div>
          <h2 class="wb-card-title">${titlePrefix}: ${c.corridor} (${fmt(c.length_km)} km)</h2>
          <p class="wb-card-sub">Rule: a fast charger at least every <b>${c.rule_km} km</b>. Longest gap: <b>${fmt(c.max_gap_before_km)} km</b> before → <b style="color:var(--accent);">${fmt(c.max_gap_after_km)} km</b> after (${(c.new_site_km || []).length} new stops).</p>
        </div>
      </div>

      <svg viewBox="0 0 ${W} 82" style="width:100%;height:82px;display:block;margin-bottom:8px;">
        <line x1="20" y1="36" x2="${W - 20}" y2="36" stroke="#C9C2B5" stroke-width="3"></line>
        ${knownDots}${newDots}${wps}
      </svg>

      <div style="display:flex;flex-wrap:wrap;gap:16px;margin-bottom:14px;font-size:12px;color:var(--ink-muted);">
        <span><span class="swatch" style="background:#9AA7B4;border-radius:50%;margin-right:6px;"></span>Known fast charger (${(c.known_fast_km || []).length})</span>
        <span><span class="swatch" style="background:#0F6B5C;border-radius:50%;margin-right:6px;"></span>Recommended new site (${(c.new_site_km || []).length})</span>
      </div>

      <div class="table-wrap" style="margin-top:0;">
        <table class="fc-table ncr-table tabular-nums">
          <thead>
            <tr>
              <th>Traffic scenario</th>
              <th class="num">EVs per day on road</th>
              <th class="num">Peak Erlangs per stop</th>
              <th class="num">Plugs per stop (wait ≤15 min)</th>
            </tr>
          </thead>
          <tbody>${qRows}</tbody>
        </table>
      </div>
      <p class="fc-caption" style="margin-top:12px;">${c.limits}</p>
    </section>
  `;
}

async function renderHighways(panel) {
  const [c1, c2] = await Promise.all([get("corridor"), get("corridor_nh16")]);
  panel.innerHTML = `
    <div class="wb-bento">
      ${corridorCardHtml(c1, "Corridor")}
      ${corridorCardHtml(c2, "Second highway")}
    </div>
  `;
}

async function renderRoadCheck(panel) {
  const nm = await get("network_mode");

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Real road distance vs straight line × 1.3</h2>
            <p class="wb-card-sub">${nm.note}</p>
          </div>
        </div>

        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>Case</th>
                <th class="num">Straight line × 1.3: today → after plan</th>
                <th class="num">Real road network: today → after plan</th>
                <th class="num">Best simple rule (road)</th>
              </tr>
            </thead>
            <tbody>
              ${nm.runs
                .map(
                  (x) => `
                <tr>
                  <td style="font-weight:600;">${x.group === "light" ? "2W/3W slow" : "Cars fast"} (${x.plugs} plugs)</td>
                  <td class="num">${(x.straight_line.served_now * 100).toFixed(1)}% → <b>${(x.straight_line.served_after * 100).toFixed(1)}%</b></td>
                  <td class="num">${(x.road_network.served_now * 100).toFixed(1)}% → <b style="color:var(--accent);">${(x.road_network.served_after * 100).toFixed(1)}%</b></td>
                  <td class="num">${(x.road_network.best_simple_rule * 100).toFixed(1)}%</td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>

        <div class="wb-readout-box" style="margin-top:18px;display:flex;align-items:center;gap:10px;">
          <span class="swatch" style="background:var(--accent);border-radius:50%;width:10px;height:10px;"></span>
          <span style="font-size:14px;font-weight:600;color:var(--accent);">The conclusion holds: VANTAGE beats the best simple rule on the real road network as well as straight-line × 1.3.</span>
        </div>
      </section>
    </div>
  `;
}

export async function renderWhere(container, subTab = "compare") {
  const active = TABS.some(([k]) => k === subTab) ? subTab : "compare";

  container.innerHTML = `
    <div class="wb-wrap">
      <header>
        <h1 class="page-title">Where to build</h1>
        <p class="page-intro">Which sites to build first, how much it costs, and how sure we are.</p>
      </header>

      <nav class="wb-tab-bar" aria-label="Where to build sections">
        ${TABS.map(
          ([k, label]) =>
            `<a class="wb-tab${k === active ? " active" : ""}" href="#where/${k}" data-wb-tab="${k}">${label}</a>`
        ).join("")}
      </nav>

      <div id="where-panel" data-wb-active="${active}"></div>
    </div>
  `;

  const panel = document.getElementById("where-panel");
  if (active === "compare") {
    await renderCompare(panel);
  } else if (active === "run") {
    await renderRunOptimizer(panel);
  } else if (active === "matters") {
    await renderWhereMatters(panel);
  } else if (active === "money") {
    await renderMoney(panel);
  } else if (active === "home") {
    await renderHomeFleetDepots(panel);
  } else if (active === "highways") {
    await renderHighways(panel);
  } else if (active === "road") {
    await renderRoadCheck(panel);
  }
}
