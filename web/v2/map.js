import { get, fmt, fmtPct } from "./data.js";

const mx = (lon) => (lon + 180) / 360;
const my = (lat) =>
  (1 - Math.log(Math.tan((lat * Math.PI) / 180) + 1 / Math.cos((lat * Math.PI) / 180)) / Math.PI) / 2;

function rampColor(t) {
  const c = Math.max(0, Math.min(1, t));
  let r, g, b;
  if (c < 0.5) {
    const u = c / 0.5;
    r = Math.round(200 + (245 - 200) * u);
    g = Math.round(69 + (199 - 69) * u);
    b = Math.round(43 + (126 - 43) * u);
  } else {
    const u = (c - 0.5) / 0.5;
    r = Math.round(245 + (15 - 245) * u);
    g = Math.round(199 + (107 - 199) * u);
    b = Math.round(126 + (92 - 126) * u);
  }
  return `rgb(${r},${g},${b})`;
}

function accessColor(v, mxv) {
  if (v <= 1e-9) return "#C8452B";
  return rampColor(Math.min(1, Math.sqrt(v / mxv)));
}

function caiColor(v) {
  if (v <= 1e-9) return "#C8452B";
  if (v < 1) return rampColor(v * 0.5);
  return rampColor(0.5 + Math.min(1, (v - 1) / 1.5) * 0.5);
}

const COLOUR_OPTIONS = {
  access: [
    ["light", "Slow AC + swap access (2W, 3W)"],
    ["fast", "Fast DC access (cars)"],
  ],
  cai: [
    ["cai_light", "CAI: 2W/3W (registry as is)"],
    ["cai_car", "CAI: cars (registry as is)"],
    ["caiwi_light", "CAI: 2W/3W (Delhi what-if, full network)"],
    ["caiwi_car", "CAI: cars (Delhi what-if, full network)"],
  ],
};

function radioOptionHtml(val, label, checked) {
  return `
    <label class="radio-opt${checked ? " active" : ""}">
      <input type="radio" name="colour_metric" value="${val}" ${checked ? "checked" : ""}>
      <span>${label}</span>
    </label>
  `;
}

function toggleRowHtml(id, label, checked) {
  return `
    <label class="toggle-row" for="${id}">
      <span>${label}</span>
      <input class="toggle-input" id="${id}" type="checkbox" ${checked ? "checked" : ""}>
      <span class="toggle-track" aria-hidden="true"></span>
    </label>
  `;
}

