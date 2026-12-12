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
  const [na, npData] = await Promise.all([
    get("national"),
    get("national_pop").catch(() => ({ states: [] })),
  ]);
  const np = {};
  (npData.states || []).forEach((x) => (np[x.state] = x));
  const L = na.completeness_ledger;
  const T = na.totals;

  const rows = (na.states || []).slice(0, 14).map((r) => ({
    state: r.state,
    pop: np[r.state] ? np[r.state].population : null,
    per100k: np[r.state] ? np[r.state].evs_per_100k : null,
    evs: r.evs,
    plugs: r.plugs_needed_today,
    stations: r.stations,
    points: r.points,
    fast: r.fast_points,
  }));

  let sortKey = "evs";
  let sortAsc = false;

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

        <div style="display:grid;grid-template-columns:5fr 7fr;gap:24px;align-items:start;">
          <div style="background:var(--bg-page);border:1px solid var(--border-warm);border-radius:var(--radius-md);padding:12px;">
            <canvas id="in-dots-cv" width="440" height="440" style="width:100%;height:auto;display:block;"></canvas>
            <div style="display:flex;gap:14px;margin-top:8px;font-size:12px;color:var(--ink-muted);">
              <span><span class="swatch" style="background:#0F6B5C;border-radius:50%;margin-right:6px;"></span>Slow / other</span>
              <span><span class="swatch" style="background:#C8452B;border-radius:50%;margin-right:6px;"></span>Fast DC</span>
            </div>
            <p class="fc-caption" style="margin-top:6px;">Real OpenChargeMap station dots. Sparse in most states because the open data is incomplete — not in the open data.</p>
          </div>

          <div class="table-wrap" style="margin-top:0;">
            <table class="fc-table ncr-table tabular-nums" id="in-st-table">
              <thead>
                <tr>
                  <th data-in-sort="state">State <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="pop">Pop (WorldPop) <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="per100k">EVs / 100k <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="evs">EVs (VAHAN) <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="plugs">Plugs needed <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="stations">Stations <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="points">Points <span class="sort-ind">↕</span></th>
                  <th class="num" data-in-sort="fast">Fast <span class="sort-ind">↕</span></th>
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
  ctx.fillStyle = "#F7F4EE";
  ctx.fillRect(0, 0, 440, 440);
  (na.dots || []).forEach(([la, lo, isFast]) => {
    const x = ((lo - 68) / (98 - 68)) * 440;
    const y = ((37.5 - la) / (37.5 - 6)) * 440;
    ctx.fillStyle = isFast ? "#C8452B" : "#0F6B5C";
    ctx.fillRect(x - 1.2, y - 1.2, 2.5, 2.5);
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
      <tr>
        <td style="font-weight:600;">${r.state}</td>
        <td class="num">${r.pop != null ? fmt(r.pop) : "–"}</td>
        <td class="num">${r.per100k != null ? fmt(r.per100k) : "–"}</td>
        <td class="num">${fmt(r.evs)}</td>
        <td class="num" style="font-weight:600;color:var(--accent);">${fmt(r.plugs)}</td>
        <td class="num">${fmt(r.stations)}</td>
        <td class="num">${fmt(r.points)}</td>
        <td class="num">${fmt(r.fast)}</td>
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
