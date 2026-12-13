import { get, fmt, fmtPct } from "./data.js";
import { renderMap } from "./map.js";
import { renderForecast } from "./forecast.js";
import { renderWhere } from "./where.js";
import { renderAllocation } from "./allocation.js";
import { renderMethod } from "./method.js";

const ROUTES = new Set([
  "overview",
  "map",
  "forecast-2030",
  "where-to-build",
  "allocation",
  "method-trust",
]);

const contentEl = document.getElementById("app-content");
const drawerEl = document.getElementById("inspection-drawer");
const drawerBodyEl = document.getElementById("drawer-body");
const closeDrawerBtn = document.getElementById("close-drawer-btn");

let drawerOnClose = null;

export function openDrawer(html, onClose = null) {
  drawerOnClose = onClose;
  drawerBodyEl.innerHTML = html;
  drawerEl.classList.add("open");
  drawerEl.setAttribute("aria-hidden", "false");
}

export function closeDrawer() {
  drawerEl.classList.remove("open");
  drawerEl.setAttribute("aria-hidden", "true");
  document.querySelectorAll(".kpi-card.selected").forEach((el) => {
    el.classList.remove("selected");
    const lbl = el.querySelector(".kpi-foot-label");
    if (lbl) lbl.textContent = "Click to inspect";
  });
  if (drawerOnClose) {
    const cb = drawerOnClose;
    drawerOnClose = null;
    cb();
  }
}

closeDrawerBtn.addEventListener("click", closeDrawer);

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && drawerEl.classList.contains("open")) {
    closeDrawer();
  }
});

document.addEventListener("click", (e) => {
  if (!drawerEl.classList.contains("open")) return;
  if (
    drawerEl.contains(e.target) ||
    e.target.closest(".kpi-card") ||
    e.target.id === "map-canvas" ||
    e.target.id === "in-dots-cv" ||
    e.target.closest("tr[data-in-row]")
  )
    return;
  closeDrawer();
});

function gaugeHtml(share, ariaLabel, labelText, tooltipText) {
  const r = 40;
  const circ = 2 * Math.PI * r;
  const clamped = Math.max(0, Math.min(1, share));
  const dash = (clamped * circ).toFixed(1);
  const pct = fmtPct(share, 0, true);
  return `
    <div class="gauge-card" tabindex="0">
      <div class="gauge-ring-wrap">
        <svg class="gauge-ring-svg" viewBox="0 0 100 100" aria-label="${pct} ${ariaLabel}">
          <circle cx="50" cy="50" r="${r}" fill="none" stroke="#E3DDD0" stroke-width="10"></circle>
          <circle cx="50" cy="50" r="${r}" fill="none" stroke="#0F6B5C" stroke-width="10"
            stroke-linecap="round" stroke-dasharray="${dash} ${circ.toFixed(1)}"
            transform="rotate(-90 50 50)"></circle>
        </svg>
        <div class="gauge-center tabular-nums">${pct}</div>
        <div class="gauge-tooltip" role="tooltip">${tooltipText}: ${pct} served</div>
      </div>
      <div>
        <div class="gauge-label">${labelText}</div>
        <div class="gauge-title">${pct} served with short waits</div>
        <p class="gauge-sub">Chargers within a 10-minute trip</p>
      </div>
    </div>
  `;
}

function miniRingSvg(pct, color) {
  const r = 14;
  const circ = 2 * Math.PI * r;
  const dash = ((Math.max(0, Math.min(100, pct)) / 100) * circ).toFixed(1);
  return `
    <svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true" style="flex-shrink:0;">
      <circle cx="18" cy="18" r="${r}" fill="none" stroke="#E3DDD0" stroke-width="4"></circle>
      <circle cx="18" cy="18" r="${r}" fill="none" stroke="${color}" stroke-width="4"
        stroke-linecap="round" stroke-dasharray="${dash} ${circ.toFixed(1)}"
        transform="rotate(-90 18 18)"></circle>
    </svg>
  `;
}

function miniBarHtml(widthPct, color) {
  return `
    <div class="mini-bar" aria-hidden="true">
      <div class="mini-bar-fill" style="width:${Math.max(0, Math.min(100, widthPct)).toFixed(1)}%;background-color:${color};"></div>
    </div>
  `;
}