export async function renderMap(container, { openDrawer, closeDrawer } = {}) {
  const [cells, stations, cai, summary, trust, allocation, districts, scenarios] = await Promise.all([
    get("cells"),
    get("stations"),
    get("cai"),
    get("summary"),
    get("trust").catch(() => null),
    get("allocation").catch(() => null),
    get("districts").catch(() => null),
    get("scenarios").catch(() => null),
  ]);

  const lightOpt = summary.optimize.groups.light;
  const servedNow = fmtPct(lightOpt.served_share_no_new_plugs, 0, true);
  const servedAfter = fmtPct(lightOpt.budgets["300"].VANTAGE_milp, 0, true);

  container.innerHTML = `
    <div class="map-viewport" id="map-viewport">
      <canvas class="map-canvas" id="map-canvas"></canvas>

      <div class="map-tooltip hidden" id="map-tooltip" role="tooltip">
        <div>Cell: <strong class="tabular-nums" id="tt-cell">—</strong></div>
        <div>Access: <strong class="tabular-nums" id="tt-access">—</strong></div>
        <div>CAI: <strong class="tabular-nums" id="tt-cai">—</strong></div>
      </div>

      <section class="map-panel" aria-label="Map controls">
        <div class="map-panel-head">
          <span class="map-panel-title">Map controls</span>
          <button class="map-panel-toggle" id="toggle-panel-btn" type="button" aria-label="Collapse map controls">
            <span class="material-symbols-outlined" id="toggle-panel-icon">expand_less</span>
          </button>
        </div>

        <div class="map-panel-body" id="panel-body">
          <div class="map-panel-scroll">
            <div class="acc-item">
              <button class="acc-trigger" type="button" aria-expanded="true">
                <span>What to colour</span>
                <span class="material-symbols-outlined acc-icon">expand_less</span>
              </button>
              <div class="acc-content">
                <div>
                  <div class="acc-subhead">Access</div>
                  <div class="radio-list">
                    ${COLOUR_OPTIONS.access.map(([v, l], i) => radioOptionHtml(v, l, i === 0)).join("")}
                  </div>
                </div>
                <div>
                  <div class="acc-subhead">CAI (charging adequacy)</div>
                  <div class="radio-list">
                    ${COLOUR_OPTIONS.cai.map(([v, l]) => radioOptionHtml(v, l, false)).join("")}
                  </div>
                </div>
                ${radioOptionHtml("none", "No colouring", false)}
              </div>
            </div>

            <div class="acc-item">
              <button class="acc-trigger" type="button" aria-expanded="false">
                <span>Region and scenario</span>
                <span class="material-symbols-outlined acc-icon">expand_more</span>
              </button>
              <div class="acc-content hidden">
                <div>
                  <div class="acc-subhead-caps">Region</div>
                  <div class="seg-2" role="group" aria-label="Region">
                    <button class="seg-btn active" type="button" data-reg="ncr">Whole NCR</button>
                    <button class="seg-btn" type="button" data-reg="Delhi">Delhi only</button>
                  </div>
                </div>
                <div>
                  <div class="acc-subhead-caps">NCR EV scenario</div>
                  <div class="seg-2" role="group" aria-label="NCR EV scenario">
                    <button class="seg-btn active" type="button" data-scen="low">Low</button>
                    <button class="seg-btn" type="button" data-scen="high">High</button>
                  </div>
                </div>
              </div>
            </div>

            <div class="acc-item">
              <button class="acc-trigger" type="button" aria-expanded="false">
                <span>Show on map</span>
                <span class="material-symbols-outlined acc-icon">expand_more</span>
              </button>
              <div class="acc-content hidden">
                ${toggleRowHtml("toggle-stations", "Known charging stations", true)}
                ${toggleRowHtml("toggle-alloc", "Allocation blocks (Allocation tab)", false)}
                ${toggleRowHtml("toggle-rec", "Recommended new sites (Delhi)", false)}
                ${toggleRowHtml("toggle-trust", "Trust: hatch cells that are only indicative", false)}
                ${toggleRowHtml("toggle-tiles", "Street basemap (needs internet)", false)}
                <p class="basemap-note hidden" id="basemap-offline-note">Street basemap unavailable offline — showing grid only.</p>
              </div>
            </div>

            <div class="acc-item">
              <button class="acc-trigger" type="button" aria-expanded="false">
                <span>Plan a build</span>
                <span class="material-symbols-outlined acc-icon">expand_more</span>
              </button>
              <div class="acc-content hidden">
                <p class="plan-gated-note" id="plan-gated-note">Turn on “Recommended new sites (Delhi)” in Show on map to adjust the plan.</p>
                <div class="plan-controls is-disabled" id="plan-controls" style="display:flex;flex-direction:column;gap:12px;">
                  <div>
                    <div class="acc-subhead">Vehicle group</div>
                    <div class="seg-2" role="group" aria-label="Vehicle group">
                      <button class="seg-btn active" type="button" data-grp="light">2W / 3W</button>
                      <button class="seg-btn" type="button" data-grp="car">Cars</button>
                    </div>
                  </div>
                  <div>
                    <div class="plan-slider-head">
                      <label for="plan-int-slider">Charging use</label>
                      <span class="tabular-nums" id="plan-int-val">1× baseline</span>
                    </div>
                    <input class="plan-range" id="plan-int-slider" type="range" min="0" max="2" step="1" value="1" disabled>
                    <div class="plan-slider-ticks tabular-nums" id="plan-int-ticks">
                      <span>0.5×</span><span>1× baseline</span><span>2×</span>
                    </div>
                  </div>
                  <div>
                    <div class="plan-slider-head">
                      <label for="plan-bud-slider">New plug budget</label>
                      <span class="tabular-nums" id="plan-bud-val">middle</span>
                    </div>
                    <input class="plan-range" id="plan-bud-slider" type="range" min="0" max="2" step="1" value="1" disabled>
                    <div class="plan-slider-ticks">
                      <span>low</span><span>middle</span><span>high</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="map-panel-footer">
            <div class="result-strip">
              <span>Served now → Served after plan</span>
              <strong class="tabular-nums" id="plan-result-strip">${servedNow} → ${servedAfter}</strong>
            </div>
            <div class="export-row">
              <button class="export-btn" id="btn-export-csv" type="button" ${scenarios ? "" : "disabled"}>Export sites (CSV)</button>
              <button class="export-btn" id="btn-export-json" type="button" ${scenarios ? "" : "disabled"}>Export scenario (JSON)</button>
            </div>
          </div>
        </div>
      </section>

      <div class="map-zoom-bar" role="group" aria-label="Map zoom controls">
        <button class="map-zoom-btn" id="map-zoom-in" type="button" aria-label="Zoom in">+</button>
        <button class="map-zoom-btn" id="map-zoom-out" type="button" aria-label="Zoom out">−</button>
        <button class="map-zoom-btn" id="map-reset-view" type="button">reset view</button>
      </div>

      <div class="map-legend" aria-label="Map legend" style="flex-wrap:wrap;max-width:560px;gap:8px 14px;">
        <div>
          <div class="map-ramp-bar"></div>
          <div class="map-ramp-labels">
            <span>No suitable charger within reach</span>
            <span>Well served</span>
          </div>
        </div>
        <div class="map-legend-sep"></div>
        <div class="map-hatch-wrap">
          <div class="map-hatch-swatch"></div>
          <span>Indicative only</span>
        </div>
        <div class="map-legend-sep"></div>
        <div style="display:flex;align-items:center;gap:6px;white-space:nowrap;">
          <span style="width:7px;height:7px;border-radius:50%;background:#005145;display:inline-block;flex-shrink:0;"></span>
          <span>Known charging station</span>
        </div>
        <div id="legend-rec-item" style="display:none;align-items:center;gap:6px;white-space:nowrap;">
          <span style="width:11px;height:11px;border-radius:50%;background:#2B6CB0;border:1.5px solid #FFFFFF;display:inline-block;flex-shrink:0;"></span>
          <span>Recommended new site (size = plugs)</span>
        </div>
      </div>

      <div class="map-bottom-right">
        <div class="map-hint-chip">Drag to pan, scroll to zoom, hover for details.</div>
        <div class="map-attribution">© OpenStreetMap contributors</div>
      </div>
    </div>
  `;

  const wrap = document.getElementById("map-viewport");
  const cv = document.getElementById("map-canvas");
  const ctx = cv.getContext("2d");

  let W = wrap.clientWidth || 1000;
  let H = wrap.clientHeight || 800;
  let Z = 9.6;
  let cx = 0;
  let cy = 0;

  let curLay = "light";
  let curReg = "ncr";
  let curScen = "low";
  let showStations = true;
  let showAlloc = false;
  let showRec = false;
  let showTrust = false;
  let showTiles = false;
  let tileFailed = false;
  let curGrp = "light";
  let curIntIdx = 1;
  let curBudIdx = 1;
  let selectedCellIdx = -1;
  let selectedSiteIdx = -1;
  let rafDraw = 0;

  const KIND_LABEL = {
    metro: "metro station",
    mall: "mall",
    fuel: "fuel station",
    parking: "parking lot",
    grid: "grid cell centre",
  };

  function nearestRecSite(px, py) {
    if (!showRec) return null;
    const list = currentSites();
    let best = null;
    let bd = 12;
    for (let i = 0; i < list.length; i++) {
      const s = list[i];
      const [p, q] = toPx(s.lat, s.lon);
      const d = Math.hypot(p - px, q - py);
      if (d < bd) {
        bd = d;
        best = { site: s, idx: i };
      }
    }
    return best;
  }

  function siteDrawerHtml(x) {
    const k = KIND_LABEL[x.kind] || x.kind;
    return `
      <span class="basis-chip assumed">${k}</span>
      <h3 class="drawer-title">Why here?</h3>
      <div class="cell-kv-list tabular-nums">
        <div class="cell-kv-row">
          <span class="cell-kv-key">Plugs added</span>
          <span class="cell-kv-val">${x.plugs} plugs</span>
        </div>
        <div class="cell-kv-row">
          <span class="cell-kv-key">Design note</span>
          <span class="cell-kv-val" style="font-weight:500;">${x.design_note}</span>
        </div>
        <div class="cell-kv-row">
          <span class="cell-kv-key">Erlangs carried</span>
          <span class="cell-kv-val">${x.demand_erlang} Erlangs</span>
        </div>
        <div class="cell-kv-row">
          <span class="cell-kv-key">Share of demand served</span>
          <span class="cell-kv-val">${x.share_of_group_demand_pct}% of Delhi's group demand</span>
        </div>
        <div class="cell-kv-row">
          <span class="cell-kv-key">No known station today</span>
          <span class="cell-kv-val">${x.pct_demand_without_any_station}%</span>
        </div>
        <div class="cell-kv-row">
          <span class="cell-kv-key">Nearest known station</span>
          <span class="cell-kv-val">${x.nearest_known_station_km} km</span>
        </div>
        <div class="cell-kv-row">
          <span class="cell-kv-key">Grid check</span>
          <span class="cell-kv-val">${x.grid_load_kw} kW ≤ ${x.grid_limit_kw} kW transformer limit</span>
        </div>
      </div>
      <p class="fc-caption" style="margin-top:14px;">Candidate location, to be verified with landowner and DISCOM. INDICATIVE.</p>
    `;
  }

  const tooltip = document.getElementById("map-tooltip");
  const ttCell = document.getElementById("tt-cell");
  const ttAccess = document.getElementById("tt-access");
  const ttCai = document.getElementById("tt-cai");

  function scheduleDraw() {
    if (rafDraw) return;
    rafDraw = requestAnimationFrame(() => {
      rafDraw = 0;
      draw();
    });
  }

  function activeMetricGroup() {
    return curLay.includes("car") || curLay === "fast" ? "car" : "light";
  }

  function nearestCell(px, py) {
    const lon = ((px - W / 2) / S() + cx) * 360 - 180;
    const n = Math.PI - 2 * Math.PI * ((py - H / 2) / S() + cy);
    const lat = (180 / Math.PI) * Math.atan(Math.sinh(n));
    let bi = -1;
    let bd = Infinity;
    for (let i = 0; i < cells.lat.length; i++) {
      if (curReg !== "ncr" && cells.zone[i] !== 0) continue;
      const d = Math.abs(cells.lat[i] - lat) + Math.abs(cells.lon[i] - lon);
      if (d < bd) {
        bd = d;
        bi = i;
      }
    }
    return bd <= 0.012 ? bi : -1;
  }

  function nearestStationKm(lat, lon) {
    const ok =
      activeMetricGroup() === "car"
        ? ["dc_fast", "unknown"]
        : ["ac_slow", "swap", "unknown"];
    let best = Infinity;
    const cosLat = Math.cos((lat * Math.PI) / 180);
    for (let i = 0; i < stations.length; i++) {
      const s = stations[i];
      if (!ok.includes(s.cls)) continue;
      const d = Math.hypot((s.lon - lon) * 111.2 * cosLat, (s.lat - lat) * 111.2);
      if (d < best) best = d;
    }
    return Number.isFinite(best) ? best : null;
  }

  function cellMetrics(i) {
    const grp = activeMetricGroup();
    const accKey = `${grp === "car" ? "fast" : "light"}_${curScen}`;
    const caiKey = curLay.startsWith("caiwi_") ? `${grp}_wi` : `${grp}_${curScen}`;
    const accessVal = cells[accKey] ? cells[accKey][i] : null;
    const caiVal = cai.cells && cai.cells[caiKey] ? cai.cells[caiKey][i] : null;
    const zone = cells.zones[cells.zone[i]];
    let basis = "Scenario";
    if (curLay.startsWith("caiwi_")) basis = "Assumed";
    else if (zone === "Delhi" || zone === "Faridabad") basis = "Observed";
    return { zone, accessVal, caiVal, basis };
  }

  const tileCache = {};
  const offlineNote = document.getElementById("basemap-offline-note");

  function tile(z, x, y) {
    const k = `${z}/${x}/${y}`;
    if (tileCache[k]) return tileCache[k];
    const im = new Image();
    im.crossOrigin = "anonymous";
    im.onload = () => {
      if (showTiles) draw();
    };
    im.onerror = () => {
      tileFailed = true;
      if (showTiles && offlineNote) offlineNote.classList.remove("hidden");
    };
    im.src = `https://tile.openstreetmap.org/${k}.png`;
    return (tileCache[k] = im);
  }

  function currentRun() {
    if (!scenarios || !scenarios.groups || !scenarios.groups[curGrp]) return null;
    const g = scenarios.groups[curGrp];
    const intensities = scenarios.setup.intensities;
    const m = intensities[curIntIdx] ?? intensities[1] ?? 1.0;
    const b = g.budgets[curBudIdx] ?? g.budgets[1] ?? g.budgets[0];
    return { g, m, b, run: g.runs[`${m.toFixed(1)}_${b}`] || null };
  }

  function currentSites() {
    const cur = currentRun();
    return cur && cur.run && cur.run.sites ? cur.run.sites : [];
  }

  function downloadFile(name, text, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  const S = () => 256 * Math.pow(2, Z);
  const toPx = (lat, lon) => [(mx(lon) - cx) * S() + W / 2, (my(lat) - cy) * S() + H / 2];

  function layerArray() {
    if (curLay === "none") return null;
    if (curLay.startsWith("caiwi_")) return cai.cells[curLay.slice(6) + "_wi"];
    if (curLay.startsWith("cai_")) return cai.cells[curLay.slice(4) + "_" + curScen];
    return cells[curLay + "_" + curScen];
  }

  function fit() {
    const la = cells.lat;
    const lo = cells.lon;
    let minLa = Infinity, maxLa = -Infinity, minLo = Infinity, maxLo = -Infinity;
    for (let i = 0; i < la.length; i++) {
      if (curReg !== "ncr" && cells.zone[i] !== 0) continue;
      if (la[i] < minLa) minLa = la[i];
      if (la[i] > maxLa) maxLa = la[i];
      if (lo[i] < minLo) minLo = lo[i];
      if (lo[i] > maxLo) maxLo = lo[i];
    }
    cx = (mx(minLo) + mx(maxLo)) / 2;
    cy = (my(minLa) + my(maxLa)) / 2;
    Z = Math.min(
      Math.log2(W / ((mx(maxLo) - mx(minLo)) * 256)),
      Math.log2(H / ((my(minLa) - my(maxLa)) * 256))
    ) - 0.05;
  }

  function draw() {
    ctx.fillStyle = "#F7F4EE";
    ctx.fillRect(0, 0, W, H);

    if (showTiles) {
      const z = Math.max(1, Math.min(17, Math.round(Z)));
      const n = Math.pow(2, z);
      const k = S() / n;
      const x0 = Math.floor((cx - W / 2 / S()) * n);
      const x1 = Math.floor((cx + W / 2 / S()) * n);
      const y0 = Math.floor((cy - H / 2 / S()) * n);
      const y1 = Math.floor((cy + H / 2 / S()) * n);
      ctx.globalAlpha = 0.65;
      for (let x = x0; x <= x1; x++) {
        for (let y = y0; y <= y1; y++) {
          if (y < 0 || y >= n) continue;
          const im = tile(z, ((x % n) + n) % n, y);
          if (im.complete && im.naturalWidth) {
            ctx.drawImage(im, (x / n - cx) * S() + W / 2, (y / n - cy) * S() + H / 2, k + 0.5, k + 0.5);
          }
        }
      }
      ctx.globalAlpha = 1;
    }

    const arr = layerArray();
    if (arr) {
      const isCai = curLay.startsWith("cai");
      let mxv = 1;
      if (!isCai) {
        const pos = [];
        for (let i = 0; i < arr.length; i++) {
          if (arr[i] > 0 && (curReg === "ncr" || cells.zone[i] === 0)) pos.push(arr[i]);
        }
        pos.sort((a, b) => a - b);
        mxv = pos.length ? pos[Math.floor(pos.length * 0.9)] : 1;
      }

      const sz = Math.max(1, (0.00833 / 360) * S());
      const szh = sz / Math.cos((28.6 * Math.PI) / 180);

      ctx.globalAlpha = showTiles ? 0.72 : 0.88;
      for (let i = 0; i < arr.length; i++) {
        if (arr[i] < 0 || (curReg !== "ncr" && cells.zone[i] !== 0)) continue;
        const [p, q] = toPx(cells.lat[i], cells.lon[i]);
        if (p < -sz || q < -szh || p > W + sz || q > H + szh) continue;
        ctx.fillStyle = isCai ? caiColor(arr[i]) : accessColor(arr[i], mxv);
        ctx.fillRect(p - sz / 2, q - szh / 2, sz + 0.6, szh + 0.6);
      }
      ctx.globalAlpha = 1;

      if (showTrust && trust && trust.grade) {
        ctx.strokeStyle = "rgba(19, 30, 24, 0.45)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        for (let i = 0; i < arr.length; i++) {
          if (arr[i] < 0 || trust.grade[i] === 2 || (curReg !== "ncr" && cells.zone[i] !== 0)) continue;
          const [p, q] = toPx(cells.lat[i], cells.lon[i]);
          if (p < -sz || q < -szh || p > W + sz || q > H + szh) continue;
          ctx.moveTo(p - sz / 2, q + szh / 2);
          ctx.lineTo(p + sz / 2, q - szh / 2);
        }
        ctx.stroke();
      }
    }

    if (showStations) {
      ctx.fillStyle = "#005145";
      ctx.strokeStyle = "#FFFFFF";
      ctx.lineWidth = 0.9;
      for (let i = 0; i < stations.length; i++) {
        const s = stations[i];
        const [p, q] = toPx(s.lat, s.lon);
        if (p < -8 || q < -8 || p > W + 8 || q > H + 8) continue;
        ctx.beginPath();
        ctx.arc(p, q, 2.5 + Math.min(3.5, (s.points || 1) / 4), 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }
    }

    if (showAlloc && districts && districts.districts) {
      ctx.strokeStyle = "#4A6A8A";
      ctx.lineWidth = 1.1;
      ctx.fillStyle = "#1C1B18";
      ctx.font = "600 10px \"Source Sans 3\", sans-serif";
      districts.districts.forEach((d) => {
        ctx.beginPath();
        d.ring.forEach((pt, idx) => {
          const [x, y] = toPx(pt[0], pt[1]);
          if (idx === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.closePath();
        ctx.stroke();
        const mid = d.ring.reduce((a, pt) => [a[0] + pt[0] / d.ring.length, a[1] + pt[1] / d.ring.length], [0, 0]);
        const [mxp, myp] = toPx(mid[0], mid[1]);
        ctx.fillText(d.name, mxp - 26, myp);
      });
    }

    if (showAlloc && allocation && allocation.groups && allocation.groups.light) {
      const grp = allocation.groups.light;
      const cp = grp.checkpoints[Math.min(3, grp.checkpoints.length - 1)] || grp.checkpoints[0];
      ctx.font = "600 11px \"Source Sans 3\", sans-serif";
      cp.allocation.forEach((n, b) => {
        if (!n) return;
        const bl = grp.blocks[b];
        const [p, q] = toPx(bl.lat, bl.lon);
        const s = Math.max(12, Math.min(48, Math.sqrt(n) * 3.0));
        ctx.fillStyle = "rgba(183, 121, 31, 0.25)";
        ctx.strokeStyle = "#B7791F";
        ctx.lineWidth = 1.8;
        ctx.fillRect(p - s / 2, q - s / 2, s, s);
        ctx.strokeRect(p - s / 2, q - s / 2, s, s);
        ctx.fillStyle = "#1C1B18";
        ctx.textAlign = "center";
        ctx.fillText(String(n), p, q + 4);
        ctx.textAlign = "left";
      });
    }

    if (showRec) {
      currentSites().forEach((x, idx) => {
        const [p, q] = toPx(x.lat, x.lon);
        if (p < -12 || q < -12 || p > W + 12 || q > H + 12) return;
        const r = 3.5 + Math.min(6, (x.plugs || 1) * 0.8);
        ctx.beginPath();
        ctx.arc(p, q, r, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(59, 130, 246, 0.88)";
        ctx.fill();
        ctx.strokeStyle = idx === selectedSiteIdx ? "#0F6B5C" : "#FFFFFF";
        ctx.lineWidth = idx === selectedSiteIdx ? 2.5 : 1.5;
        ctx.stroke();
      });
    }

    if (selectedCellIdx >= 0 && selectedCellIdx < cells.lat.length) {
      const sz = Math.max(4, (0.00833 / 360) * S());
      const szh = sz / Math.cos((28.6 * Math.PI) / 180);
      const [p, q] = toPx(cells.lat[selectedCellIdx], cells.lon[selectedCellIdx]);
      ctx.strokeStyle = "#0F6B5C";
      ctx.lineWidth = 2.5;
      ctx.strokeRect(p - sz / 2, q - szh / 2, sz, szh);
    }
  }

  function resize() {
    W = wrap.clientWidth;
    H = wrap.clientHeight;
    cv.width = W;
    cv.height = H;
    draw();
  }

  fit();
  resize();

  // Control panel collapse
  const panelBody = document.getElementById("panel-body");
  const toggleIcon = document.getElementById("toggle-panel-icon");
  document.getElementById("toggle-panel-btn").addEventListener("click", () => {
    const hidden = panelBody.classList.toggle("hidden");
    toggleIcon.textContent = hidden ? "expand_more" : "expand_less";
  });

  // Single-open accordions
  const accItems = container.querySelectorAll(".acc-item");
  accItems.forEach((item) => {
    const trigger = item.querySelector(".acc-trigger");
    const content = item.querySelector(".acc-content");
    const icon = item.querySelector(".acc-icon");
    trigger.addEventListener("click", () => {
      const wasOpen = !content.classList.contains("hidden");
      accItems.forEach((other) => {
        other.querySelector(".acc-content").classList.add("hidden");
        other.querySelector(".acc-trigger").setAttribute("aria-expanded", "false");
        other.querySelector(".acc-icon").textContent = "expand_more";
      });
      if (!wasOpen) {
        content.classList.remove("hidden");
        trigger.setAttribute("aria-expanded", "true");
        icon.textContent = "expand_less";
      }
    });
  });

  // Wire "What to colour" radios
  const radios = container.querySelectorAll('input[name="colour_metric"]');
  radios.forEach((r) => {
    r.addEventListener("change", () => {
      curLay = r.value;
      radios.forEach((x) => x.closest(".radio-opt").classList.toggle("active", x === r));
      draw();
    });
  });

  // Wire Region segmented buttons
  const regBtns = container.querySelectorAll("[data-reg]");
  regBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      curReg = btn.dataset.reg;
      regBtns.forEach((b) => b.classList.toggle("active", b === btn));
      fit();
      draw();
    });
  });

  // Wire Scenario segmented buttons
  const scenBtns = container.querySelectorAll("[data-scen]");
  scenBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      curScen = btn.dataset.scen;
      scenBtns.forEach((b) => b.classList.toggle("active", b === btn));
      draw();
    });
  });

  // Wire "Show on map" toggles & Plan a build controls
  const planControls = document.getElementById("plan-controls");
  const planGatedNote = document.getElementById("plan-gated-note");
  const intSlider = document.getElementById("plan-int-slider");
  const budSlider = document.getElementById("plan-bud-slider");
  const intVal = document.getElementById("plan-int-val");
  const budVal = document.getElementById("plan-bud-val");
  const intTicks = document.getElementById("plan-int-ticks");
  const resultStrip = document.getElementById("plan-result-strip");
  const grpBtns = container.querySelectorAll("[data-grp]");
  const BUD_LABELS = ["low", "middle", "high"];

  if (scenarios && scenarios.setup && Array.isArray(scenarios.setup.intensities)) {
    const ints = scenarios.setup.intensities;
    intSlider.max = String(ints.length - 1);
    intTicks.innerHTML = ints
      .map((m) => `<span>${m === 1 ? "1× baseline" : `${m}×`}</span>`)
      .join("");
  }

  function updatePlanUI() {
    const enabled = showRec && Boolean(scenarios);
    planControls.classList.toggle("is-disabled", !enabled);
    planGatedNote.style.display = enabled ? "none" : "block";
    intSlider.disabled = !enabled;
    budSlider.disabled = !enabled;
    grpBtns.forEach((b) => (b.disabled = !enabled));

    const cur = currentRun();
    if (!cur || !cur.run) return;
    intVal.textContent = cur.m === 1 ? "1× baseline" : `${cur.m}×`;
    budVal.textContent = `${BUD_LABELS[curBudIdx] || cur.b} (${cur.b} plugs)`;
    resultStrip.textContent = `${fmtPct(cur.run.now, 0, true)} → ${fmtPct(cur.run.vantage, 0, true)}`;
  }

  grpBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      curGrp = btn.dataset.grp;
      grpBtns.forEach((b) => b.classList.toggle("active", b === btn));
      const g = scenarios && scenarios.groups && scenarios.groups[curGrp];
      if (g) {
        budSlider.max = String(g.budgets.length - 1);
        curBudIdx = Math.min(curBudIdx, g.budgets.length - 1);
        budSlider.value = String(curBudIdx);
      }
      updatePlanUI();
      draw();
    });
  });

  intSlider.addEventListener("input", () => {
    curIntIdx = Number(intSlider.value);
    updatePlanUI();
    draw();
  });

  budSlider.addEventListener("input", () => {
    curBudIdx = Number(budSlider.value);
    updatePlanUI();
    draw();
  });

  document.getElementById("btn-export-csv").addEventListener("click", () => {
    const cur = currentRun();
    if (!cur || !cur.run) return;
    const header = "lat,lon,plugs,site_type,demand_erlang,pct_demand_without_station,nearest_station_km,grid_load_kw\n";
    const body = cur.run.sites
      .map((x) =>
        [
          x.lat,
          x.lon,
          x.plugs,
          x.kind,
          x.demand_erlang,
          x.pct_demand_without_any_station,
          x.nearest_known_station_km,
          x.grid_load_kw,
        ].join(",")
      )
      .join("\n");
    downloadFile(`vantage_sites_${curGrp}_x${cur.m}_${cur.b}plugs.csv`, header + body, "text/csv");
  });

  document.getElementById("btn-export-json").addEventListener("click", () => {
    const cur = currentRun();
    if (!cur || !cur.run) return;
    const payload = {
      group: cur.g.label,
      charging_use_x: cur.m,
      budget_plugs: cur.b,
      note: scenarios.setup.note,
      result: cur.run,
    };
    downloadFile(
      `vantage_scenario_${curGrp}_x${cur.m}_${cur.b}plugs.json`,
      JSON.stringify(payload, null, 1),
      "application/json"
    );
  });

  document.getElementById("toggle-stations").addEventListener("change", (e) => {
    showStations = e.target.checked;
    draw();
  });
  document.getElementById("toggle-alloc").addEventListener("change", (e) => {
    showAlloc = e.target.checked;
    draw();
  });
  document.getElementById("toggle-rec").addEventListener("change", (e) => {
    showRec = e.target.checked;
    const legRec = document.getElementById("legend-rec-item");
    if (legRec) legRec.style.display = showRec ? "flex" : "none";
    updatePlanUI();
    draw();
  });
  document.getElementById("toggle-trust").addEventListener("change", (e) => {
    showTrust = e.target.checked;
    draw();
  });
  document.getElementById("toggle-tiles").addEventListener("change", (e) => {
    showTiles = e.target.checked;
    if (showTiles && (tileFailed || !navigator.onLine)) {
      offlineNote.classList.remove("hidden");
    } else if (!showTiles) {
      offlineNote.classList.add("hidden");
    }
    draw();
  });

  updatePlanUI();

  const onResize = () => {
    if (document.getElementById("map-viewport")) resize();
  };
  window.addEventListener("resize", onResize);

  let drag = null;
  let moved = false;
  cv.addEventListener("mousedown", (e) => {
    drag = [e.clientX, e.clientY, cx, cy];
    moved = false;
    cv.classList.add("dragging");
    tooltip.classList.add("hidden");
  });
  const onMouseUp = () => {
    drag = null;
    cv.classList.remove("dragging");
  };
  const onMouseMove = (e) => {
    const r = cv.getBoundingClientRect();
    const px = e.clientX - r.left;
    const py = e.clientY - r.top;
    if (drag) {
      if (Math.hypot(e.clientX - drag[0], e.clientY - drag[1]) > 3) moved = true;
      cx = drag[2] - (e.clientX - drag[0]) / S();
      cy = drag[3] - (e.clientY - drag[1]) / S();
      scheduleDraw();
      return;
    }
    if (e.target !== cv) {
      tooltip.classList.add("hidden");
      return;
    }
    const hs = nearestRecSite(px, py);
    if (hs) {
      const k = KIND_LABEL[hs.site.kind] || hs.site.kind;
      tooltip.innerHTML = `
        <div><strong>Recommended new site</strong></div>
        <div>Add <strong>${hs.site.plugs}</strong> charge points here</div>
        <div>Location type: <strong>${k}</strong></div>
        <div style="font-size:11px;margin-top:2px;">Click the dot for the “why here” card</div>
      `;
      tooltip.classList.remove("hidden");
      tooltip.style.left = `${Math.min(px + 14, W - 260)}px`;
      tooltip.style.top = `${Math.max(py - 88, 16)}px`;
      return;
    }
    if (curLay === "none") {
      tooltip.classList.add("hidden");
      return;
    }
    const bi = nearestCell(px, py);
    if (bi < 0) {
      tooltip.classList.add("hidden");
      return;
    }
    const { zone, accessVal, caiVal } = cellMetrics(bi);
    tooltip.innerHTML = `
      <div>Cell: <strong class="tabular-nums">${zone} · #${bi}</strong></div>
      <div>Access: <strong class="tabular-nums">${accessVal > 0 ? `${fmt(accessVal, 2)} pts/1,000 EVs` : "0"}</strong></div>
      <div>CAI today (before plan): <strong class="tabular-nums">${caiVal !== null ? fmt(caiVal, 2) : "–"}</strong></div>
      ${accessVal <= 0 ? `<div style="font-size:11px;margin-top:2px;">No suitable charger in our registry within reach (registry is a sample)</div>` : ""}
      ${showRec ? `<div style="font-size:11px;margin-top:2px;">Recommended sites are not counted here.</div>` : ""}
    `;
    tooltip.classList.remove("hidden");
    tooltip.style.left = `${Math.min(px + 14, W - 220)}px`;
    tooltip.style.top = `${Math.max(py - 72, 16)}px`;
  };
  cv.addEventListener("mouseleave", () => tooltip.classList.add("hidden"));
  cv.addEventListener("click", (e) => {
    if (moved || !openDrawer) return;
    const r = cv.getBoundingClientRect();
    const px = e.clientX - r.left;
    const py = e.clientY - r.top;
    const hs = nearestRecSite(px, py);
    if (hs) {
      selectedCellIdx = -1;
      selectedSiteIdx = hs.idx;
      draw();
      openDrawer(siteDrawerHtml(hs.site), () => {
        selectedSiteIdx = -1;
        draw();
      });
      return;
    }
    if (curLay === "none") return;
    const bi = nearestCell(px, py);
    if (bi < 0) return;
    selectedSiteIdx = -1;
    selectedCellIdx = bi;
    draw();
    const { zone, accessVal, caiVal, basis } = cellMetrics(bi);
    const distKm = nearestStationKm(cells.lat[bi], cells.lon[bi]);
    const chipCls = basis === "Observed" ? "observed" : basis === "Assumed" ? "assumed" : "scenario";
    openDrawer(
      `
        <h3 class="drawer-title" style="margin-top:0;">Selected cell</h3>
        <div class="cell-kv-list tabular-nums">
          <div class="cell-kv-row">
            <span class="cell-kv-key">Cell</span>
            <span class="cell-kv-val">${zone} · #${bi}</span>
          </div>
          <div class="cell-kv-row">
            <span class="cell-kv-key">Access</span>
            <span class="cell-kv-val">${accessVal > 0 ? `${fmt(accessVal, 2)} pts/1,000 EVs` : "0"}</span>
          </div>
          <div class="cell-kv-row">
            <span class="cell-kv-key">CAI today (before plan)</span>
            <span class="cell-kv-val">${caiVal !== null ? fmt(caiVal, 2) : "–"}</span>
          </div>
          <div class="cell-kv-row">
            <span class="cell-kv-key">Nearest known station</span>
            <span class="cell-kv-val">${distKm !== null ? `${fmt(distKm, 1)} km` : "–"}</span>
          </div>
          <div class="cell-kv-row">
            <span class="cell-kv-key">Basis</span>
            <span class="basis-chip ${chipCls}">${basis}</span>
          </div>
        </div>
        ${accessVal <= 0 ? `<p class="fc-caption" style="margin-top:10px;">No suitable charger in our registry within reach (registry is a sample)</p>` : ""}
        ${showRec ? `<p class="fc-caption" style="margin-top:6px;">Recommended sites are not counted here.</p>` : ""}
      `,
      () => {
        selectedCellIdx = -1;
        draw();
      }
    );
  });
  window.addEventListener("mouseup", onMouseUp);
  window.addEventListener("mousemove", onMouseMove);

  cv.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      Z = Math.max(7, Math.min(16, Z - Math.sign(e.deltaY) * 0.3));
      draw();
    },
    { passive: false }
  );

  document.getElementById("map-zoom-in").addEventListener("click", () => {
    Z = Math.min(16, Z + 0.5);
    draw();
  });
  document.getElementById("map-zoom-out").addEventListener("click", () => {
    Z = Math.max(7, Z - 0.5);
    draw();
  });
  document.getElementById("map-reset-view").addEventListener("click", () => {
    fit();
    draw();
  });

  return () => {
    if (rafDraw) cancelAnimationFrame(rafDraw);
    window.removeEventListener("resize", onResize);
    window.removeEventListener("mouseup", onMouseUp);
    window.removeEventListener("mousemove", onMouseMove);
  };
}
