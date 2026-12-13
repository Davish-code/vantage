import { get, fmt } from "./data.js";

const TABS = [
  ["planner", "Allocation planner"],
  ["india", "India-wide layer"],
  ["split", "PM E-DRIVE state split"],
  ["census", "Census check"],
];

async function renderPlanner(panel) {
  const [alloc, dist] = await Promise.all([get("allocation"), get("districts")]);
  let grpKey = "light";
  let budIdx = 3;

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-5" style="display:flex;flex-direction:column;justify-content:space-between;gap:18px;">
        <div style="display:flex;flex-direction:column;gap:16px;">
          <div>
            <h2 class="wb-card-title">Allocation planner (PM E-DRIVE style)</h2>
            <p class="wb-card-sub">Given a plug budget, fill Delhi's planning blocks where the gain in adequacy (CAI) per plug is largest. Blocks are 4×4 km squares cut by the 13 real districts.</p>
          </div>

          <div>
            <div class="acc-subhead">Vehicle group</div>
            <div class="seg-2" role="group" aria-label="Vehicle group">
              <button class="seg-btn active" type="button" data-al-grp="light">2W/3W slow AC + swap</button>
              <button class="seg-btn" type="button" data-al-grp="car">Cars fast DC</button>
            </div>
          </div>

          <div>
            <div class="plan-slider-head">
              <label for="al-bud-slider">Plug budget</label>
              <span class="tabular-nums" id="al-bud-val" style="color:var(--accent);font-weight:600;">–</span>
            </div>
            <input class="plan-range" id="al-bud-slider" type="range" min="0" max="10" step="1" value="3">
          </div>

          <div class="wb-readout-box" id="al-res-box"></div>
        </div>

        <div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">
            <button class="btn-primary" id="al-exp-csv" type="button" style="border:none;cursor:pointer;">Export allocation table (CSV)</button>
            <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>What-if network</span>
          </div>
          <p class="fc-caption" id="al-note" style="margin-top:10px;"></p>
        </div>
      </section>

      <div class="wb-col-7" style="display:flex;flex-direction:column;gap:20px;">
        <section class="wb-card">
          <div class="wb-card-head">
            <h2 class="wb-card-title">Delhi 4×4 km allocation grid</h2>
            <span class="section-hint">13 districts · OpenStreetMap</span>
          </div>
          <div style="position:relative;background:var(--bg-page);border:1px solid var(--border-warm);border-radius:var(--radius-md);padding:12px;">
            <svg id="al-map-svg" viewBox="0 0 420 320" style="width:100%;height:260px;display:block;" aria-label="Delhi 4x4 km allocation grid"></svg>
            <div id="al-map-tip" class="map-tooltip hidden"></div>
          </div>
        </section>

        <section class="wb-card">
          <div class="wb-card-head">
            <h2 class="wb-card-title">Plugs per district</h2>
          </div>
          <div class="table-wrap" style="margin-top:0;">
            <table class="fc-table ncr-table tabular-nums">
              <thead>
                <tr>
                  <th>District</th>
                  <th class="num">Plugs</th>
                  <th class="num">Share</th>
                  <th class="num">Demand share</th>
                  <th class="num">Underserved now</th>
                  <th class="num">After</th>
                </tr>
              </thead>
              <tbody id="al-dist-tbody"></tbody>
            </table>
          </div>
        </section>

        <section class="wb-card">
          <div class="wb-card-head">
            <h2 class="wb-card-title">Top blocks</h2>
          </div>
          <div class="table-wrap" style="margin-top:0;">
            <table class="fc-table ncr-table tabular-nums">
              <thead>
                <tr>
                  <th>Block</th>
                  <th class="num">Plugs</th>
                  <th>Allocation</th>
                  <th class="num">Demand share</th>
                  <th class="num">CAI now</th>
                </tr>
              </thead>
              <tbody id="al-blk-tbody"></tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  `;

  const slider = document.getElementById("al-bud-slider");
  const budValEl = document.getElementById("al-bud-val");
  const resBox = document.getElementById("al-res-box");
  const noteEl = document.getElementById("al-note");
  const distTbody = document.getElementById("al-dist-tbody");
  const blkTbody = document.getElementById("al-blk-tbody");
  const mapSvg = document.getElementById("al-map-svg");
  const mapTip = document.getElementById("al-map-tip");

  const toXY = (lat, lon) => [
    (((lon - 76.84) / (77.36 - 76.84)) * 380 + 20).toFixed(1),
    (((28.9 - lat) / (28.9 - 28.4)) * 280 + 20).toFixed(1),
  ];

  const distPaths = (dist.districts || [])
    .map((d) => {
      const pts = d.ring.map((q) => toXY(q[0], q[1]).join(",")).join(" ");
      return `<polygon points="${pts}" fill="none" stroke="#C9C2B5" stroke-width="1"></polygon>`;
    })
    .join("");

  function update() {
    const g = alloc.groups[grpKey];
    slider.max = String(g.checkpoints.length - 1);
    budIdx = Math.min(budIdx, g.checkpoints.length - 1);
    slider.value = String(budIdx);
    const c0 = g.checkpoints[0];
    const cp = g.checkpoints[budIdx];

    budValEl.textContent = `${fmt(cp.plugs)} plugs`;
    resBox.innerHTML = `
      <div style="font-size:12px;color:var(--ink-muted);">Demand in underserved cells (CAI &lt; 1):</div>
      <div class="tabular-nums" style="margin-top:4px;font-family:var(--font-serif);font-size:20px;font-weight:500;color:var(--ink);">
        ${c0.pct_demand_underserved}% today → <span style="color:var(--accent);">${cp.pct_demand_underserved}%</span>
      </div>
      <div style="margin-top:4px;font-size:12px;color:var(--ink-muted);">average capped CAI ${c0.avg_capped_cai} → ${cp.avg_capped_cai}</div>
    `;
    noteEl.textContent = `National PM E-DRIVE budget for this class: ${fmt(g.national_pm_edrive_plugs)} plugs. ${alloc.setup.note}`;

    const tot = Object.values(cp.districts || {}).reduce((a, v) => a + v.plugs, 0) || 1;
    distTbody.innerHTML = Object.entries(cp.districts || {})
      .sort((a, b) => b[1].plugs - a[1].plugs || b[1].demand_share_pct - a[1].demand_share_pct)
      .map(
        ([n, v]) => `
        <tr>
          <td style="font-weight:600;">${n}</td>
          <td class="num" style="font-weight:600;">${fmt(v.plugs)}</td>
          <td class="num">${cp.plugs ? `${Math.round((100 * v.plugs) / tot)}%` : "–"}</td>
          <td class="num">${v.demand_share_pct}%</td>
          <td class="num">${c0.districts[n].pct_demand_underserved}%</td>
          <td class="num" style="font-weight:600;color:${v.pct_demand_underserved < c0.districts[n].pct_demand_underserved ? "var(--accent)" : "var(--ink)"};">${v.pct_demand_underserved}%</td>
        </tr>
      `
      )
      .join("");

    const rows = cp.allocation
      .map((n, b) => ({ n, b: g.blocks[b] }))
      .filter((r) => r.n > 0)
      .sort((a, b) => b.n - a.n)
      .slice(0, 14);
    const mx = rows.length ? rows[0].n : 1;
    blkTbody.innerHTML = rows.length
      ? rows
          .map(
            (r) => `
          <tr>
            <td style="font-weight:600;">${r.b.id}</td>
            <td class="num" style="font-weight:600;">${r.n}</td>
            <td style="width:32%;"><div style="height:8px;border-radius:4px;background:var(--accent);width:${((100 * r.n) / mx).toFixed(1)}%;"></div></td>
            <td class="num">${r.b.demand_share_pct}%</td>
            <td class="num">${r.b.cai_before_demand_weighted}</td>
          </tr>
        `
          )
          .join("")
      : `<tr><td colspan="5" style="color:var(--ink-muted);text-align:center;">Move the slider to add plugs.</td></tr>`;

    const rects = cp.allocation
      .map((n, b) => {
        const bl = g.blocks[b];
        const [x, y] = toXY(bl.lat, bl.lon);
        const s = n > 0 ? Math.max(10, Math.min(26, Math.sqrt(n) * 2.2)) : 6;
        const fill = n > 0 ? "rgba(15, 107, 92, 0.78)" : "rgba(201, 194, 181, 0.35)";
        return `<rect x="${(Number(x) - s / 2).toFixed(1)}" y="${(Number(y) - s / 2).toFixed(1)}" width="${s.toFixed(1)}" height="${s.toFixed(1)}" rx="2" fill="${fill}" stroke="#FFFFFF" stroke-width="0.8" data-bidx="${b}" data-n="${n}" style="cursor:pointer;"></rect>`;
      })
      .join("");
    mapSvg.innerHTML = distPaths + rects;

    mapSvg.querySelectorAll("rect").forEach((r) => {
      r.addEventListener("mouseenter", (e) => {
        const bl = g.blocks[Number(r.dataset.bidx)];
        mapTip.textContent = `${bl.id} (${bl.district}): ${r.dataset.n} plugs`;
        mapTip.classList.remove("hidden");
        const rect = mapSvg.getBoundingClientRect();
        mapTip.style.left = `${e.clientX - rect.left + 10}px`;
        mapTip.style.top = `${Math.max(8, e.clientY - rect.top - 26)}px`;
      });
      r.addEventListener("mouseleave", () => mapTip.classList.add("hidden"));
    });
  }

  panel.querySelectorAll("[data-al-grp]").forEach((btn) => {
    btn.addEventListener("click", () => {
      grpKey = btn.dataset.alGrp;
      panel.querySelectorAll("[data-al-grp]").forEach((b) => b.classList.toggle("active", b === btn));
      update();
    });
  });

  slider.addEventListener("input", () => {
    budIdx = Number(slider.value);
    update();
  });

  document.getElementById("al-exp-csv").addEventListener("click", () => {
    const g = alloc.groups[grpKey];
    const cp = g.checkpoints[budIdx];
    const csv =
      "block,district,lat,lon,plugs,demand_share_pct,cai_before\n" +
      cp.allocation
        .map((n, b) =>
          [
            g.blocks[b].id,
            g.blocks[b].district,
            g.blocks[b].lat,
            g.blocks[b].lon,
            n,
            g.blocks[b].demand_share_pct,
            g.blocks[b].cai_before_demand_weighted,
          ].join(",")
        )
        .filter((_, b) => cp.allocation[b] > 0)
        .join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = `vantage_allocation_${grpKey}_${cp.plugs}plugs.csv`;
    a.click();
  });

  update();
}

async function renderIndiaWide(panel, { openDrawer, closeDrawer } = {}) {
  const [na, npData, shapesData, hexGeo] = await Promise.all([
    get("national"),
    get("national_pop").catch(() => ({ states: [] })),
    get("state_shapes").catch(() => ({ states: [] })),
    get("hex_national_geo").catch(() => ({ res6: [], res7: [] })),
  ]);
  const np = {};
  (npData.states || []).forEach((x) => (np[x.state] = x));
  const L = na.completeness_ledger;
  const T = na.totals;

  // Compute each state's PM E-DRIVE share (%) from allocation.rows for active class & rule
  const allocRows = (na.allocation && na.allocation.rows) || [];
  const allocByState = {};
  allocRows.forEach((r) => {
    allocByState[r.state] = r;
  });

  let pmRule = "A"; // "A" | "B"
  let pmClass = "e-2W/3W"; // "e-2W/3W" | "e-4W fast" | "e-bus"

  const rows = (na.states || []).map((r) => {
    const p = np[r.state];
    return {
      state: r.state,
      pop: p ? p.population : null,
      per100k: p ? p.evs_per_100k : null,
      plugsPer100k: p ? p.public_plugs_needed_per_100k : null,
      evs: r.evs,
      plugs: r.plugs_needed_today,
      gap: Math.max(0, (r.plugs_needed_today || 0) - (r.points || 0)),
      stations: r.stations,
      points: r.points,
      fast: r.fast_points,
      pmShare: null,
    };
  });
  const byState = {};
  rows.forEach((r) => (byState[r.state] = r));

  function updatePmShares() {
    const colKey = `${pmRule} ${pmClass}`;
    const colTotal = allocRows.reduce((s, r) => s + (r[colKey] || 0), 0) || 1;
    rows.forEach((r) => {
      const ar = allocByState[r.state];
      r.pmShare = ar ? ((ar[colKey] || 0) / colTotal) * 100 : null;
    });
  }
  updatePmShares();

  let sortKey = "evs";
  let sortAsc = false;
  let metricMode = "per100k"; // "per100k" | "plugsPer100k" | "gap"
  let stationMode = "all"; // "off" | "all" | "fast"
  let hexMode = "off"; // "off" | "res6" | "res7"
  let hoveredState = null;
  let selectedState = null;

  // Pan & zoom state (normalized 0..1 view space, zoom >= 1)
  let zoom = 1;
  let panX = 0;
  let panY = 0;
  let drag = null;

  const METRIC_META = {
    per100k: {
      label: "EVs per 100,000 people",
      short: "EVs / 100k",
      format: (r) => (r.per100k != null ? fmt(Math.round(r.per100k)) : "–"),
      val: (r) => r.per100k || 0,
      note: "",
    },
    plugsPer100k: {
      label: "Public plugs needed per 100,000 people",
      short: "Plugs needed / 100k",
      format: (r) => (r.plugsPer100k != null ? r.plugsPer100k.toFixed(2) : "–"),
      val: (r) => r.plugsPer100k || 0,
      note: "",
    },
    gap: {
      label: "Gap: plugs needed minus points found in open data",
      short: "Gap (plugs)",
      format: (r) => fmt(r.gap),
      val: (r) => r.gap || 0,
      note: "derived, lower bound",
    },
  };

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">India-wide layer: stations, states and the PM E-DRIVE budget</h2>
            <p class="wb-card-sub"><b>${fmt(T.stations)}</b> stations placed in <b>${fmt(T.districts_with_a_station)}</b> of ${fmt(T.districts_total)} districts.</p>
          </div>
          <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Lower bound</span>
        </div>
        <p class="fc-caption" style="margin:0 0 16px;">Open data is thin in most states, not because chargers are absent. Delhi: ${fmt(L.ocm_delhi_stations)} stations in this open data vs about 1,919 official (${L.ocm_share_of_official_delhi_pct}%).</p>

        <div style="display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:20px;align-items:start;">
          <div style="background:var(--bg-page);border:1px solid var(--border-warm);border-radius:var(--radius-md);padding:12px;">
            <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:8px;">
              <div class="seg-2" style="width:100%;display:grid;grid-template-columns:repeat(3,1fr);" role="group" aria-label="State colour metric">
                <button class="seg-btn active" type="button" data-in-metric="per100k" style="padding:5px 6px;font-size:11px;">EVs / 100k</button>
                <button class="seg-btn" type="button" data-in-metric="plugsPer100k" style="padding:5px 6px;font-size:11px;">Plugs needed / 100k</button>
                <button class="seg-btn" type="button" data-in-metric="gap" style="padding:5px 6px;font-size:11px;">Gap (derived)</button>
              </div>
              <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between;">
                <div class="seg-2" style="width:auto;display:inline-flex;" role="group" aria-label="Stations overlay">
                  <button class="seg-btn" type="button" data-in-stn="off" style="padding:4px 7px;font-size:11px;">Stns: Off</button>
                  <button class="seg-btn active" type="button" data-in-stn="all" style="padding:4px 7px;font-size:11px;">All</button>
                  <button class="seg-btn" type="button" data-in-stn="fast" style="padding:4px 7px;font-size:11px;">Fast only</button>
                </div>
                <div class="seg-2" style="width:auto;display:inline-flex;" role="group" aria-label="Hexagons overlay">
                  <button class="seg-btn active" type="button" data-in-hex="off" style="padding:4px 7px;font-size:11px;">Hex: Off</button>
                  <button class="seg-btn" type="button" data-in-hex="res6" style="padding:4px 7px;font-size:11px;">Res 6</button>
                  <button class="seg-btn" type="button" data-in-hex="res7" style="padding:4px 7px;font-size:11px;">Res 7</button>
                </div>
              </div>
            </div>

            <div style="position:relative;">
              <canvas id="in-dots-cv" width="460" height="490" style="width:100%;height:auto;display:block;border-radius:8px;cursor:grab;"></canvas>
              <div style="position:absolute;top:8px;right:8px;display:flex;gap:4px;z-index:4;">
                <button class="map-ctrl-btn" type="button" id="in-zoom-in" title="Zoom in" style="width:28px;height:28px;font-size:14px;">+</button>
                <button class="map-ctrl-btn" type="button" id="in-zoom-out" title="Zoom out" style="width:28px;height:28px;font-size:14px;">−</button>
                <button class="map-ctrl-btn" type="button" id="in-zoom-reset" title="Reset view" style="height:28px;padding:0 8px;font-size:11px;">reset</button>
              </div>
              <div id="in-map-tip" style="display:none;position:absolute;pointer-events:none;background:#1A1F1D;color:#FFFFFF;font-size:12px;line-height:17px;padding:6px 10px;border-radius:6px;box-shadow:0 4px 12px rgba(0,0,0,0.18);max-width:230px;z-index:5;"></div>
            </div>

            <div id="in-legend" style="margin-top:8px;font-size:11.5px;color:var(--ink-muted);"></div>
            <p class="fc-caption" style="margin-top:6px;">Drag to pan, scroll to zoom, click a state for details. Low figures mean not in the open data.</p>
          </div>

          <div>
            <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px;">
              <div style="display:flex;align-items:center;gap:6px;">
                <span style="font-size:12px;font-weight:600;color:var(--ink-muted);">Rank by:</span>
                <div class="seg-2" style="width:auto;display:inline-flex;" role="group" aria-label="Rank states by">
                  <button class="seg-btn active" type="button" data-in-rank="evs" style="padding:4px 8px;font-size:11.5px;">total EVs</button>
                  <button class="seg-btn" type="button" data-in-rank="per100k" style="padding:4px 8px;font-size:11.5px;">per 100,000 people</button>
                </div>
              </div>
              <div style="display:flex;align-items:center;gap:6px;">
                <select id="in-pm-class" aria-label="PM E-DRIVE budget class" style="font-size:11.5px;padding:4px 6px;border:1px solid var(--border-warm);border-radius:6px;background:var(--bg-card);color:var(--ink);">
                  <option value="e-2W/3W">e-2W/3W</option>
                  <option value="e-4W fast">e-4W fast</option>
                  <option value="e-bus">e-bus</option>
                </select>
                <div class="seg-2" style="width:auto;display:inline-flex;" role="group" aria-label="PM E-DRIVE rule">
                  <button class="seg-btn active" type="button" data-in-pm-rule="A" style="padding:4px 8px;font-size:11.5px;">Rule A</button>
                  <button class="seg-btn" type="button" data-in-pm-rule="B" style="padding:4px 8px;font-size:11.5px;">Rule B</button>
                </div>
              </div>
            </div>
            <div class="table-wrap" style="margin-top:0;max-height:540px;overflow-y:auto;">
              <table class="fc-table ncr-table tabular-nums" id="in-st-table" style="font-size:12px;">
                <thead>
                  <tr>
                    <th data-in-sort="state" style="padding:8px 6px 8px 0;font-size:10.5px;">State <span class="sort-ind">↕</span></th>
                    <th class="num" data-in-sort="pop" style="padding:8px 6px;font-size:10.5px;">Pop <span class="sort-ind">↕</span></th>
                    <th class="num" data-in-sort="per100k" style="padding:8px 6px;font-size:10.5px;">EVs/100k <span class="sort-ind">↕</span></th>
                    <th class="num" data-in-sort="evs" style="padding:8px 6px;font-size:10.5px;">EVs <span class="sort-ind">↕</span></th>
                    <th class="num" data-in-sort="plugs" style="padding:8px 6px;font-size:10.5px;">Plugs<br>needed <span class="sort-ind">↕</span></th>
                    <th class="num" data-in-sort="stations" style="padding:8px 6px;font-size:10.5px;">Stations <span class="sort-ind">↕</span></th>
                    <th class="num" data-in-sort="points" style="padding:8px 6px;font-size:10.5px;">Pts <span class="sort-ind">↕</span></th>
                    <th class="num" data-in-sort="fast" style="padding:8px 6px;font-size:10.5px;">Fast <span class="sort-ind">↕</span></th>
                    <th class="num" data-in-sort="pmShare" style="padding:8px 0 8px 6px;font-size:10.5px;">PM E-DRIVE <span class="sort-ind">↕</span><br><span id="in-pm-sub" style="font-size:9.5px;font-weight:400;text-transform:none;">share of e-2W/3W, Rule A (computed)</span></th>
                  </tr>
                </thead>
                <tbody id="in-st-tbody"></tbody>
              </table>
            </div>
            <p class="fc-caption" style="margin-top:8px;">State rows use the all-states VAHAN download; Delhi's model uses the Delhi active-vehicle count (4,76,964).</p>
          </div>
        </div>
      </section>
    </div>
  `;

  const cv = document.getElementById("in-dots-cv");
  const ctx = cv.getContext("2d");
  const tip = document.getElementById("in-map-tip");
  const legend = document.getElementById("in-legend");
  const W = cv.width;
  const H = cv.height;
  const MIN_LON = 67.5;
  const MAX_LON = 98.2;
  const MIN_LAT = 6.2;
  const MAX_LAT = 37.8;

  const proj = (lat, lon) => {
    const nx = (lon - MIN_LON) / (MAX_LON - MIN_LON);
    const ny = (MAX_LAT - lat) / (MAX_LAT - MIN_LAT);
    return [((nx - 0.5) * zoom + 0.5) * W + panX, ((ny - 0.5) * zoom + 0.5) * H + panY];
  };
  const invProj = (px, py) => {
    const nx = (px - panX) / W - 0.5;
    const ny = (py - panY) / H - 0.5;
    const lon = MIN_LON + (nx / zoom + 0.5) * (MAX_LON - MIN_LON);
    const lat = MAX_LAT - (ny / zoom + 0.5) * (MAX_LAT - MIN_LAT);
    return [lon, lat];
  };

  const shapes = shapesData.states || [];
  const SMALL_STATES = new Set([
    "Delhi",
    "Chandigarh",
    "Goa",
    "Puducherry",
    "Sikkim",
    "Lakshadweep",
    "Andaman & Nicobar Islands",
    "Dadra & Nagar Haveli and Daman & Diu",
    "Daman & Diu",
    "Dadra & Nagar Haveli",
  ]);
  const smallCentroids = [];
  shapes.forEach((s) => {
    if (!SMALL_STATES.has(s.state) || !s.rings || !s.rings[0] || !s.rings[0].length) return;
    let slon = 0;
    let slat = 0;
    const ring = s.rings[0];
    ring.forEach(([lo, la]) => {
      slon += lo;
      slat += la;
    });
    smallCentroids.push({ state: s.state, lon: slon / ring.length, lat: slat / ring.length });
  });

  function metricMax() {
    const m = METRIC_META[metricMode];
    return Math.max(...rows.map((r) => m.val(r)), 1);
  }

  function shadeColor(name, maxV) {
    const r = byState[name];
    if (!r) return "#EFEAE0";
    const t = Math.pow(Math.max(0, Math.min(1, METRIC_META[metricMode].val(r) / maxV)), 0.55);
    const fade = hexMode !== "off" ? 0.45 : 1;
    const lerp = (a, b) => Math.round(a + (b - a) * t * fade);
    return `rgb(${lerp(240, 15)}, ${lerp(247, 107)}, ${lerp(244, 92)})`;
  }

  function pointInRing(lon, lat, ring) {
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const xi = ring[i][0];
      const yi = ring[i][1];
      const xj = ring[j][0];
      const yj = ring[j][1];
      const intersect =
        yi > lat !== yj > lat && lon < ((xj - xi) * (lat - yi)) / (yj - yi || 1e-12) + xi;
      if (intersect) inside = !inside;
    }
    return inside;
  }

  function hitState(lon, lat, px, py) {
    if (px != null && py != null) {
      for (const c of smallCentroids) {
        const [cx, cy] = proj(c.lat, c.lon);
        if (Math.hypot(px - cx, py - cy) <= 9) return c.state;
      }
    }
    for (const s of shapes) {
      for (const ring of s.rings || []) {
        if (pointInRing(lon, lat, ring)) return s.state;
      }
    }
    return null;
  }

  function drawLegend(maxV) {
    const m = METRIC_META[metricMode];
    const maxLbl = metricMode === "plugsPer100k" ? maxV.toFixed(1) : fmt(Math.round(maxV));
    const stnHtml =
      stationMode === "off"
        ? ""
        : stationMode === "fast"
        ? `<span><span class="swatch" style="background:#C8452B;border-radius:50%;margin-right:4px;"></span>Fast DC</span>`
        : `<span><span class="swatch" style="background:#0F6B5C;border-radius:50%;margin-right:4px;"></span>Slow / other</span><span><span class="swatch" style="background:#C8452B;border-radius:50%;margin-right:4px;"></span>Fast DC</span>`;
    const hexHtml =
      hexMode !== "off"
        ? `<div style="display:flex;align-items:center;gap:6px;margin-top:6px;"><span style="display:inline-block;width:28px;height:8px;border-radius:3px;background:linear-gradient(90deg, #F59E0B 0%, #B91C1C 100%);"></span><span>Hexagon colour = stations in open data</span></div>`
        : "";
    legend.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
        <span><b>${m.label}</b>${m.note ? ` <span class="fc-assumed-chip" style="padding:1px 6px;font-size:10px;">${m.note}</span>` : ""}</span>
      </div>
      <div style="display:flex;align-items:center;gap:6px;margin-top:4px;">
        <span>0</span>
        <span style="flex:1;height:8px;border-radius:4px;background:linear-gradient(90deg, #F0F7F4 0%, #0F6B5C 100%);border:1px solid var(--border-warm);"></span>
        <span>${maxLbl}</span>
      </div>
      ${hexHtml}
      ${stnHtml ? `<div style="display:flex;gap:12px;margin-top:6px;">${stnHtml}</div>` : ""}
    `;
  }

  function drawMap() {
    const maxV = metricMax();
    ctx.fillStyle = "#F0F5F2";
    ctx.fillRect(0, 0, W, H);

    shapes.forEach((s) => {
      ctx.beginPath();
      (s.rings || []).forEach((ring) => {
        ring.forEach(([lon, lat], i) => {
          const [x, y] = proj(lat, lon);
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.closePath();
      });
      ctx.fillStyle = shadeColor(s.state, maxV);
      ctx.fill();
      const isSel = s.state === selectedState;
      const isHov = s.state === hoveredState;
      ctx.strokeStyle = isSel ? "#C8452B" : isHov ? "#0F6B5C" : "#C9C2B5";
      ctx.lineWidth = isSel ? 2.2 : isHov ? 1.6 : 0.7;
      ctx.stroke();
    });

    if (hexMode === "res6" || hexMode === "res7") {
      const cells = hexGeo[hexMode] || [];
      const maxStn = Math.max(...cells.map((c) => c.stations || 0), 1);
      cells.forEach((c) => {
        if (!c.b || !c.b.length) return;
        const pts = c.b.map(([lat, lon]) => proj(lat, lon));
        let minX = Infinity;
        let maxX = -Infinity;
        let cx = 0;
        let cy = 0;
        pts.forEach(([x, y]) => {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          cx += x;
          cy += y;
        });
        cx /= pts.length;
        cy /= pts.length;

        ctx.beginPath();
        if (maxX - minX < 4) {
          const r = 2; // 4 px wide hexagon marker at national zoom
          for (let i = 0; i < 6; i++) {
            const a = (Math.PI / 3) * i;
            const hx = cx + r * Math.cos(a);
            const hy = cy + r * Math.sin(a);
            if (i === 0) ctx.moveTo(hx, hy);
            else ctx.lineTo(hx, hy);
          }
        } else {
          pts.forEach(([x, y], i) => {
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          });
        }
        ctx.closePath();

        const t = Math.pow(Math.min(1, (c.stations || 0) / maxStn), 0.45);
        const lerp = (a, b) => Math.round(a + (b - a) * t);
        ctx.fillStyle = `rgba(${lerp(245, 185)}, ${lerp(158, 28)}, ${lerp(11, 28)}, 0.9)`;
        ctx.fill();
        ctx.strokeStyle = "rgba(26, 31, 29, 0.45)";
        ctx.lineWidth = 0.6;
        ctx.stroke();
      });
    }

    if (stationMode !== "off") {
      (na.dots || []).forEach(([la, lo, isFast]) => {
        if (stationMode === "fast" && !isFast) return;
        const [x, y] = proj(la, lo);
        ctx.fillStyle = isFast ? "#C8452B" : "#0F6B5C";
        ctx.beginPath();
        ctx.arc(x, y, isFast ? 2.2 : 1.5, 0, Math.PI * 2);
        ctx.fill();
      });
    }

    // Small-state / UT ring markers so they are easy to see & click
    smallCentroids.forEach((c) => {
      const [cx, cy] = proj(c.lat, c.lon);
      const isSel = c.state === selectedState;
      const isHov = c.state === hoveredState;
      ctx.beginPath();
      ctx.arc(cx, cy, isSel ? 6 : 4.5, 0, Math.PI * 2);
      ctx.strokeStyle = isSel ? "#C8452B" : isHov ? "#0F6B5C" : "#1A1F1D";
      ctx.lineWidth = isSel ? 2 : 1.3;
      ctx.stroke();
    });

    drawLegend(maxV);
  }

  function openStateDrawer(stName) {
    const r = byState[stName];
    if (!r || typeof openDrawer !== "function") return;
    selectedState = stName;
    drawMap();
    renderTable();
    openDrawer(
      `
      <span class="basis-chip assumed">Lower bound</span>
      <h3 class="drawer-title">${r.state}</h3>
      <div class="cell-kv-list tabular-nums">
        <div class="cell-kv-row"><span class="cell-kv-key">Population</span><span class="cell-kv-val">${r.pop != null ? fmt(r.pop) : "–"}</span></div>
        <div class="cell-kv-row"><span class="cell-kv-key">EVs (VAHAN)</span><span class="cell-kv-val">${fmt(r.evs)}</span></div>
        <div class="cell-kv-row"><span class="cell-kv-key">EVs per 100,000</span><span class="cell-kv-val">${r.per100k != null ? fmt(Math.round(r.per100k)) : "–"}</span></div>
        <div class="cell-kv-row"><span class="cell-kv-key">Plugs needed</span><span class="cell-kv-val">${fmt(r.plugs)}</span></div>
        <div class="cell-kv-row"><span class="cell-kv-key">Stations found (open data)</span><span class="cell-kv-val">${fmt(r.stations)}</span></div>
        <div class="cell-kv-row"><span class="cell-kv-key">Points</span><span class="cell-kv-val">${fmt(r.points)}</span></div>
        <div class="cell-kv-row"><span class="cell-kv-key">Fast points</span><span class="cell-kv-val">${fmt(r.fast)}</span></div>
        <div class="cell-kv-row"><span class="cell-kv-key">PM E-DRIVE share (computed)</span><span class="cell-kv-val">${r.pmShare != null ? r.pmShare.toFixed(1) + "%" : "–"}</span></div>
      </div>
      <p class="fc-caption" style="margin-top:14px;">Low open-data counts mean not in the open data. Open data is thin in most states, not because chargers are absent.</p>
      `,
      () => {
        selectedState = null;
        drawMap();
        renderTable();
      }
    );
  }

  cv.addEventListener("mousedown", (e) => {
    drag = { x: e.clientX, y: e.clientY, px: panX, py: panY, moved: false };
    cv.style.cursor = "grabbing";
  });
  window.addEventListener("mouseup", () => {
    drag = null;
    cv.style.cursor = "grab";
  });
  cv.addEventListener("mousemove", (e) => {
    if (drag) {
      const dx = e.clientX - drag.x;
      const dy = e.clientY - drag.y;
      if (Math.hypot(dx, dy) > 3) drag.moved = true;
      panX = drag.px + dx;
      panY = drag.py + dy;
      drawMap();
      return;
    }
    const rect = cv.getBoundingClientRect();
    const px = ((e.clientX - rect.left) / rect.width) * W;
    const py = ((e.clientY - rect.top) / rect.height) * H;
    const [lon, lat] = invProj(px, py);
    const st = hitState(lon, lat, px, py);
    if (st !== hoveredState) {
      hoveredState = st;
      drawMap();
    }
    if (!st) {
      tip.style.display = "none";
      return;
    }
    const r = byState[st];
    const m = METRIC_META[metricMode];
    tip.innerHTML = r
      ? `<b>${r.state}</b><br>${m.short}: <b>${m.format(r)}</b>`
      : `<b>${st}</b>`;
    tip.style.display = "block";
    tip.style.left = Math.min(e.clientX - rect.left + 12, rect.width - 200) + "px";
    tip.style.top = Math.max(e.clientY - rect.top - 10, 8) + "px";
  });
  cv.addEventListener("mouseleave", () => {
    hoveredState = null;
    tip.style.display = "none";
    drawMap();
  });
  cv.addEventListener("click", (e) => {
    if (drag && drag.moved) return;
    const rect = cv.getBoundingClientRect();
    const px = ((e.clientX - rect.left) / rect.width) * W;
    const py = ((e.clientY - rect.top) / rect.height) * H;
    const [lon, lat] = invProj(px, py);
    const st = hitState(lon, lat, px, py);
    if (st) openStateDrawer(st);
  });
  cv.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
      zoom = Math.max(1, Math.min(8, zoom * factor));
      if (zoom === 1) {
        panX = 0;
        panY = 0;
      }
      drawMap();
    },
    { passive: false }
  );

  document.getElementById("in-zoom-in").addEventListener("click", () => {
    zoom = Math.min(8, zoom * 1.35);
    drawMap();
  });
  document.getElementById("in-zoom-out").addEventListener("click", () => {
    zoom = Math.max(1, zoom / 1.35);
    if (zoom === 1) {
      panX = 0;
      panY = 0;
    }
    drawMap();
  });
  document.getElementById("in-zoom-reset").addEventListener("click", () => {
    zoom = 1;
    panX = 0;
    panY = 0;
    drawMap();
  });

  panel.querySelectorAll("[data-in-metric]").forEach((btn) =>
    btn.addEventListener("click", () => {
      metricMode = btn.dataset.inMetric;
      panel.querySelectorAll("[data-in-metric]").forEach((b) => b.classList.toggle("active", b === btn));
      drawMap();
    })
  );
  panel.querySelectorAll("[data-in-stn]").forEach((btn) =>
    btn.addEventListener("click", () => {
      stationMode = btn.dataset.inStn;
      panel.querySelectorAll("[data-in-stn]").forEach((b) => b.classList.toggle("active", b === btn));
      drawMap();
    })
  );
  panel.querySelectorAll("[data-in-hex]").forEach((btn) =>
    btn.addEventListener("click", () => {
      hexMode = btn.dataset.inHex;
      panel.querySelectorAll("[data-in-hex]").forEach((b) => b.classList.toggle("active", b === btn));
      drawMap();
    })
  );
  panel.querySelectorAll("[data-in-rank]").forEach((btn) =>
    btn.addEventListener("click", () => {
      sortKey = btn.dataset.inRank;
      sortAsc = false;
      panel.querySelectorAll("[data-in-rank]").forEach((b) => b.classList.toggle("active", b === btn));
      renderTable();
    })
  );

  panel.querySelectorAll("[data-in-pm-rule]").forEach((btn) =>
    btn.addEventListener("click", () => {
      pmRule = btn.dataset.inPmRule;
      panel.querySelectorAll("[data-in-pm-rule]").forEach((b) => b.classList.toggle("active", b === btn));
      updatePmShares();
      const sub = document.getElementById("in-pm-sub");
      if (sub) sub.textContent = `share of ${pmClass}, Rule ${pmRule} (computed)`;
      renderTable();
    })
  );
  const pmClassSel = document.getElementById("in-pm-class");
  pmClassSel.addEventListener("change", () => {
    pmClass = pmClassSel.value;
    updatePmShares();
    const sub = document.getElementById("in-pm-sub");
    if (sub) sub.textContent = `share of ${pmClass}, Rule ${pmRule} (computed)`;
    renderTable();
  });

  const tbody = document.getElementById("in-st-tbody");
  const headers = panel.querySelectorAll("#in-st-table th[data-in-sort]");

  function renderTable() {
    const sorted = [...rows].sort((a, b) => {
      const va = a[sortKey];
      const vb = b[sortKey];
      if (typeof va === "number" && typeof vb === "number") return sortAsc ? va - vb : vb - va;
      return sortAsc ? String(va || "").localeCompare(String(vb || "")) : String(vb || "").localeCompare(String(va || ""));
    });
    headers.forEach((h) => {
      const ind = h.querySelector(".sort-ind");
      if (ind) ind.textContent = h.dataset.inSort === sortKey ? (sortAsc ? "↑" : "↓") : "↕";
    });
    tbody.innerHTML = sorted
      .map(
        (r) => `
      <tr data-in-row="${r.state}" style="cursor:pointer;${r.state === selectedState ? "background-color:var(--bg-accent-soft);" : ""}">
        <td style="font-weight:600;padding:8px 6px 8px 0;font-size:12px;">${r.state}</td>
        <td class="num" style="padding:8px 6px;font-size:12px;">${r.pop != null ? fmt(r.pop) : "–"}</td>
        <td class="num" style="padding:8px 6px;font-size:12px;">${r.per100k != null ? fmt(r.per100k) : "–"}</td>
        <td class="num" style="padding:8px 6px;font-size:12px;">${fmt(r.evs)}</td>
        <td class="num" style="padding:8px 6px;font-size:12px;font-weight:600;color:var(--accent);">${fmt(r.plugs)}</td>
        <td class="num" style="padding:8px 6px;font-size:12px;">${fmt(r.stations)}</td>
        <td class="num" style="padding:8px 6px;font-size:12px;">${fmt(r.points)}</td>
        <td class="num" style="padding:8px 6px;font-size:12px;">${fmt(r.fast)}</td>
        <td class="num" style="padding:8px 0 8px 6px;font-size:12px;">${r.pmShare != null ? r.pmShare.toFixed(1) + "%" : "–"}</td>
      </tr>
    `
      )
      .join("");
    tbody.querySelectorAll("tr[data-in-row]").forEach((tr) =>
      tr.addEventListener("click", () => openStateDrawer(tr.dataset.inRow))
    );
  }

  headers.forEach((th) =>
    th.addEventListener("click", () => {
      const k = th.dataset.inSort;
      if (sortKey === k) sortAsc = !sortAsc;
      else {
        sortKey = k;
        sortAsc = k === "state";
      }
      renderTable();
    })
  );

  drawMap();
  renderTable();
}

async function renderSplit(panel) {
  const na = await get("national");
  const A = na.allocation;
  let rule = "A";

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">How to share the PM E-DRIVE charger budget across states</h2>
            <p class="wb-card-sub">${A.rule} Budget: ${Object.entries(A.budgets).map(([k, v]) => `${fmt(v)} ${k}`).join(", ")}.</p>
          </div>
          <div class="seg-2" style="width:160px;" role="group" aria-label="Allocation rule">
            <button class="seg-btn active" type="button" data-sp-rule="A">Rule A</button>
            <button class="seg-btn" type="button" data-sp-rule="B">Rule B</button>
          </div>
        </div>

        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>State</th>
                <th class="num">e-2W/3W</th>
                <th class="num">e-4W fast</th>
                <th class="num">e-bus</th>
              </tr>
            </thead>
            <tbody id="sp-tbody"></tbody>
          </table>
        </div>

        <div class="wb-readout-box" style="margin-top:16px;display:flex;align-items:center;gap:10px;">
          <span class="swatch" style="background:var(--accent);border-radius:50%;width:10px;height:10px;"></span>
          <span style="font-size:13px;font-weight:600;color:var(--accent);">Totals equal the three budgets (${Object.entries(A.budgets).map(([k, v]) => `${fmt(v)} ${k}`).join(" · ")}).</span>
        </div>
      </section>
    </div>
  `;

  const tbody = document.getElementById("sp-tbody");
  function renderRows() {
    const pfx = rule === "A" ? "A " : "B ";
    tbody.innerHTML = (A.rows || [])
      .slice(0, 15)
      .map(
        (r) => `
      <tr>
        <td style="font-weight:600;">${r.state}</td>
        <td class="num" style="font-weight:600;color:var(--accent);">${fmt(r[pfx + "e-2W/3W"] ?? r["A e-2W/3W"])}</td>
        <td class="num">${fmt(r[pfx + "e-4W fast"] ?? r["A e-4W fast"])}</td>
        <td class="num">${fmt(r[pfx + "e-bus"] ?? r["A e-bus"])}</td>
      </tr>
    `
      )
      .join("");
  }

  panel.querySelectorAll("[data-sp-rule]").forEach((btn) => {
    btn.addEventListener("click", () => {
      rule = btn.dataset.spRule;
      panel.querySelectorAll("[data-sp-rule]").forEach((b) => b.classList.toggle("active", b === btn));
      renderRows();
    });
  });
  renderRows();
}