function drawerHtml(card) {
  const badgeClass = card.isScenario ? "drawer-badge scenario" : "drawer-badge";
  return `
    <span class="${badgeClass}">${card.badge}</span>
    <h3 class="drawer-title">${card.title}</h3>
    <div class="drawer-sections">
      <div class="drawer-sec">
        <h4>What this means</h4>
        <p>${card.means}</p>
      </div>
      <div class="drawer-sec">
        <h4>Where the number comes from</h4>
        <p>${card.source}</p>
      </div>
      <div class="drawer-sec">
        <h4>How sure we are</h4>
        <p>${card.sure}</p>
      </div>
    </div>
  `;
}

async function renderOverview() {
  const [summary, cai, req, fm, national] = await Promise.all([
    get("summary"),
    get("cai"),
    get("requirement"),
    get("forecast_monthly"),
    get("national"),
  ]);
  const groups = summary.optimize.groups;
  const lightShare = groups.light.served_share_no_new_plugs;
  const carShare = groups.car.served_share_no_new_plugs;
  const lightPct = fmtPct(lightShare, 0, true);
  const carPct = fmtPct(carShare, 0, true);

  const ad = summary.adequacy_delhi;
  const wiLight = cai.zones.what_if.light;
  const wiCar = cai.zones.what_if.car;
  const leg = cai.legacy;
  const officialStations = Number(
    String(national.completeness_ledger.benchmark || "").replace(/[^0-9]/g, "")
  ) || Math.round(ad.ev_total / leg.delhi_evs_per_official_station);
  const registryPct = fmtPct(summary.n_stations / officialStations, 1, true);

  const stNow = fm.stock_2026_10;
  const s2w = stNow["2W"] || 0;
  const s3w = stNow["3W"] || 0;
  const scar = stNow["Car"] || 0;
  const sother = (stNow["Bus"] || 0) + (stNow["Goods"] || 0);
  const stot = s2w + s3w + scar + sother || 1;
  const regBarPct = Math.min(100, (summary.n_stations / officialStations) * 100);

  const todayPub = req.today_2026_10.public["x1.0"];
  const b2030 = req.scenarios.base["2030"];
  const p2030 = b2030.public["x1.0"];
  const maxPlug = p2030[1] || 1;

  const classes = ["2W", "3W", "Car", "Bus", "Goods"];
  const tot2030 = (scen) =>
    classes.reduce((acc, c) => acc + fm.scenarios[scen][c].stock_end["2030"], 0);
  const evLow = tot2030("low");
  const evBase = tot2030("base");
  const evHigh = tot2030("high");
  const evToday = ad.ev_total;
  const yMax = evHigh * 1.05;
  const yScale = (v) => (88 - ((v - evToday * 0.8) / (yMax - evToday * 0.8)) * 74).toFixed(1);
  const yToday = yScale(evToday);
  const yLow = yScale(evLow);
  const yBase = yScale(evBase);
  const yHigh = yScale(evHigh);

  const ncrRows = Object.entries(summary.ncr.scenarios.low).map(([zone, v]) => {
    const twoW = Number(v.pct_light_EVs_no_charger_in_reach);
    const car = Number(v.pct_car_EVs_no_fast_charger_in_reach);
    const isObs = String(v.basis || "").startsWith("obs");
    return {
      zone,
      evs: Number(v.evs),
      twoW,
      car,
      basis: isObs ? "Observed" : "Scenario",
      isObs,
    };
  });

  const kpiCards = [
    {
      value: fmtPct(ad.slow_swap_2W3W.ev_share_with_zero_access_pct, 1),
      visual: miniRingSvg(ad.slow_swap_2W3W.ev_share_with_zero_access_pct, "#B7791F"),
      desc: "of 2W/3W EVs have no slow charger or swap point in reach (Delhi, registry sample).",
      badge: "Observed · Registry sample",
      isScenario: false,
      title: `${fmtPct(ad.slow_swap_2W3W.ev_share_with_zero_access_pct, 1)} — 2W/3W without slow charger`,
      means: `${fmtPct(ad.slow_swap_2W3W.ev_share_with_zero_access_pct, 1)} of Delhi's ${fmt(ad.ev_total)} active EVs (2W/3W share) have zero slow AC or swap points within a 10-minute trip. Median access is ${fmt(ad.slow_swap_2W3W.median_pts_per_1000EV, 1)} points per 1,000 EVs (mean ${fmt(ad.slow_swap_2W3W.mean_pts_per_1000EV_pop_weighted, 2)}).`,
      source: `Computed from ${fmt(ad.stations_used)} active stations (${fmt(ad.points_used)} points) in the merged OSM, OpenChargeMap, and NDMC registry against VAHAN EV counts.`,
      sure: `Registry holds ${fmt(summary.n_stations)} stations vs about ${fmt(officialStations)} officially (${registryPct} sample).`,
    },
    {
      value: fmtPct(ad.fast_dc_cars.ev_share_with_zero_access_pct, 1),
      visual: miniRingSvg(ad.fast_dc_cars.ev_share_with_zero_access_pct, "#4A6A8A"),
      desc: "of electric cars have no DC fast charger in reach.",
      badge: "Observed · Registry sample",
      isScenario: false,
      title: `${fmtPct(ad.fast_dc_cars.ev_share_with_zero_access_pct, 1)} — Cars without DC fast charger`,
      means: `${fmtPct(ad.fast_dc_cars.ev_share_with_zero_access_pct, 1)} of electric cars have no DC fast charger within a 10-minute trip. Median access is ${fmt(ad.fast_dc_cars.median_pts_per_1000EV, 2)} points per 1,000 EVs (mean ${fmt(ad.fast_dc_cars.mean_pts_per_1000EV_pop_weighted, 1)}).`,
      source: `Evaluated across ${fmt(ad.stations_used)} registry stations (${fmt(ad.points_used)} points) and VAHAN car registrations.`,
      sure: `Sample covers ${fmt(summary.n_stations)} known stations (${registryPct} of official); unknown-class stations count at 50% weight.`,
    },
    {
      value: fmtPct(wiLight.pct_demand_underserved, 1),
      visual: miniBarHtml(wiLight.pct_demand_underserved, "#C8452B"),
      desc: "of Delhi 2W/3W peak demand is in under-served cells (CAI < 1) even if the FULL official network is assumed.",
      badge: "Scenario · Full official network",
      isScenario: true,
      title: `${fmtPct(wiLight.pct_demand_underserved, 1)} — Under-served peak demand`,
      means: `${fmtPct(wiLight.pct_demand_underserved, 1)} of 2W/3W peak demand (${fmtPct(wiLight.pct_cells_underserved, 1)} of cells) sits in under-served areas (CAI < 1). For cars, ${fmtPct(wiCar.pct_demand_underserved, 1)} of demand (${fmtPct(wiCar.pct_cells_underserved, 1)} of cells) is under-served.`,
      source: `E2SFCA catchment in Erlangs vs Erlang C target A* = ${fmt(cai.a_star.light, 3)} plugs/Erlang (≤ ${fmt(cai.wmax_min, 0)} min wait).`,
      sure: `What-if scales non-NDMC registry stations ×${fmt(cai.what_if_scale, 2)} to match the official station total.`,
    },
    {
      value: fmt(leg.light.citywide_ratio_CAI, 2),
      valueAccent: true,
      visual: miniBarHtml(Math.min(100, (leg.light.citywide_ratio_CAI / 2.5) * 100), "#0F6B5C"),
      desc: "city-wide average CAI looks fine, yet the gaps are hidden inside it.",
      sub: `An average hides the gaps. Old ratio: ${fmt(leg.delhi_evs_per_official_point)} EVs per official point.`,
      badge: "Observed · Aggregate metric",
      isScenario: false,
      title: `${fmt(leg.light.citywide_ratio_CAI, 2)} — City-wide average CAI`,
      means: `City-wide averages ${fmt(leg.light.city_avg_plugs_per_Erlang, 2)} plugs/Erlang for 2W/3W (CAI ${fmt(leg.light.citywide_ratio_CAI, 2)}) and ${fmt(leg.car.city_avg_plugs_per_Erlang, 2)} for cars (CAI ${fmt(leg.car.citywide_ratio_CAI, 2)}), masking local deficits.`,
      source: `Ratio of city-wide average plugs/Erlang to A* = ${fmt(leg.light.A_star, 3)}, beside ${fmt(leg.delhi_evs_per_official_point)} EVs per official point (${fmt(leg.delhi_evs_per_official_station)} per station).`,
      sure: `Aggregate ratios hide spatial gaps: ${fmtPct(wiLight.pct_demand_underserved, 1)} of 2W/3W demand still has CAI < 1.`,
    },
  ];

  contentEl.innerHTML = `
    <header class="page-header">
      <div>
        <h1 class="page-title">Overview</h1>
        <p class="page-intro">Where Delhi-NCR's EV drivers are left without a charger, and what building would fix it.</p>
      </div>
    </header>

    <section class="glance-card" aria-label="The answer in one glance">
      <div class="glance-head">
        <div>
          <div class="glance-kicker">THE ANSWER IN ONE GLANCE</div>
          <h2 class="glance-headline">
            Today only ${lightPct} of 2W/3W and ${carPct} of car peak charging demand can be served with short waits.
          </h2>
        </div>
        <span class="whatif-pill">What-if: the full official network is assumed.</span>
      </div>

      <div class="gauges-grid">
        ${gaugeHtml(lightShare, "2W/3W peak demand served", "2W / 3W PEAK DEMAND", "2W/3W peak demand")}
        ${gaugeHtml(carShare, "Car peak demand served", "CAR PEAK DEMAND", "Car peak demand")}
      </div>
    </section>

    <section class="section-block" aria-label="Who is left out">
      <div class="section-head">
        <h2 class="section-title">Who is left out</h2>
        <span class="section-hint">Click any card to inspect</span>
      </div>
      <div class="kpi-grid">
        ${kpiCards
          .map(
            (c, i) => `
          <article class="kpi-card" data-kpi-idx="${i}" tabindex="0" role="button" aria-label="Inspect ${c.title}">
            <div>
              <div class="kpi-top">
                <span class="kpi-num tabular-nums${c.valueAccent ? " accent" : ""}">${c.value}</span>
                ${c.visual}
              </div>
              <p class="kpi-desc">${c.desc}</p>
              ${c.sub ? `<p class="kpi-sub">${c.sub}</p>` : ""}
            </div>
            <div class="kpi-foot">
              <span class="kpi-foot-label">Click to inspect</span>
              <span>Inspect →</span>
            </div>
          </article>
        `
          )
          .join("")}
      </div>
    </section>

    <section class="section-block" aria-label="The fleet and what's coming">
      <div class="section-head">
        <h2 class="section-title">The fleet and what's coming</h2>
      </div>
      <div class="kpi-grid">
        <article class="fleet-card" tabindex="0">
          <div>
            <div class="fleet-num tabular-nums">${fmt(ad.ev_total)}</div>
            <p class="fleet-desc">active EVs in Delhi (VAHAN).</p>
            <div class="stack-bar" role="img" aria-label="EV fleet breakdown by class">
              <div style="width:${((s2w / stot) * 100).toFixed(1)}%;background:#0F6B5C;" title="2W: ${fmt(Math.round(s2w / 1000))}k"></div>
              <div style="width:${((s3w / stot) * 100).toFixed(1)}%;background:#4A6A8A;" title="3W: ${fmt(Math.round(s3w / 1000))}k"></div>
              <div style="width:${((scar / stot) * 100).toFixed(1)}%;background:#B7791F;" title="Cars: ${fmt(Math.round(scar / 1000))}k"></div>
              <div style="width:${((sother / stot) * 100).toFixed(1)}%;background:#E3DDD0;" title="Bus &amp; Goods: ${fmt(Math.round(sother / 1000))}k"></div>
            </div>
            <div class="stack-legend tabular-nums">
              <span class="stack-legend-item"><span class="swatch" style="background:#0F6B5C;"></span>2W ${fmt(Math.round(s2w / 1000))}k</span>
              <span class="stack-legend-item"><span class="swatch" style="background:#4A6A8A;"></span>3W ${fmt(Math.round(s3w / 1000))}k</span>
              <span class="stack-legend-item"><span class="swatch" style="background:#B7791F;"></span>cars ${fmt(Math.round(scar / 1000))}k</span>
            </div>
          </div>
        </article>

        <article class="fleet-card" tabindex="0">
          <div>
            <div class="kpi-top">
              <span class="fleet-num tabular-nums">${fmt(summary.n_stations)}</span>
              <span class="sample-chip">sample</span>
            </div>
            <p class="fleet-desc">stations in our registry vs about <strong style="color:var(--ink);">${fmt(officialStations)}</strong> officially (benchmark).</p>
            <div class="bar-rows tabular-nums">
              <div>
                <div class="bar-row-head"><span>Our registry</span><span>${fmt(summary.n_stations)}</span></div>
                <div class="bar-track"><div class="bar-fill" style="width:${regBarPct.toFixed(1)}%;background:#B7791F;"></div></div>
              </div>
              <div>
                <div class="bar-row-head"><span>Official benchmark</span><span>${fmt(officialStations)}</span></div>
                <div class="bar-track"><div class="bar-fill" style="width:100%;background:#4A6A8A;"></div></div>
              </div>
            </div>
          </div>
        </article>

        <article class="fleet-card" tabindex="0">
          <div>
            <div class="fleet-num range tabular-nums">${fmt(p2030[0])}–${fmt(p2030[1])}</div>
            <p class="fleet-desc">public charge points Delhi needs by end-2030 (base case, monthly forecast), plus about ${fmt(b2030.depot_plugs)} depot plugs for buses and goods vehicles.</p>
            <div class="bar-rows tabular-nums">
              <div>
                <div class="bar-row-head"><span>Today</span><span>${fmt(todayPub[0])}–${fmt(todayPub[1])}</span></div>
                <div class="bar-track bordered">
                  <div class="bar-range" style="left:${((todayPub[0] / maxPlug) * 100).toFixed(1)}%;width:${(((todayPub[1] - todayPub[0]) / maxPlug) * 100).toFixed(1)}%;background:#4A6A8A;" title="Today: ${fmt(todayPub[0])}–${fmt(todayPub[1])}"></div>
                </div>
              </div>
              <div>
                <div class="bar-row-head"><span>By end-2030</span><span>${fmt(p2030[0])}–${fmt(p2030[1])}</span></div>
                <div class="bar-track bordered">
                  <div class="bar-range" style="left:${((p2030[0] / maxPlug) * 100).toFixed(1)}%;width:${(((p2030[1] - p2030[0]) / maxPlug) * 100).toFixed(1)}%;background:#0F6B5C;" title="By end-2030: ${fmt(p2030[0])}–${fmt(p2030[1])}"></div>
                </div>
              </div>
            </div>
          </div>
        </article>

        <article class="fleet-card" tabindex="0">
          <div>
            <div class="fleet-num tabular-nums">${fmt(evBase)}</div>
            <p class="fleet-desc">EVs projected in Delhi by Dec 2030 (base, all classes), range ${fmt(evLow)}–${fmt(evHigh)}.</p>
            <svg class="fan-svg" viewBox="0 0 245 112" aria-label="2030 EV projection fan chart">
              <polygon fill="#0F6B5C" fill-opacity="0.14" points="10,${yToday} 135,${yHigh} 135,${yLow}"></polygon>
              <line stroke="#4A6A8A" stroke-dasharray="3,2" stroke-width="1.5" x1="10" x2="135" y1="${yToday}" y2="${yHigh}"></line>
              <line stroke="#0F6B5C" stroke-width="2.5" x1="10" x2="135" y1="${yToday}" y2="${yBase}"></line>
              <line stroke="#B7791F" stroke-dasharray="3,2" stroke-width="1.5" x1="10" x2="135" y1="${yToday}" y2="${yLow}"></line>
              <circle cx="135" cy="${yHigh}" fill="#4A6A8A" r="2.5"></circle>
              <circle cx="135" cy="${yBase}" fill="#0F6B5C" r="3"></circle>
              <circle cx="135" cy="${yLow}" fill="#B7791F" r="2.5"></circle>
              <text fill="#4A6A8A" font-size="9.5" font-weight="600" x="141" y="${Number(yHigh) + 3}">High ${fmt(evHigh)}</text>
              <text fill="#0F6B5C" font-size="9.5" font-weight="600" x="141" y="${Number(yBase) + 3}">Base ${fmt(evBase)}</text>
              <text fill="#B7791F" font-size="9.5" font-weight="600" x="141" y="${Number(yLow) + 3}">Low ${fmt(evLow)}</text>
              <text fill="#5E5B52" font-size="9.5" x="10" y="106">Today</text>
              <text fill="#5E5B52" font-size="9.5" x="112" y="106">Dec 2030</text>
            </svg>
          </div>
        </article>
      </div>
    </section>

    <section class="ncr-card" aria-label="NCR zones: EVs with no charger in reach">
      <div class="ncr-head">
        <h2 class="section-title">NCR zones: EVs with no charger in reach</h2>
        <span class="section-hint">Click column headers to sort</span>
      </div>
      <div class="table-wrap">
        <table class="ncr-table tabular-nums" id="ncr-zones-table">
          <thead>
            <tr>
              <th data-sort="zone">Zone <span class="sort-ind">↕</span></th>
              <th class="num" data-sort="evs">EVs <span class="sort-ind">↕</span></th>
              <th data-sort="twoW">2W/3W no access <span class="sort-ind">↕</span></th>
              <th data-sort="car">Car no DC fast <span class="sort-ind">↕</span></th>
              <th data-sort="basis">Basis <span class="sort-ind">↕</span></th>
            </tr>
          </thead>
          <tbody>
            ${ncrRows
              .map((r) => {
                const twoWHigh = r.twoW >= 70;
                const carHigh = r.car >= 70;
                const twoWColor = twoWHigh ? "#C8452B" : "#B7791F";
                const carColor = carHigh ? "#C8452B" : "#4A6A8A";
                const twoWLbl = fmtPct(r.twoW, r.twoW === 100 ? 0 : 1);
                const carLbl = fmtPct(r.car, r.car === 100 ? 0 : 1);
                return `
                  <tr data-zone="${r.zone}" data-evs="${r.evs}" data-twow="${r.twoW}" data-car="${r.car}" data-basis="${r.basis}">
                    <td>${r.zone}</td>
                    <td class="num">${fmt(r.evs)}</td>
                    <td>
                      <div class="cell-bar-wrap">
                        <span class="cell-pct${twoWHigh ? " high-gap" : ""}">${twoWLbl}</span>
                        <div class="cell-bar-track">
                          <div class="cell-bar-fill" style="width:${Math.min(100, r.twoW)}%;background:${twoWColor};"></div>
                        </div>
                      </div>
                    </td>
                    <td>
                      <div class="cell-bar-wrap">
                        <span class="cell-pct${carHigh ? " high-gap" : ""}">${carLbl}</span>
                        <div class="cell-bar-track">
                          <div class="cell-bar-fill" style="width:${Math.min(100, r.car)}%;background:${carColor};"></div>
                        </div>
                      </div>
                    </td>
                    <td><span class="basis-chip ${r.isObs ? "observed" : "scenario"}">${r.basis}</span></td>
                  </tr>
                `;
              })
              .join("")}
          </tbody>
        </table>
      </div>
      <p class="ncr-note">Delhi = observed VAHAN. Faridabad = observed VAHAN HR-51. Others = SCENARIO, low confidence.</p>
    </section>

    <footer class="overview-footer">
      <a class="btn-primary" href="#map">
        <span>See where on the Map</span>
        <span class="material-symbols-outlined">arrow_forward</span>
      </a>
      <a class="btn-secondary" href="#method-trust">
        <span>Read the limits in Method &amp; trust</span>
      </a>
    </footer>
  `;

  const ncrTable = document.getElementById("ncr-zones-table");
  if (ncrTable) {
    const headers = ncrTable.querySelectorAll("th[data-sort]");
    const tbody = ncrTable.querySelector("tbody");
    const sortDir = {};
    headers.forEach((th) => {
      th.addEventListener("click", () => {
        const key = th.dataset.sort;
        sortDir[key] = !sortDir[key];
        const asc = sortDir[key];
        headers.forEach((h) => {
          const ind = h.querySelector(".sort-ind");
          if (ind) ind.textContent = h === th ? (asc ? "↑" : "↓") : "↕";
        });
        const rows = Array.from(tbody.querySelectorAll("tr"));
        const attr = key === "twoW" ? "twow" : key;
        rows.sort((a, b) => {
          const va = a.dataset[attr];
          const vb = b.dataset[attr];
          const na = parseFloat(va);
          const nb = parseFloat(vb);
          if (!Number.isNaN(na) && !Number.isNaN(nb)) {
            return asc ? na - nb : nb - na;
          }
          return asc ? va.localeCompare(vb) : vb.localeCompare(va);
        });
        rows.forEach((row) => tbody.appendChild(row));
      });
    });
  }

  contentEl.querySelectorAll(".kpi-card").forEach((el) => {
    const select = () => {
      const idx = Number(el.dataset.kpiIdx);
      contentEl.querySelectorAll(".kpi-card").forEach((c) => {
        c.classList.remove("selected");
        const lbl = c.querySelector(".kpi-foot-label");
        if (lbl) lbl.textContent = "Click to inspect";
      });
      el.classList.add("selected");
      const lbl = el.querySelector(".kpi-foot-label");
      if (lbl) lbl.textContent = "Selected";
      openDrawer(drawerHtml(kpiCards[idx]));
    };
    el.addEventListener("click", select);
    el.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        select();
      }
    });
  });
}

