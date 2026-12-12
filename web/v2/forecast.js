import { get, fmt, fmtPct } from "./data.js";

const CLASSES = ["2W", "3W", "Car", "Bus", "Goods"];
const MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatMonthLabel(raw) {
  if (/^\d{4}-\d{2}$/.test(raw)) {
    const [y, m] = raw.split("-");
    return `${MONTHS_SHORT[Number(m) - 1] || m} ${y}`;
  }
  const parts = String(raw).split("-");
  return parts.length === 2 ? `${parts[1]} ${parts[0]}` : raw;
}

export async function renderForecast(container) {
  const [fm, req, heavy, ml, fs] = await Promise.all([
    get("forecast_monthly"),
    get("requirement"),
    get("heavy"),
    get("forecast_ml"),
    get("forecast_states"),
  ]);
  const hm = fm.months_history;
  const fms = fm.forecast_months;
  const allLabels = [...hm, ...fms];
  const nHist = hm.length;
  const nTotal = allLabels.length;

  const sumSeries = (getArr) => {
    const len = getArr(CLASSES[0]).length;
    const out = new Array(len).fill(0);
    CLASSES.forEach((c) => {
      const a = getArr(c);
      for (let i = 0; i < len; i++) out[i] += Number(a[i] || 0);
    });
    return out;
  };

  const histVals = sumSeries((c) => fm.history[c]);
  const scenVals = {
    low: sumSeries((c) => fm.scenarios.low[c].monthly),
    base: sumSeries((c) => fm.scenarios.base[c].monthly),
    high: sumSeries((c) => fm.scenarios.high[c].monthly),
  };

  const stock2030 = (k) =>
    CLASSES.reduce((acc, c) => acc + Number(fm.scenarios[k][c].stock_end["2030"] || 0), 0);

  const todayPub = req.today_2026_10.public["x1.0"];
  const b2030 = req.scenarios.base["2030"];
  const p2030 = b2030.public["x1.0"];
  const reqMax = p2030[1] || 1;
  const reqYears = ["2027", "2028", "2029", "2030"];
  const fmtRange = (p) => `${fmt(p[0])}–${fmt(p[1])}`;
  const depotToday = req.today_2026_10.depot_plugs;
  const depot2030 = b2030.depot_plugs;

  const modelNames = Object.keys(fm.backtest["2W"]);
  const stockNowTotal = CLASSES.reduce((a, c) => a + Number(fm.stock_2026_10[c] || 0), 0);
  const stockYearTotal = (sc, y) =>
    CLASSES.reduce((a, c) => a + Number(fm.scenarios[sc][c].stock_end[y] || 0), 0);

  let selectedScen = "base";
  let showHist = true;
  let showBase = true;
  let showBand = true;
  let selectedCls = "Car";
  let showCum = false;

  const anchors = [
    ["block-registrations", "Registrations"],
    ["block-charge-points", "Charge points needed"],
    ["block-vehicle-class", "By vehicle class"],
    ["block-heavy-duty", "Heavy-duty"],
    ["block-model-check", "Model check"],
    ["block-states", "States"],
  ];

  container.innerHTML = `
    <div class="fc-wrap">
      <header style="padding-bottom:12px;">
        <h1 class="page-title">Forecast 2030</h1>
        <p class="page-intro">How many EVs Delhi will have by 2030, and how many public charge points that needs.</p>
      </header>

      <nav class="fc-anchor-bar" aria-label="Forecast sections">
        ${anchors
          .map(
            ([id, label], i) =>
              `<button class="fc-anchor-chip${i === 0 ? " active" : ""}" type="button" data-jump="${id}">${label}</button>`
          )
          .join("")}
      </nav>

      <section class="fc-block" id="block-registrations" aria-label="EV registrations per year, Delhi">
        <div class="fc-block-head">
          <h2 class="fc-block-title">EV registrations per year, Delhi</h2>
          <span class="fc-scen-pill"><span class="fc-scen-dot"></span>Scenario</span>
        </div>

        <div class="fc-scen-grid">
          ${[
            ["low", "Low"],
            ["base", "Base"],
            ["high", "High"],
          ]
            .map(
              ([k, lbl]) => `
            <button class="fc-scen-card${k === selectedScen ? " selected" : ""}" type="button" data-fc-scen="${k}">
              <div class="fc-scen-top">
                <span>${lbl}</span>
                <span class="fc-sel-tag">${k === selectedScen ? "Selected" : ""}</span>
              </div>
              <div class="fc-scen-num tabular-nums">${fmt(stock2030(k))}</div>
              <div class="fc-scen-sub">EVs in Delhi by Dec 2030</div>
            </button>
          `
            )
            .join("")}
        </div>

        <div class="fc-chart-box">
          <div class="fc-chart-toolbar">
            <div class="fc-series-toggles">
              <label class="fc-series-lbl"><input type="checkbox" id="fc-chk-hist" checked><span class="fc-line-sw" style="background:#1C1B18;"></span><span>History</span></label>
              <label class="fc-series-lbl"><input type="checkbox" id="fc-chk-base" checked><span class="fc-line-sw" style="background:#0F6B5C;"></span><span>Base</span></label>
              <label class="fc-series-lbl"><input type="checkbox" id="fc-chk-band" checked><span class="fc-line-sw dashed"></span><span>High / Low band</span></label>
            </div>
            <span style="color:var(--ink-muted);font-weight:400;">Monthly registrations (${hm[0].slice(0, 4)}–${fms[fms.length - 1].slice(0, 4)})</span>
          </div>

          <div class="fc-chart-stage" id="fc-main-stage">
            <svg class="fc-chart-svg" id="fc-main-svg" viewBox="0 0 900 260" aria-label="Monthly EV registrations forecast chart"></svg>
            <div class="fc-chart-tip hidden tabular-nums" id="fc-main-tip" role="tooltip"></div>
          </div>
        </div>

        <div class="fc-note-row">
          <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Assumed</span>
          <span>Very short history: wide uncertainty is real.</span>
        </div>
        <p class="fc-caption">Monthly forecast by class (damped Holt chosen by a 12-month backtest, break rule for 3-wheelers); low/base/high scenarios.</p>
      </section>

      <section class="fc-block" id="block-charge-points" aria-label="Charge points needed by 2030 (Delhi)">
        <div class="fc-block-head">
          <h2 class="fc-block-title">Charge points needed by 2030 (Delhi)</h2>
        </div>

        <div class="fc-split-12">
          <div>
            <div style="display:flex;flex-direction:column;gap:14px;">
              <div>
                <div class="fc-range-row-head">
                  <span>Today (Oct 2026)</span>
                  <strong class="tabular-nums">${fmtRange(todayPub)}</strong>
                </div>
                <div class="fc-range-track" aria-label="Today public charge points range">
                  <div class="fc-range-seg" style="left:${((todayPub[0] / reqMax) * 100).toFixed(1)}%;width:${(((todayPub[1] - todayPub[0]) / reqMax) * 100).toFixed(1)}%;background:#4A6A8A;"></div>
                </div>
              </div>
              <div>
                <div class="fc-range-row-head">
                  <span style="color:var(--accent);font-weight:600;">By end-2030 (base)</span>
                  <strong class="accent tabular-nums">${fmtRange(p2030)}</strong>
                </div>
                <div class="fc-range-track" aria-label="End 2030 public charge points range">
                  <div class="fc-range-seg" style="left:${((p2030[0] / reqMax) * 100).toFixed(1)}%;width:${(((p2030[1] - p2030[0]) / reqMax) * 100).toFixed(1)}%;background:#0F6B5C;"></div>
                </div>
              </div>
            </div>
            <p class="fc-caption" style="margin-top:8px;">public charge points (base case, monthly forecast; range = pooled to stations-alone).</p>

            <div class="fc-depot-box">
              <p class="fc-caption" style="margin:0;color:var(--ink);font-size:14px;">plus about <strong class="tabular-nums">${fmt(depot2030)}</strong> depot plugs for buses and goods vehicles <span style="color:var(--ink-muted);font-size:12px;">(today: ${fmt(depotToday)})</span></p>
            </div>
          </div>

          <div>
            <table class="fc-table tabular-nums">
              <thead>
                <tr>
                  <th>Year</th>
                  <th class="num">Low</th>
                  <th class="num">Base</th>
                  <th class="num">High</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td style="font-weight:600;">Today</td>
                  <td class="num" colspan="3" style="color:var(--ink-muted);text-align:center;">${fmtRange(todayPub)}</td>
                </tr>
                ${reqYears
                  .map(
                    (y) => `
                  <tr>
                    <td style="font-weight:600;">${y}</td>
                    <td class="num" style="color:var(--ink-muted);">${fmtRange(req.scenarios.low[y].public["x1.0"])}</td>
                    <td class="num" style="font-weight:600;${y === "2030" ? "color:var(--accent);" : ""}">${fmtRange(req.scenarios.base[y].public["x1.0"])}</td>
                    <td class="num" style="color:var(--ink-muted);">${fmtRange(req.scenarios.high[y].public["x1.0"])}</td>
                  </tr>
                `
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section class="fc-block" id="block-vehicle-class" aria-label="Monthly forecast by vehicle class">
        <div class="fc-block-head">
          <h2 class="fc-block-title">Monthly forecast by vehicle class</h2>
          <div style="display:flex;flex-wrap:wrap;align-items:center;gap:14px;">
            <div class="fc-chip-group" role="group" aria-label="Vehicle class selector">
              ${CLASSES.map(
                (c) =>
                  `<button class="fc-cls-chip${c === selectedCls ? " active" : ""}" type="button" data-fc-cls="${c}">${c}</button>`
              ).join("")}
            </div>
            <label class="toggle-row" for="fc-toggle-cum" style="font-size:12px;font-weight:600;">
              <input class="toggle-input" id="fc-toggle-cum" type="checkbox">
              <span class="toggle-track" aria-hidden="true"></span>
              <span>Show EV stock (cumulative)</span>
            </label>
          </div>
        </div>

        <div class="fc-chart-box" style="margin-bottom:20px;">
          <div class="fc-chart-stage" style="height:224px;">
            <svg class="fc-chart-svg" id="fc-cls-svg" viewBox="0 0 900 210" aria-label="Vehicle class monthly forecast chart"></svg>
          </div>
        </div>

        <div class="fc-split-2">
          <div class="fc-sub-card">
            <h3 class="fc-sub-title">Backtest: hide the last 12 months, predict them (error, lower is better)</h3>
            <table class="fc-table tabular-nums">
              <thead>
                <tr>
                  <th>Class</th>
                  ${modelNames.map((m) => `<th class="num">${m}</th>`).join("")}
                </tr>
              </thead>
              <tbody>
                ${CLASSES.map(
                  (c) => `
                  <tr>
                    <td style="font-weight:600;">${c}</td>
                    ${modelNames
                      .map((m) => {
                        const isBest = fm.best_model[c] === m;
                        return `<td class="num${isBest ? " best" : ""}">${fmtPct(fm.backtest[c][m].wape * 100, 0)}</td>`;
                      })
                      .join("")}
                  </tr>
                `
                ).join("")}
              </tbody>
            </table>
          </div>

          <div class="fc-sub-card">
            <h3 class="fc-sub-title">Delhi EV stock at year end (all classes)</h3>
            <table class="fc-table tabular-nums">
              <thead>
                <tr>
                  <th>Year</th>
                  <th class="num">Low</th>
                  <th class="num">Base</th>
                  <th class="num">High</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td style="font-weight:600;">2026 (Oct)</td>
                  <td class="num" colspan="3" style="color:var(--ink-muted);text-align:center;">${fmt(stockNowTotal)}</td>
                </tr>
                ${reqYears
                  .map(
                    (y) => `
                  <tr>
                    <td style="font-weight:600;">${y}</td>
                    <td class="num" style="color:var(--ink-muted);">${fmt(stockYearTotal("low", y))}</td>
                    <td class="num" style="font-weight:600;${y === "2030" ? "color:var(--accent);" : ""}">${fmt(stockYearTotal("base", y))}</td>
                    <td class="num" style="color:var(--ink-muted);">${fmt(stockYearTotal("high", y))}</td>
                  </tr>
                `
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
        <p class="fc-caption" style="margin-top:12px;">${CLASSES.filter((c) => fm.best_model[c] === "M2 holt-damped").length} of ${CLASSES.length} classes pick damped Holt as the lowest-error backtest model.</p>
      </section>

      <section class="fc-block" id="block-heavy-duty" aria-label="Heavy-duty vehicles depot charging need">
        <div class="fc-block-head">
          <div>
            <h2 class="fc-block-title">Heavy-duty vehicles (buses, goods carriers): depot charging need, Delhi</h2>
            <p class="fc-caption" style="margin-top:4px;">These vehicles charge mostly at depots overnight, so we size the depots (energy, plugs, grid load) for all of Delhi.</p>
          </div>
          <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Assumed · Per-vehicle numbers are assumptions with a +/-50% range.</span>
        </div>

        <div class="fc-sliders-3">
          <div class="fc-slider-card">
            <div class="fc-slider-head">
              <label for="hv-energy">energy per vehicle</label>
              <span class="tabular-nums" id="hv-energy-val">100%</span>
            </div>
            <input class="plan-range" id="hv-energy" type="range" min="50" max="150" step="5" value="100">
            <div class="plan-slider-ticks tabular-nums"><span>-50%</span><span>base</span><span>+50%</span></div>
          </div>
          <div class="fc-slider-card">
            <div class="fc-slider-head">
              <label for="hv-window">charge window</label>
              <span class="tabular-nums" id="hv-window-val">100%</span>
            </div>
            <input class="plan-range" id="hv-window" type="range" min="50" max="150" step="5" value="100">
            <div class="plan-slider-ticks tabular-nums"><span>-50%</span><span>base</span><span>+50%</span></div>
          </div>
          <div class="fc-slider-card">
            <div class="fc-slider-head">
              <label for="hv-power">plug power</label>
              <span class="tabular-nums" id="hv-power-val">100%</span>
            </div>
            <input class="plan-range" id="hv-power" type="range" min="50" max="150" step="5" value="100">
            <div class="plan-slider-ticks tabular-nums"><span>-50%</span><span>base</span><span>+50%</span></div>
          </div>
        </div>

        <table class="fc-table tabular-nums" id="hv-result-table">
          <thead>
            <tr>
              <th>Fleet segment</th>
              <th class="num">Vehicles (2030)</th>
              <th class="num">Daily energy (MWh)</th>
              <th class="num">Depot plugs</th>
              <th class="num">Grid load (MW)</th>
            </tr>
          </thead>
          <tbody id="hv-tbody"></tbody>
        </table>
      </section>

      <section class="fc-block" id="block-model-check" aria-label="Model check: damped Holt vs gradient boosting vs logistic">
        <div class="fc-block-head">
          <div>
            <h2 class="fc-block-title">Model check: damped Holt vs gradient boosting vs logistic</h2>
            <p class="fc-caption" style="margin-top:4px;">12-month back-test, error = WAPE, lower is better</p>
          </div>
        </div>

        <table class="fc-table tabular-nums">
          <thead>
            <tr>
              <th style="vertical-align:bottom;">Vehicle class</th>
              <th class="num">
                <div style="margin-bottom:4px;">
                  <span style="display:inline-flex;align-items:center;padding:2px 8px;border-radius:9999px;background:var(--bg-accent-soft);border:1px solid var(--accent);color:var(--accent);font-size:11px;line-height:14px;font-weight:600;">Used</span>
                </div>
                <div>Damped Holt (used)</div>
              </th>
              <th class="num" style="vertical-align:bottom;">Gradient boosting</th>
              <th class="num" style="vertical-align:bottom;">Logistic S-curve</th>
            </tr>
          </thead>
          <tbody>
            ${CLASSES.map((c) => {
              const row = ml.compare[c];
              const vals = [row.damped_holt_wape, row.ml_wape, row.logistic_wape];
              const minV = Math.min(...vals);
              return `
                <tr>
                  <td style="font-weight:600;">${c}</td>
                  ${vals
                    .map(
                      (v) =>
                        `<td class="num${v === minV ? " best" : ""}">${fmtPct(v * 100, 1)}</td>`
                    )
                    .join("")}
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
        <p class="fc-caption" style="margin-top:12px;">ML engine: ${ml.engine}. ${ml.note}</p>
      </section>

      <section class="fc-block" id="block-states" aria-label="States: EVs and public plugs needed by 2030">
        <div class="fc-block-head">
          <div>
            <h2 class="fc-block-title">States: EVs and public plugs needed by 2030</h2>
            <p class="fc-caption" style="margin-top:4px;">All ${fs.states.length} states/UTs (${fs.n_states_with_own_history} on Path A own history). Click column headers to sort.</p>
          </div>
          <div class="fc-chip-group" role="group" aria-label="Filter states by forecast path">
            <button class="fc-cls-chip active" type="button" data-st-filter="ALL">All</button>
            <button class="fc-cls-chip" type="button" data-st-filter="A">Path A</button>
            <button class="fc-cls-chip" type="button" data-st-filter="B">Path B</button>
          </div>
        </div>

        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums" id="fc-states-table">
            <thead>
              <tr>
                <th data-st-sort="state">State <span class="sort-ind">↕</span></th>
                <th class="num" data-st-sort="now">EVs now <span class="sort-ind">↕</span></th>
                <th class="num" data-st-sort="base2030">EVs 2030 (base) <span class="sort-ind">↕</span></th>
                <th class="num" data-st-sort="plugsLow">Public plugs 2030 (low–high) <span class="sort-ind">↕</span></th>
                <th class="num" data-st-sort="path">Path <span class="sort-ind">↕</span></th>
              </tr>
            </thead>
            <tbody id="fc-states-tbody"></tbody>
          </table>
        </div>
        <p class="fc-caption" style="margin-top:12px;">Path A = own monthly history. Path B = assumed Delhi growth multiple; may overstate.</p>
      </section>
    </div>
  `;

  // Sticky anchor chips
  const anchorBtns = container.querySelectorAll(".fc-anchor-chip");
  anchorBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      anchorBtns.forEach((b) => b.classList.toggle("active", b === btn));
      const target = document.getElementById(btn.dataset.jump);
      if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  // Scenario cards
  const scenCards = container.querySelectorAll(".fc-scen-card");
  scenCards.forEach((card) => {
    card.addEventListener("click", () => {
      selectedScen = card.dataset.fcScen;
      scenCards.forEach((c) => {
        const on = c === card;
        c.classList.toggle("selected", on);
        c.querySelector(".fc-sel-tag").textContent = on ? "Selected" : "";
      });
      drawMainChart();
    });
  });

  const svg = document.getElementById("fc-main-svg");
  const stage = document.getElementById("fc-main-stage");
  const tip = document.getElementById("fc-main-tip");

  const L = 52;
  const R = 16;
  const T = 16;
  const B = 32;
  const W = 900;
  const H = 260;
  const cw = W - L - R;
  const ch = H - T - B;

  const yMax = Math.max(...histVals, ...scenVals.high, ...scenVals.base) * 1.1;
  const X = (i) => L + (i / (nTotal - 1)) * cw;
  const Y = (v) => T + ch - (v / yMax) * ch;

  function pathOf(vals, offset) {
    return vals
      .map((v, i) => `${i === 0 ? "M" : "L"}${X(i + offset).toFixed(1)},${Y(v).toFixed(1)}`)
      .join(" ");
  }

  function drawMainChart(hoverIdx = -1) {
    const gridTicks = 4;
    let gridSvg = "";
    for (let i = 0; i <= gridTicks; i++) {
      const val = (yMax * i) / gridTicks;
      const y = Y(val).toFixed(1);
      const label = val >= 1000 ? `${Math.round(val / 1000)}k` : String(Math.round(val));
      gridSvg += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="${i === 0 ? "#C9C2B5" : "#EFEAE0"}" stroke-width="1"></line>`;
      gridSvg += `<text x="${L - 8}" y="${Number(y) + 4}" text-anchor="end" fill="#5E5B52" font-size="11" class="tabular-nums">${label}</text>`;
    }

    let xTicksSvg = "";
    const yearsSeen = new Set();
    allLabels.forEach((lbl, i) => {
      const yr = lbl.slice(0, 4);
      if (!yearsSeen.has(yr) && (Number(yr) % 2 === 1 || yr === "2030")) {
        yearsSeen.add(yr);
        xTicksSvg += `<text x="${X(i).toFixed(1)}" y="${H - 10}" text-anchor="middle" fill="#5E5B52" font-size="11" class="tabular-nums">${yr}</text>`;
      }
    });

    const joinIdx = nHist - 1;
    const lastHist = histVals[joinIdx];
    const hiSeries = [lastHist, ...scenVals.high];
    const baSeries = [lastHist, ...scenVals.base];
    const loSeries = [lastHist, ...scenVals.low];

    let seriesSvg = "";
    if (showBand) {
      const topPts = hiSeries.map((v, i) => `${X(joinIdx + i).toFixed(1)},${Y(v).toFixed(1)}`);
      const botPts = [...loSeries]
        .reverse()
        .map((v, i) => `${X(joinIdx + loSeries.length - 1 - i).toFixed(1)},${Y(v).toFixed(1)}`);
      seriesSvg += `<polygon points="${topPts.concat(botPts).join(" ")}" fill="#0F6B5C" fill-opacity="0.12"></polygon>`;
      seriesSvg += `<path d="${pathOf(hiSeries, joinIdx)}" fill="none" stroke="#4A6A8A" stroke-width="${selectedScen === "high" ? 2.5 : 1.5}" stroke-dasharray="4 3"></path>`;
      seriesSvg += `<path d="${pathOf(loSeries, joinIdx)}" fill="none" stroke="#5E5B52" stroke-width="${selectedScen === "low" ? 2.5 : 1.5}" stroke-dasharray="4 3"></path>`;
    }

    if (showHist) {
      seriesSvg += `<path d="${pathOf(histVals, 0)}" fill="none" stroke="#1C1B18" stroke-width="2.2"></path>`;
    }

    if (showBase) {
      seriesSvg += `<path d="${pathOf(baSeries, joinIdx)}" fill="none" stroke="#0F6B5C" stroke-width="${selectedScen === "base" ? 2.6 : 1.8}"></path>`;
    }

    let hoverSvg = "";
    if (hoverIdx >= 0 && hoverIdx < nTotal) {
      const hx = X(hoverIdx).toFixed(1);
      hoverSvg += `<line x1="${hx}" x2="${hx}" y1="${T}" y2="${T + ch}" stroke="#1C1B18" stroke-dasharray="3 3" stroke-width="1"></line>`;
      if (hoverIdx < nHist && showHist) {
        hoverSvg += `<circle cx="${hx}" cy="${Y(histVals[hoverIdx]).toFixed(1)}" r="4" fill="#1C1B18" stroke="#FFFFFF" stroke-width="1.5"></circle>`;
      } else if (hoverIdx >= nHist) {
        const fi = hoverIdx - nHist;
        if (showBand) {
          hoverSvg += `<circle cx="${hx}" cy="${Y(scenVals.high[fi]).toFixed(1)}" r="3.5" fill="#4A6A8A" stroke="#FFFFFF" stroke-width="1.5"></circle>`;
          hoverSvg += `<circle cx="${hx}" cy="${Y(scenVals.low[fi]).toFixed(1)}" r="3.5" fill="#5E5B52" stroke="#FFFFFF" stroke-width="1.5"></circle>`;
        }
        if (showBase) {
          hoverSvg += `<circle cx="${hx}" cy="${Y(scenVals.base[fi]).toFixed(1)}" r="4.5" fill="#0F6B5C" stroke="#FFFFFF" stroke-width="1.5"></circle>`;
        }
      }
    }

    svg.innerHTML = gridSvg + xTicksSvg + seriesSvg + hoverSvg;
  }

  drawMainChart();

  document.getElementById("fc-chk-hist").addEventListener("change", (e) => {
    showHist = e.target.checked;
    drawMainChart();
  });
  document.getElementById("fc-chk-base").addEventListener("change", (e) => {
    showBase = e.target.checked;
    drawMainChart();
  });
  document.getElementById("fc-chk-band").addEventListener("change", (e) => {
    showBand = e.target.checked;
    drawMainChart();
  });

  svg.addEventListener("mousemove", (e) => {
    const rect = svg.getBoundingClientRect();
    const sx = ((e.clientX - rect.left) / rect.width) * W;
    const t = (sx - L) / cw;
    const idx = Math.max(0, Math.min(nTotal - 1, Math.round(t * (nTotal - 1))));
    drawMainChart(idx);

    const head = `<div class="fc-tip-head">${formatMonthLabel(allLabels[idx])}</div>`;
    let rows = "";
    if (idx < nHist) {
      rows = `<div class="fc-tip-row"><span>Actual</span><strong>${fmt(histVals[idx])}</strong></div>`;
    } else {
      const fi = idx - nHist;
      rows = `
        <div class="fc-tip-row"><span style="color:#4A6A8A;">High</span><strong>${fmt(scenVals.high[fi])}</strong></div>
        <div class="fc-tip-row"><span style="color:#0F6B5C;">Base</span><strong>${fmt(scenVals.base[fi])}</strong></div>
        <div class="fc-tip-row"><span style="color:#5E5B52;">Low</span><strong>${fmt(scenVals.low[fi])}</strong></div>
      `;
    }
    tip.innerHTML = head + rows;
    tip.classList.remove("hidden");
    const relX = e.clientX - stage.getBoundingClientRect().left;
    const leftPos = relX > stage.clientWidth * 0.72 ? relX - 165 : relX + 14;
    tip.style.left = `${Math.max(8, leftPos)}px`;
  });

  svg.addEventListener("mouseleave", () => {
    tip.classList.add("hidden");
    drawMainChart();
  });

  // Block 3: Class forecast chart + cumulative toggle
  const clsSvg = document.getElementById("fc-cls-svg");
  const clsBtns = container.querySelectorAll(".fc-cls-chip");
  const cumChk = document.getElementById("fc-toggle-cum");

  function drawClassChart() {
    let hArr = [...fm.history[selectedCls]];
    let loArr = [...fm.scenarios.low[selectedCls].monthly];
    let baArr = [...fm.scenarios.base[selectedCls].monthly];
    let hiArr = [...fm.scenarios.high[selectedCls].monthly];

    if (showCum) {
      const cumSum = (a) => {
        let s = 0;
        return a.map((v) => (s += Number(v || 0)));
      };
      hArr = cumSum(hArr);
      const t0 = hArr[hArr.length - 1] || 0;
      const addT0 = (a) => cumSum(a).map((v) => v + t0);
      loArr = addT0(loArr);
      baArr = addT0(baArr);
      hiArr = addT0(hiArr);
    }

    const cW = 900, cH = 210, cL = 52, cR = 16, cT = 14, cB = 28;
    const iw = cW - cL - cR;
    const ih = cH - cT - cB;
    const maxV = Math.max(...hArr, ...hiArr, ...baArr, 1) * 1.1;
    const cx = (i) => cL + (i / (nTotal - 1)) * iw;
    const cy = (v) => cT + ih - (v / maxV) * ih;
    const pOf = (arr, off) =>
      arr.map((v, i) => `${i === 0 ? "M" : "L"}${cx(i + off).toFixed(1)},${cy(v).toFixed(1)}`).join(" ");

    let out = "";
    for (let i = 0; i <= 3; i++) {
      const v = (maxV * i) / 3;
      const y = cy(v).toFixed(1);
      const lbl = v >= 1000 ? `${Math.round(v / 1000)}k` : String(Math.round(v));
      out += `<line x1="${cL}" x2="${cW - cR}" y1="${y}" y2="${y}" stroke="${i === 0 ? "#C9C2B5" : "#EFEAE0"}" stroke-width="1"></line>`;
      out += `<text x="${cL - 8}" y="${Number(y) + 4}" text-anchor="end" fill="#5E5B52" font-size="11" class="tabular-nums">${lbl}</text>`;
    }

    const seen = new Set();
    allLabels.forEach((lbl, i) => {
      const yr = lbl.slice(0, 4);
      if (!seen.has(yr) && (Number(yr) % 2 === 1 || yr === "2030")) {
        seen.add(yr);
        out += `<text x="${cx(i).toFixed(1)}" y="${cH - 8}" text-anchor="middle" fill="#5E5B52" font-size="11" class="tabular-nums">${yr}</text>`;
      }
    });

    const j = nHist - 1;
    const last = hArr[j];
    const hiS = [last, ...hiArr];
    const loS = [last, ...loArr];
    const baS = [last, ...baArr];
    const topPts = hiS.map((v, i) => `${cx(j + i).toFixed(1)},${cy(v).toFixed(1)}`);
    const botPts = [...loS].reverse().map((v, i) => `${cx(j + loS.length - 1 - i).toFixed(1)},${cy(v).toFixed(1)}`);
    out += `<polygon points="${topPts.concat(botPts).join(" ")}" fill="#0F6B5C" fill-opacity="0.12"></polygon>`;
    out += `<path d="${pOf(hArr, 0)}" fill="none" stroke="#1C1B18" stroke-width="2.2"></path>`;
    out += `<path d="${pOf(hiS, j)}" fill="none" stroke="#4A6A8A" stroke-width="1.4" stroke-dasharray="4 3"></path>`;
    out += `<path d="${pOf(loS, j)}" fill="none" stroke="#5E5B52" stroke-width="1.4" stroke-dasharray="4 3"></path>`;
    out += `<path d="${pOf(baS, j)}" fill="none" stroke="#0F6B5C" stroke-width="2.5"></path>`;
    out += `<line x1="${cx(j).toFixed(1)}" x2="${cx(j).toFixed(1)}" y1="${cT}" y2="${cT + ih}" stroke="#5E5B52" stroke-dasharray="3 3" stroke-width="1"></line>`;
    clsSvg.innerHTML = out;
  }

  clsBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      selectedCls = btn.dataset.fcCls;
      clsBtns.forEach((b) => b.classList.toggle("active", b === btn));
      drawClassChart();
    });
  });
  cumChk.addEventListener("change", (e) => {
    showCum = e.target.checked;
    drawClassChart();
  });

  drawClassChart();

  // Block 4: Heavy-duty live calculation (mirrors src/vantage/heavy/heavy.py)
  const hvEnergy = document.getElementById("hv-energy");
  const hvWindow = document.getElementById("hv-window");
  const hvPower = document.getElementById("hv-power");
  const hvEnergyVal = document.getElementById("hv-energy-val");
  const hvWindowVal = document.getElementById("hv-window-val");
  const hvPowerVal = document.getElementById("hv-power-val");
  const hvTbody = document.getElementById("hv-tbody");

  const hvEff = heavy.assumptions.charger_efficiency;
  const hvBase2030 = heavy.need.base["2030"];

  function updateHeavy() {
    const eScale = Number(hvEnergy.value) / 100;
    const wScale = Number(hvWindow.value) / 100;
    const pScale = Number(hvPower.value) / 100;
    hvEnergyVal.textContent = `${hvEnergy.value}%`;
    hvWindowVal.textContent = `${hvWindow.value}%`;
    hvPowerVal.textContent = `${hvPower.value}%`;

    const calc = (key, label) => {
      const a = heavy.assumptions[key];
      const n = hvBase2030.vehicles[key];
      const mwh = (n * a.kwh_per_day * eScale) / 1000;
      const mw = (n * a.kwh_per_day * eScale) / (a.window_h * wScale * hvEff) / 1000;
      const plugs = Math.ceil(
        (n * a.kwh_per_day * eScale) / (a.plug_kw * pScale * a.window_h * wScale * hvEff)
      );
      return { label, n, mwh, plugs, mw };
    };

    const bus = calc("Bus", "Buses");
    const goods = calc("Goods", "Goods carriers");
    const tot = {
      label: "Total",
      n: bus.n + goods.n,
      mwh: bus.mwh + goods.mwh,
      plugs: bus.plugs + goods.plugs,
      mw: bus.mw + goods.mw,
    };

    hvTbody.innerHTML = [bus, goods, tot]
      .map(
        (r, i) => `
        <tr${i === 2 ? ' style="font-weight:600;background:var(--bg-page);"' : ""}>
          <td style="font-weight:600;">${r.label}</td>
          <td class="num">${fmt(r.n)}</td>
          <td class="num">${fmt(r.mwh)}</td>
          <td class="num" style="font-weight:600;${i === 2 ? "color:var(--accent);" : ""}">${fmt(r.plugs)}</td>
          <td class="num">${fmt(r.mw)}</td>
        </tr>
      `
      )
      .join("");
  }

  [hvEnergy, hvWindow, hvPower].forEach((el) => el.addEventListener("input", updateHeavy));
  updateHeavy();

  // Block 6: Sortable & filterable States table
  const stateRows = fs.states.map((s) => {
    const now = Object.values(s.stock_now || {}).reduce((a, b) => a + Number(b || 0), 0);
    const pCode = String(s.path || "").startsWith("A") ? "A" : "B";
    return {
      state: s.state,
      now,
      base2030: Number(s.scenarios.base.total_2030 || 0),
      plugsLow: Number(s.scenarios.low.public_plugs_2030 || 0),
      plugsHigh: Number(s.scenarios.high.public_plugs_2030 || 0),
      path: pCode,
    };
  });

  let stFilter = "ALL";
  let stSortKey = "base2030";
  let stSortAsc = false;

  const stTbody = document.getElementById("fc-states-tbody");
  const stHeaders = container.querySelectorAll("#fc-states-table th[data-st-sort]");
  const stFilterBtns = container.querySelectorAll("[data-st-filter]");

  function renderStatesTable() {
    const filtered = stateRows.filter((r) => stFilter === "ALL" || r.path === stFilter);
    filtered.sort((a, b) => {
      const va = a[stSortKey];
      const vb = b[stSortKey];
      if (typeof va === "number" && typeof vb === "number") {
        return stSortAsc ? va - vb : vb - va;
      }
      return stSortAsc ? String(va).localeCompare(String(vb)) : String(vb).localeCompare(String(va));
    });

    stHeaders.forEach((h) => {
      const ind = h.querySelector(".sort-ind");
      if (ind) ind.textContent = h.dataset.stSort === stSortKey ? (stSortAsc ? "↑" : "↓") : "↕";
    });

    stTbody.innerHTML = filtered
      .map((r) => {
        const isA = r.path === "A";
        const chipStyle = isA
          ? "background:var(--bg-accent-soft);border:1px solid rgba(15,107,92,0.3);color:var(--accent);"
          : "background:var(--bg-amber);border:1px solid rgba(183,121,31,0.35);color:var(--amber-note);";
        const chipText = isA ? "Path A: own history" : "Path B: assumed";
        return `
          <tr>
            <td style="font-weight:600;">${r.state}</td>
            <td class="num">${fmt(r.now)}</td>
            <td class="num" style="font-weight:600;">${fmt(r.base2030)}</td>
            <td class="num">${fmt(r.plugsLow)}–${fmt(r.plugsHigh)}</td>
            <td class="num">
              <span style="display:inline-flex;align-items:center;padding:2px 9px;border-radius:9999px;font-size:11px;line-height:14px;font-weight:600;white-space:nowrap;${chipStyle}">${chipText}</span>
            </td>
          </tr>
        `;
      })
      .join("");
  }

  stHeaders.forEach((th) => {
    th.addEventListener("click", () => {
      const key = th.dataset.stSort;
      if (stSortKey === key) stSortAsc = !stSortAsc;
      else {
        stSortKey = key;
        stSortAsc = key === "state" || key === "path";
      }
      renderStatesTable();
    });
  });

  stFilterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      stFilter = btn.dataset.stFilter;
      stFilterBtns.forEach((b) => b.classList.toggle("active", b === btn));
      renderStatesTable();
    });
  });

  renderStatesTable();
}