async function renderCensus(panel) {
  const ce = await get("census");
  const rows = (ce.states || []).slice(0, 14);
  let sortKey = "population_2011";
  let sortAsc = false;

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Census 2011 cross-check of our population grid</h2>
            <p class="wb-card-sub">${ce.note || ""} A growth factor of roughly 1.10–1.20 from 2011 to 2020 is normal; values far outside that would mean a problem in the grid.</p>
          </div>
          <span class="basis-chip scenario" style="border:1px solid var(--border-warm);background:var(--bg-page);color:var(--ink-muted);">Context only</span>
        </div>

        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums" id="ce-table">
            <thead>
              <tr>
                <th data-ce-sort="state">State <span class="sort-ind">↕</span></th>
                <th class="num" data-ce-sort="population_2011">Census 2011 <span class="sort-ind">↕</span></th>
                <th class="num" data-ce-sort="worldpop_2020">WorldPop 2020 <span class="sort-ind">↕</span></th>
                <th class="num" data-ce-sort="growth_2011_to_2020">Growth × <span class="sort-ind">↕</span></th>
                <th class="num" data-ce-sort="persons_per_household">Persons / household <span class="sort-ind">↕</span></th>
                <th class="num" data-ce-sort="urban_share_pct">Urban share <span class="sort-ind">↕</span></th>
                <th class="num" data-ce-sort="other_workers_share_pct">Office/service workers <span class="sort-ind">↕</span></th>
              </tr>
            </thead>
            <tbody id="ce-tbody"></tbody>
          </table>
        </div>
        <p class="fc-caption" style="margin-top:12px;">2011 Census boundaries differ from current boundaries: Andhra Pradesh with Telangana, and J&amp;K with Ladakh, are combined.</p>
      </section>
    </div>
  `;

  const tbody = document.getElementById("ce-tbody");
  const headers = panel.querySelectorAll("#ce-table th[data-ce-sort]");

  function renderTable() {
    const sorted = [...rows].sort((a, b) => {
      const va = a[sortKey];
      const vb = b[sortKey];
      if (typeof va === "number" && typeof vb === "number") return sortAsc ? va - vb : vb - va;
      return sortAsc ? String(va || "").localeCompare(String(vb || "")) : String(vb || "").localeCompare(String(va || ""));
    });
    headers.forEach((h) => {
      const ind = h.querySelector(".sort-ind");
      if (ind) ind.textContent = h.dataset.ceSort === sortKey ? (sortAsc ? "↑" : "↓") : "↕";
    });
    tbody.innerHTML = sorted
      .map(
        (x) => `
      <tr>
        <td style="font-weight:600;">${x.state}</td>
        <td class="num">${fmt(x.population_2011)}</td>
        <td class="num">${x.worldpop_2020 ? fmt(x.worldpop_2020) : "–"}</td>
        <td class="num" style="font-weight:600;color:var(--accent);">${x.growth_2011_to_2020 || "–"}</td>
        <td class="num">${x.persons_per_household}</td>
        <td class="num">${x.urban_share_pct ?? "–"}%</td>
        <td class="num">${x.other_workers_share_pct ?? "–"}%</td>
      </tr>
    `
      )
      .join("");
  }

  headers.forEach((th) =>
    th.addEventListener("click", () => {
      const k = th.dataset.ceSort;
      if (sortKey === k) sortAsc = !sortAsc;
      else {
        sortKey = k;
        sortAsc = k === "state";
      }
      renderTable();
    })
  );
  renderTable();
}

export async function renderAllocation(container, subTab = "planner", drawerApi = {}) {
  const active = TABS.some(([k]) => k === subTab) ? subTab : "planner";

  container.innerHTML = `
    <div class="wb-wrap">
      <header>
        <h1 class="page-title">Allocation</h1>
        <p class="page-intro">How to share a charger budget across Delhi blocks and Indian states.</p>
      </header>

      <nav class="wb-tab-bar" aria-label="Allocation sections">
        ${TABS.map(
          ([k, label]) =>
            `<a class="wb-tab${k === active ? " active" : ""}" href="#alloc/${k}" data-al-tab="${k}">${label}</a>`
        ).join("")}
      </nav>

      <div id="alloc-panel" data-al-active="${active}"></div>
    </div>
  `;

  const panel = document.getElementById("alloc-panel");
  if (active === "planner") {
    await renderPlanner(panel);
  } else if (active === "india") {
    await renderIndiaWide(panel, drawerApi);
  } else if (active === "split") {
    await renderSplit(panel);
  } else if (active === "census") {
    await renderCensus(panel);
  }
}