function activeRoute() {
  const raw = window.location.hash.replace(/^#/, "");
  if (raw === "where" || raw.startsWith("where/")) {
    return { route: "where-to-build", sub: raw.split("/")[1] || "compare" };
  }
  if (raw === "alloc" || raw.startsWith("alloc/")) {
    return { route: "allocation", sub: raw.split("/")[1] || "planner" };
  }
  if (raw === "method" || raw.startsWith("method/")) {
    return { route: "method-trust", sub: raw.split("/")[1] || "how" };
  }
  return { route: ROUTES.has(raw) ? raw : "overview", sub: null };
}

let cleanupRoute = null;

async function renderRoute() {
  const { route, sub } = activeRoute();
  if (cleanupRoute) {
    cleanupRoute();
    cleanupRoute = null;
  }
  document.querySelectorAll(".nav-link").forEach((link) => {
    link.classList.toggle("active", link.dataset.route === route);
  });
  const isMap = route === "map";
  contentEl.classList.toggle("map-mode", isMap);
  contentEl.parentElement.classList.toggle("map-mode", isMap);
  closeDrawer();
  if (route === "overview") {
    try {
      await renderOverview();
    } catch (err) {
      contentEl.innerHTML = `<div class="glance-card">Unable to load data: ${err.message}</div>`;
    }
  } else if (route === "map") {
    try {
      cleanupRoute = await renderMap(contentEl, { openDrawer, closeDrawer });
    } catch (err) {
      contentEl.innerHTML = `<div class="glance-card" style="margin:28px;">Unable to load map: ${err.message}</div>`;
    }
  } else if (route === "forecast-2030") {
    try {
      await renderForecast(contentEl);
    } catch (err) {
      contentEl.innerHTML = `<div class="glance-card">Unable to load forecast: ${err.message}</div>`;
    }
  } else if (route === "where-to-build") {
    try {
      await renderWhere(contentEl, sub || "compare");
    } catch (err) {
      contentEl.innerHTML = `<div class="glance-card">Unable to load view: ${err.message}</div>`;
    }
  } else if (route === "allocation") {
    try {
      await renderAllocation(contentEl, sub || "planner", { openDrawer, closeDrawer });
    } catch (err) {
      contentEl.innerHTML = `<div class="glance-card">Unable to load allocation: ${err.message}</div>`;
    }
  } else if (route === "method-trust") {
    try {
      await renderMethod(contentEl, sub || "how");
    } catch (err) {
      contentEl.innerHTML = `<div class="glance-card">Unable to load method: ${err.message}</div>`;
    }
  } else {
    contentEl.innerHTML = "";
  }
}

window.addEventListener("hashchange", renderRoute);
renderRoute();
