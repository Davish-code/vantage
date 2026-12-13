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

async function renderIndiaWide(panel) {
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

  // Compute each state's PM E-DRIVE share (%) from allocation.rows (Rule A total)
  const allocRows = (na.allocation && na.allocation.rows) || [];
  const rowTotalA = (r) =>
    (r["A e-2W/3W"] || 0) + (r["A e-4W fast"] || 0) + (r["A e-bus"] || 0);
  const grandTotalA = allocRows.reduce((s, r) => s + rowTotalA(r), 0) || 1;
  const allocByState = {};
  allocRows.forEach((r) => {
    const plugs = rowTotalA(r);
    allocByState[r.state] = {
      plugs,
      sharePct: (plugs / grandTotalA) * 100,
    };
  });

  const rows = (na.states || []).map((r) => {
    const p = np[r.state];
    const al = allocByState[r.state];
    return {
      state: r.state,
      pop: p ? p.population : null,
      per100k: p ? p.evs_per_100k : null,
      evs: r.evs,
      plugs: r.plugs_needed_today,
      stations: r.stations,
      points: r.points,
      fast: r.fast_points,
      pmShare: al ? al.sharePct : null,
      pmPlugs: al ? al.plugs : 0,
    };
  });
  const byState = {};
  rows.forEach((r) => (byState[r.state] = r));

  let sortKey = "evs";
  let sortAsc = false;
  let layerMode = "all"; // "all" | "fast" | "res6" | "res7"
  let fillMode = "per100k"; // "per100k" | "evs" | "none"
  let hoveredState = null;

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">India-wide layer: stations, states and the PM E-DRIVE budget</h2>
            <p class="wb-card-sub"><b>${fmt(T.stations)}</b> stations from OpenChargeMap placed in <b>${T.districts_with_a_station}</b> of ${T.districts_total} districts and ${T.states_total} states/UTs. Completeness check: in Delhi this open dataset holds ${L.ocm_delhi_stations} stations vs about 1,919 official (${L.ocm_share_of_official_delhi_pct}%).</p>
          </div>
          <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Lower bound</span>
        </div>
        <p class="fc-caption" style="margin:0 0 18px;">${L.reading}</p>

        <div style="display:grid;grid-template-columns:minmax(0,4.5fr) minmax(0,7.5fr);gap:18px;align-items:start;">
          <div style="background:var(--bg-page);border:1px solid var(--border-warm);border-radius:var(--radius-md);padding:12px;">
            <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px;align-items:center;justify-content:space-between;">
              <div class="seg-2" style="width:auto;display:inline-flex;" role="group" aria-label="Map overlay">
                <button class="seg-btn active" type="button" data-in-layer="all" style="padding:4px 8px;font-size:11px;">All stations</button>
                <button class="seg-btn" type="button" data-in-layer="fast" style="padding:4px 8px;font-size:11px;">Fast only</button>
                <button class="seg-btn" type="button" data-in-layer="res6" style="padding:4px 8px;font-size:11px;">Hex res 6</button>
                <button class="seg-btn" type="button" data-in-layer="res7" style="padding:4px 8px;font-size:11px;">Hex res 7</button>
              </div>
              <select id="in-fill-sel" aria-label="State shading" style="font-size:11px;padding:4px 6px;border:1px solid var(--border-warm);border-radius:6px;background:var(--bg-card);color:var(--ink);">
                <option value="per100k">Shade: EVs / 100k</option>
                <option value="evs">Shade: Total EVs</option>
                <option value="none">Shade: Outlines only</option>
              </select>
            </div>
            <div style="position:relative;">
              <canvas id="in-dots-cv" width="460" height="490" style="width:100%;height:auto;display:block;border-radius:8px;cursor:crosshair;"></canvas>
              <div id="in-map-tip" style="display:none;position:absolute;pointer-events:none;background:#1A1F1D;color:#FFFFFF;font-size:12px;line-height:17px;padding:7px 10px;border-radius:6px;box-shadow:0 4px 12px rgba(0,0,0,0.18);max-width:230px;z-index:5;"></div>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:12px;margin-top:8px;font-size:12px;color:var(--ink-muted);" id="in-legend"></div>
            <p class="fc-caption" style="margin-top:6px;">Real state outlines (DataMeet Census 2011), OpenChargeMap station dots, and H3 hexagons. Sparse in most states because the open data is incomplete — not in the open data.</p>
          </div>

          <div class="table-wrap" style="margin-top:0;max-height:580px;overflow-y:auto;">
            <table class="fc-table ncr-table tabular-nums" id="in-st-table" style="font-size:12px;">
              <thead>
                <tr>
                  <th data-in-sort="state" style="padding:8px 6px 8px 0;font-size:10.5px;">State <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="pop" style="padding:8px 6px;font-size:10.5px;">Pop <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="per100k" style="padding:8px 6px;font-size:10.5px;">EVs/100k <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="evs" style="padding:8px 6px;font-size:10.5px;">EVs <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="plugs" style="padding:8px 6px;font-size:10.5px;">Plugs<br>needed <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="stations" style="padding:8px 6px;font-size:10.5px;">Stns <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="points" style="padding:8px 6px;font-size:10.5px;">Pts <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="fast" style="padding:8px 6px;font-size:10.5px;">Fast <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="pmShare" style="padding:8px 0 8px 6px;font-size:10.5px;">PM E-DRIVE <span class="sort-ind">↕</span><br><span style="font-size:9.5px;font-weight:400;text-transform:none;">(computed)</span></th>
                </tr>
              </thead>
              <tbody id="in-st-tbody"></tbody>
            </table>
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
  const proj = (lat, lon) => [
    ((lon - MIN_LON) / (MAX_LON - MIN_LON)) * W,
    ((MAX_LAT - lat) / (MAX_LAT - MIN_LAT)) * H,
  ];
  const shapes = shapesData.states || [];
  const maxEvs = Math.max(...rows.map((r) => r.evs || 0), 1);
  const maxPer100k = Math.max(...rows.map((r) => r.per100k || 0), 1);

  function shadeColor(name) {
    if (fillMode === "none") return "#FFFFFF";
    const r = byState[name];
    if (!r) return "#EFEAE0";
    const raw = fillMode === "evs" ? (r.evs || 0) / maxEvs : (r.per100k || 0) / maxPer100k;
    const t = Math.pow(Math.max(0, Math.min(1, raw)), 0.55);
    const lerp = (a, b) => Math.round(a + (b - a) * t);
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

  function hitState(lon, lat) {
    for (const s of shapes) {
      for (const ring of s.rings || []) {
        if (pointInRing(lon, lat, ring)) return s.state;
      }
    }
    return null;
  }

  function drawLegend() {
    if (layerMode === "res6" || layerMode === "res7") {
      legend.innerHTML = `
        <span><span class="swatch" style="background:#9ED0C1;margin-right:5px;"></span>1 station</span>
        <span><span class="swatch" style="background:#0F6B5C;margin-right:5px;"></span>Many stations (H3 ${layerMode})</span>
      `;
    } else if (layerMode === "fast") {
      legend.innerHTML = `
        <span><span class="swatch" style="background:#C8452B;border-radius:50%;margin-right:5px;"></span>Fast DC station (open data)</span>
      `;
    } else {
      legend.innerHTML = `
        <span><span class="swatch" style="background:#0F6B5C;border-radius:50%;margin-right:5px;"></span>Slow / other</span>
        <span><span class="swatch" style="background:#C8452B;border-radius:50%;margin-right:5px;"></span>Fast DC</span>
      `;
    }
  }

  function drawMap() {
    ctx.fillStyle = "#F0F5F2";
    ctx.fillRect(0, 0, W, H);

    // State boundary polygons ([lon, lat])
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
      ctx.fillStyle = shadeColor(s.state);
      ctx.fill();
      ctx.strokeStyle = s.state === hoveredState ? "#0F6B5C" : "#C9C2B5";
      ctx.lineWidth = s.state === hoveredState ? 1.8 : 0.7;
      ctx.stroke();
    });

    // Optional H3 hex layer ([lat, lon] x 6)
    if (layerMode === "res6" || layerMode === "res7") {
      const cells = hexGeo[layerMode] || [];
      const maxStn = Math.max(...cells.map((c) => c.stations || 0), 1);
      cells.forEach((c) => {
        if (!c.b || !c.b.length) return;
        const t = Math.pow(Math.min(1, (c.stations || 0) / maxStn), 0.45);
        const lerp = (a, b) => Math.round(a + (b - a) * t);
        ctx.beginPath();
        c.b.forEach(([lat, lon], i) => {
          const [x, y] = proj(lat, lon);
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.closePath();
        ctx.fillStyle = `rgba(${lerp(140, 15)}, ${lerp(205, 107)}, ${lerp(185, 92)}, 0.85)`;
        ctx.fill();
        ctx.strokeStyle = "rgba(15, 107, 92, 0.35)";
        ctx.lineWidth = 0.5;
        ctx.stroke();
      });
    } else {
      // OpenChargeMap station dots ([lat, lon, is_fast])
      (na.dots || []).forEach(([la, lo, isFast]) => {
        if (layerMode === "fast" && !isFast) return;
        const [x, y] = proj(la, lo);
        ctx.fillStyle = isFast ? "#C8452B" : "#0F6B5C";
        ctx.beginPath();
        ctx.arc(x, y, isFast ? 2.4 : 1.7, 0, Math.PI * 2);
        ctx.fill();
      });
    }
    drawLegend();
  }

  cv.addEventListener("mousemove", (e) => {
    const rect = cv.getBoundingClientRect();
    const px = ((e.clientX - rect.left) / rect.width) * W;
    const py = ((e.clientY - rect.top) / rect.height) * H;
    const lon = MIN_LON + (px / W) * (MAX_LON - MIN_LON);
    const lat = MAX_LAT - (py / H) * (MAX_LAT - MIN_LAT);
    const st = hitState(lon, lat);
    if (st !== hoveredState) {
      hoveredState = st;
      drawMap();
    }
    if (!st) {
      tip.style.display = "none";
      return;
    }
    const r = byState[st];
    tip.innerHTML = r
      ? `<b>${r.state}</b><br>EVs: ${fmt(r.evs)} (${r.per100k != null ? fmt(r.per100k) : "–"}/100k)<br>Open data: ${fmt(r.stations)} stations · ${fmt(r.points)} pts (${fmt(r.fast)} fast)<br>PM E-DRIVE share: ${r.pmShare != null ? r.pmShare.toFixed(1) + "%" : "–"} (computed)`
      : `<b>${st}</b><br>No matched row`;
    tip.style.display = "block";
    tip.style.left = Math.min(e.clientX - rect.left + 12, rect.width - 230) + "px";
    tip.style.top = Math.max(e.clientY - rect.top - 10, 8) + "px";
  });
  cv.addEventListener("mouseleave", () => {
    hoveredState = null;
    tip.style.display = "none";
    drawMap();
  });

  panel.querySelectorAll("[data-in-layer]").forEach((btn) =>
    btn.addEventListener("click", () => {
      layerMode = btn.dataset.inLayer;
      panel.querySelectorAll("[data-in-layer]").forEach((b) => b.classList.toggle("active", b === btn));
      drawMap();
    })
  );
  const fillSel = document.getElementById("in-fill-sel");
  fillSel.addEventListener("change", () => {
    fillMode = fillSel.value;
    drawMap();
  });
  drawMap();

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
      <tr>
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

export async function renderAllocation(container, subTab = "planner") {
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
    await renderIndiaWide(panel);
  } else if (active === "split") {
    await renderSplit(panel);
  } else if (active === "census") {
    await renderCensus(panel);
  }
}
