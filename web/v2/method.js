import { get, fmt } from "./data.js";

const TABS = [
  ["how", "How it works"],
  ["data", "Data and checks"],
  ["assumptions", "Assumptions"],
];

async function renderHowItWorks(panel) {
  const [summary, poi] = await Promise.all([get("summary"), get("poi")]);
  const bt = summary.forecast.backtest_one_step_ahead_MAPE_pct;
  const placesStr = Object.entries(poi.places_used || {})
    .map(([k, v]) => `${fmt(v)} ${k}`)
    .join(", ");

  const steps = [
    ["UNIFY", "Merges OpenStreetMap, OpenChargeMap and the official NDMC list into one registry (records closer than 30 m are one station; tested on 200 hand-labelled pairs), each field with its own completeness."],
    ["CAI", "Charging Adequacy Index = plugs a cell can reach per Erlang of peak demand ÷ A*, the plugs per Erlang that keep the average wait ≤ 15 min. CAI < 1 means underserved."],
    ["ALIGN", `Spreads Delhi's ${fmt(summary.adequacy_delhi.ev_total)} active EVs (VAHAN) over 1 km WorldPop cells, weighted by residents and by places that attract trips (weight 0.30, assumed), then scores charger access (E2SFCA) separately for 2W/3W and cars.`],
    ["ESTIMATE", "Queue model (Erlang C with an Allen–Cunneen correction, ≤15 min wait); monthly forecast by vehicle class to 2030 with low/base/high scenarios and a backtest; bus and goods depots sized separately."],
    ["RECOMMEND", "Integer program picks where to add plugs under a budget, a per-site plug limit from transformer headroom (synthetic, flagged) and the queue model; compared with four simple rules and with ablations."],
    ["TRUST", "Every cell is decision-grade or indicative; stress tests, hold-out check and a source-to-output trace are in Data and checks."],
    ["DECIDE", "This app, plus a PostGIS-backed API."],
  ];

  const limits = [
    `${fmt(summary.n_stations)} stations in our registry vs about 1,919 officially (a sample). Known stations are scaled ×12.67 as a what-if, so every "served" and "underserved" number is INDICATIVE.`,
    "Gurugram, Noida, Ghaziabad EV counts are scenarios, not measurements.",
    "Charging behaviour (sessions per EV per day, session length, peak share, home-charging access, weight of places) are assumptions with sensitivity ranges.",
    "Candidate sites are real OSM places (metro, mall, fuel, parking) but ownership, space and grid capacity are not verified; transformer headroom is a synthetic random draw.",
    "The hold-out check could not confirm the under-served flags (real stations cluster), so only the decision-grade cells should drive decisions.",
    "Model runs on 1 km cells (H3 hexagons are a re-packaging only). Road distance uses circuity 1.3; measured on the real road network it is 1.26.",
  ];

  const poiRows = ["light", "car"]
    .flatMap((g) =>
      (poi.groups[g] || []).map(
        (x) => `
      <tr>
        <td style="font-weight:600;">${g === "light" ? "2W/3W" : "Cars"}, places weight ${x.w}</td>
        <td class="num">${(Math.round(x.peak_demand_served_today * 1000) / 10).toFixed(1)}%</td>
        <td class="num">${(Math.round(x.demand_in_top5pct_cells * 1000) / 10).toFixed(1)}%</td>
      </tr>
    `
      )
    )
    .join("");

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-7">
        <div class="wb-card-head">
          <h2 class="wb-card-title">How VANTAGE works</h2>
        </div>
        <div style="display:flex;flex-direction:column;gap:12px;">
          ${steps
            .map(
              ([k, desc]) => `
            <div style="display:flex;gap:12px;align-items:flex-start;padding:10px 12px;background:var(--bg-page);border:1px solid var(--border-warm);border-radius:var(--radius-sm);">
              <span class="basis-chip observed" style="flex-shrink:0;">${k}</span>
              <span style="font-size:13px;line-height:19px;color:var(--ink);">${desc}</span>
            </div>
          `
            )
            .join("")}
        </div>
      </section>

      <section class="wb-card wb-col-5" style="display:flex;flex-direction:column;justify-content:space-between;gap:16px;">
        <div>
          <div class="wb-card-head">
            <h2 class="wb-card-title">Honest limits (please read)</h2>
          </div>
          <ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:8px;font-size:13px;line-height:19px;color:var(--ink-muted);">
            ${limits.map((l) => `<li>${l}</li>`).join("")}
          </ul>
        </div>

        <div class="wb-readout-box">
          <div style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;color:var(--ink-muted);">Charging Adequacy Index</div>
          <div style="margin-top:4px;font-family:var(--font-serif);font-size:18px;font-weight:500;color:var(--ink);">CAI<sub>i</sub> = A<sub>i</sub> / A*</div>
          <p class="fc-caption" style="margin-top:4px;">Plugs per Erlang reachable within a 10-minute trip divided by A* (≤ 15 min wait). CAI &lt; 1 = underserved.</p>
        </div>
      </section>

      <section class="wb-card wb-col-7">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Demand follows people and places</h2>
            <p class="wb-card-sub">Places used (OpenStreetMap, ODbL): ${placesStr}. Demand per cell = (1−w) × residents + w × places (model uses w = 0.30, assumed).</p>
          </div>
          <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Assumed</span>
        </div>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>Group &amp; places weight</th>
                <th class="num">Peak demand served today</th>
                <th class="num">Demand in busiest 5% of cells</th>
              </tr>
            </thead>
            <tbody>${poiRows}</tbody>
          </table>
        </div>
      </section>

      <section class="wb-card wb-col-5">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Earlier yearly-model backtest</h2>
            <p class="wb-card-sub">Superseded: the monthly forecast on Forecast 2030 is the one used.</p>
          </div>
        </div>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>Model</th>
                <th class="num">Error % (MAPE)</th>
              </tr>
            </thead>
            <tbody>
              ${Object.entries(bt)
                .sort((a, b) => a[1].mape_pct - b[1].mape_pct)
                .map(
                  ([k, v]) => `
                <tr>
                  <td style="font-weight:600;">${k}${k === "linear" ? " (chosen)" : ""}</td>
                  <td class="num">${v.mape_pct}%</td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  `;
}

async function renderDataAndChecks(panel) {
  const [rq, me, tr, ho, vc, lc] = await Promise.all([
    get("registry_quality").catch(() => null),
    get("matcher_eval").catch(() => null),
    get("trust").catch(() => null),
    get("holdout").catch(() => null),
    get("viirs_check").catch(() => null),
    get("landcover_check").catch(() => null),
  ]);

  const sources = [
    ["OpenStreetMap (ODbL)", "Chargers, candidate sites, places, districts, road network"],
    ["OpenChargeMap (CC BY 4.0)", "Public charger registry (Delhi-NCR and India-wide)"],
    ["NDMC published station list", "Official municipal station list"],
    ["VAHAN dashboard (MoRTH)", "Active vehicles and monthly registrations"],
    ["WorldPop 1 km population (CC BY 4.0)", "Gridded population baseline"],
    ["CEA report EVCSPCI_13008 (June 2026)", "Plausibility check only"],
    ["Official Delhi EV portal totals", "1,919 stations benchmark only"],
    ["Synthetic (seed 7)", "Transformer headroom per site (A-GRID-1)"],
  ];

  const trustHtml = tr
    ? `
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Trust layer: how far to believe each part of the map</h2>
            <p class="wb-card-sub"><b>${tr.share_delhi_pop_decision_grade_pct}%</b> of Delhi residents live in <b>decision-grade</b> cells; everywhere else is <b>indicative</b>, and the NCR extension is low confidence.</p>
          </div>
          <span class="basis-chip observed">Trust grades</span>
        </div>
        <p class="fc-caption" style="margin:0 0 14px;">Decision-grade means: a known station within 6 km, at least 500 residents, and the verdict (CAI &lt; 1 or not) does not change in any of 9 stress cases (${tr.test}).</p>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>District</th>
                <th class="num">Residents</th>
                <th class="num">Known stations</th>
                <th class="num">2W/3W under-served</th>
                <th class="num">Cars under-served</th>
                <th class="num">Decision-grade</th>
              </tr>
            </thead>
            <tbody>
              ${Object.entries(tr.districts || {})
                .map(
                  ([n, r]) => `
                <tr>
                  <td style="font-weight:600;">${n}</td>
                  <td class="num">${fmt(r.pop)}</td>
                  <td class="num">${r.stations_known}</td>
                  <td class="num">${r.light_pct_pop_cai_lt1}%</td>
                  <td class="num">${r.car_pct_pop_cai_lt1}%</td>
                  <td class="num" style="font-weight:600;color:var(--accent);">${r.pct_pop_decision_grade}%</td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </section>
    `
    : "";

  const holdoutHtml = ho
    ? `
      <section class="wb-card wb-col-6" style="grid-column:span 6;">
        <div class="wb-card-head">
          <h2 class="wb-card-title">Hold-out check of the adequacy index</h2>
          <span class="fc-assumed-chip"><span class="fc-assumed-dot"></span>Not confirmed</span>
        </div>
        <p class="wb-card-sub" style="margin-top:0;">Hid ${ho.hide_share * 100}% of ${ho.n_known_stations} known Delhi stations across ${ho.splits} random splits. Hidden stations sat in under-served cells ${ho.groups.light.hidden_in_underserved_pct}% (light) and ${ho.groups.car.hidden_in_underserved_pct}% (car) of the time, vs ${ho.groups.light.population_in_underserved_pct}% and ${ho.groups.car.population_in_underserved_pct}% for population (enrichment ${ho.groups.light.enrichment} and ${ho.groups.car.enrichment}).</p>
        <p class="fc-caption" style="margin-top:10px;color:var(--ink);"><b>Result:</b> CAI back-test is <b>not confirmed</b> (${ho.reading})</p>
      </section>
    `
    : "";

  const envHtml =
    vc || lc
      ? `
      <section class="wb-card wb-col-6" style="grid-column:span 6;">
        <div class="wb-card-head">
          <h2 class="wb-card-title">Night lights and land cover (Delhi-NCR, 1 km squares)</h2>
        </div>
        ${vc ? `<p class="wb-card-sub" style="margin-top:0;"><b>Night lights (VIIRS ${vc.file}):</b> light follows people (correlation ${vc.correlation_log_light_vs_log_pop}); ${vc.pop_in_dark_squares_pct}% of NCR residents live in squares with almost no measured light. Used as 30% of commercial pull (A-VIIRS-1).</p>` : ""}
        ${lc ? `<p class="wb-card-sub" style="margin-top:10px;"><b>Land cover (ESA WorldCover 10 m):</b> on average ${(lc.mean_builtup_share * 100).toFixed(1)}% of a square is built-up; ${lc.pop_in_lowbuiltup_pct}% of NCR residents live in squares with under 5% built-up land.</p>` : ""}
      </section>
    `
      : "";

  const regHtml = rq
    ? `
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Registry: what we hold and how complete it is</h2>
            <p class="wb-card-sub"><b>${fmt(rq.raw_records_before_merge)}</b> raw records (${Object.entries(rq.raw_by_source || {}).map(([k, v]) => `${k.toUpperCase()} ${v}`).join(", ")}) became <b>${fmt(rq.registry_stations)}</b> stations after merging records closer than 30 m (${rq.merged_away} merged away; ${rq.multi_source_stations} confirmed by two sources).</p>
          </div>
        </div>
        <div class="fc-split-2">
          <div>
            <h3 class="fc-sub-title">How complete is each field?</h3>
            <table class="fc-table ncr-table tabular-nums">
              <thead><tr><th>Field</th><th class="num">Known</th></tr></thead>
              <tbody>
                ${Object.entries(rq.field_completeness_pct || {})
                  .map(
                    ([k, v]) =>
                      `<tr><td style="font-weight:600;">${k}</td><td class="num" style="color:${v >= 90 ? "var(--accent)" : "var(--ink)"};font-weight:600;">${v}%</td></tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
          <div>
            <h3 class="fc-sub-title">Charging power (kW ledger)</h3>
            <table class="fc-table ncr-table tabular-nums">
              <thead><tr><th>Type</th><th class="num">Stations</th><th class="num">Plugs</th><th class="num">kW (data)</th><th class="num">kW (assumed)</th></tr></thead>
              <tbody>
                ${["ac_slow", "dc_fast", "swap", "unknown"]
                  .map((k) => {
                    const L = rq.kw_ledger[k];
                    const nm = { ac_slow: "Slow AC", dc_fast: "Fast DC", swap: "Battery swap", unknown: "Unknown" }[k];
                    return `<tr><td style="font-weight:600;">${nm}</td><td class="num">${L.stations}</td><td class="num">${L.points}</td><td class="num">${fmt(L.installed_kw_from_data)}</td><td class="num">${fmt(L.installed_kw_assumed)}</td></tr>`;
                  })
                  .join("")}
                <tr style="background:var(--bg-page);font-weight:600;">
                  <td>All</td><td class="num">${rq.kw_ledger.all.stations}</td><td class="num">${rq.kw_ledger.all.points}</td><td class="num">${fmt(rq.kw_ledger.all.installed_kw_from_data)}</td><td class="num">${fmt(rq.kw_ledger.all.installed_kw_assumed)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        ${me ? `<p class="fc-caption" style="margin-top:12px;"><b>Merge rule check:</b> ${me.matcher_rule} — precision ${Math.round(me.at_50m.precision * 100)}%, recall ${Math.round(me.at_50m.recall * 100)}%, F1 ${Math.round(me.at_50m.f1 * 100)}% (${me.usable_pairs} of ${me.labelled_pairs} pairs).</p>` : ""}
      </section>
    `
    : "";

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <h2 class="wb-card-title">Data sources</h2>
        </div>
        <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;">
          ${sources
            .map(
              ([s, d]) => `
            <div style="padding:10px 12px;background:var(--bg-page);border:1px solid var(--border-warm);border-radius:var(--radius-sm);">
              <div style="font-size:13px;font-weight:600;color:var(--ink);">${s}</div>
              <div style="font-size:12px;color:var(--ink-muted);margin-top:2px;">${d}</div>
            </div>
          `
            )
            .join("")}
        </div>
      </section>
      ${trustHtml}
      ${holdoutHtml}
      ${envHtml}
      ${regHtml}
    </div>
  `;
}

async function renderAssumptions(panel) {
  const [asm, sens] = await Promise.all([
    get("assumptions"),
    get("sensitivity").catch(() => null),
  ]);

  const classify = (r) => {
    const s = `${r.source || ""} ${r.deviation || ""}`.toLowerCase();
    if (s.includes("synthetic")) return "Synthetic";
    if (s.includes("measured") || s.includes("checked")) return "Measured";
    return "Assumed";
  };

  const rows = (asm.registry || []).map((r) => ({ ...r, kind: classify(r) }));
  let filter = "ALL";
  let sensGrp = "light";

  const cea = asm.cea_check;
  const ceaHtml = cea
    ? `
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Plausibility check against CEA (measured Delhi public-charging electricity, June 2026)</h2>
            <p class="wb-card-sub">${cea.note}</p>
          </div>
          <span class="basis-chip observed">Measured anchor</span>
        </div>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>Reading of the demand prior</th>
                <th class="num">Model energy, MWh/day</th>
                <th class="num">vs CEA ${fmt(cea.cea_light_duty_public_mwh_per_day)} MWh/day</th>
              </tr>
            </thead>
            <tbody>
              ${Object.entries(cea.readings || {})
                .map(([k, v]) => {
                  const ok = Math.abs(v.vs_cea_pct) <= 30;
                  return `
                    <tr>
                      <td style="font-weight:600;">${k}</td>
                      <td class="num">${fmt(v.mwh_per_day)}</td>
                      <td class="num" style="font-weight:600;color:${ok ? "var(--accent)" : "var(--ink)"};">${v.vs_cea_pct > 0 ? "+" : ""}${v.vs_cea_pct}%</td>
                    </tr>
                  `;
                })
                .join("")}
            </tbody>
          </table>
        </div>
      </section>
    `
    : "";

  const sensHtml = sens
    ? `
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Sensitivity: change one assumption at a time</h2>
            <p class="wb-card-sub">Share of peak demand served after +300 light plugs / +90 car plugs by VANTAGE vs best simple rule (B4).</p>
          </div>
          <div class="seg-2" style="width:150px;" role="group" aria-label="Sensitivity vehicle group">
            <button class="seg-btn active" type="button" data-sn-grp="light">2W/3W</button>
            <button class="seg-btn" type="button" data-sn-grp="car">Cars</button>
          </div>
        </div>
        <div id="sn-tornado" style="display:flex;flex-direction:column;gap:10px;"></div>
        <p class="fc-caption" id="sn-note" style="margin-top:12px;"></p>
      </section>
    `
    : "";

  panel.innerHTML = `
    <div class="wb-bento">
      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <div>
            <h2 class="wb-card-title">Assumptions, ranges and how much they matter</h2>
            <p class="wb-card-sub">Every number is from the Round 1 report, a measurement, or an assumption with a range. Transformer headroom is synthetic.</p>
          </div>
          <div class="fc-chip-group" role="group" aria-label="Filter assumptions">
            <button class="fc-cls-chip active" type="button" data-as-flt="ALL">All</button>
            <button class="fc-cls-chip" type="button" data-as-flt="Assumed">Assumed</button>
            <button class="fc-cls-chip" type="button" data-as-flt="Measured">Measured</button>
            <button class="fc-cls-chip" type="button" data-as-flt="Synthetic">Synthetic</button>
          </div>
        </div>
        <div class="table-wrap" style="margin-top:0;">
          <table class="fc-table ncr-table tabular-nums">
            <thead>
              <tr>
                <th>Assumption</th>
                <th class="num">Value</th>
                <th class="num">Range tested</th>
                <th>Kind</th>
                <th>Source</th>
                <th>Difference from Round 1</th>
              </tr>
            </thead>
            <tbody id="as-tbody"></tbody>
          </table>
        </div>
      </section>

      ${sensHtml}
      ${ceaHtml}

      <section class="wb-card wb-col-12">
        <div class="wb-card-head">
          <h2 class="wb-card-title">Where we differ from the Round 1 report (DEV-)</h2>
        </div>
        <div style="display:flex;flex-direction:column;gap:10px;">
          ${(asm.deviations || [])
            .map(
              (d) => `
            <div style="padding:10px 12px;background:var(--bg-page);border:1px solid var(--border-warm);border-radius:var(--radius-sm);font-size:13px;line-height:19px;">
              <b>${d.id}</b> ${d.what}. <span style="color:var(--ink-muted);"><i>Why:</i> ${d.why}. <i>Tested:</i> ${d.tested}.</span>
            </div>
          `
            )
            .join("")}
        </div>
      </section>
    </div>
  `;

  const tbody = document.getElementById("as-tbody");
  function renderRows() {
    const filtered = rows.filter((r) => filter === "ALL" || r.kind === filter);
    tbody.innerHTML = filtered
      .map((r) => {
        const cls =
          r.kind === "Measured" ? "observed" : r.kind === "Synthetic" ? "assumed" : "scenario";
        return `
          <tr>
            <td style="font-weight:600;">${r.name}</td>
            <td class="num" style="font-weight:600;">${r.value}</td>
            <td class="num">${r.low} – ${r.high}</td>
            <td><span class="basis-chip ${cls}">${r.kind}</span></td>
            <td>${r.source}</td>
            <td style="color:var(--ink-muted);">${r.deviation}</td>
          </tr>
        `;
      })
      .join("");
  }

  panel.querySelectorAll("[data-as-flt]").forEach((btn) =>
    btn.addEventListener("click", () => {
      filter = btn.dataset.asFlt;
      panel.querySelectorAll("[data-as-flt]").forEach((b) => b.classList.toggle("active", b === btn));
      renderRows();
    })
  );
  renderRows();

  if (sens) {
    const torEl = document.getElementById("sn-tornado");
    const noteEl = document.getElementById("sn-note");
    function renderTornado() {
      torEl.innerHTML = (sens.cases || [])
        .map((c) => {
          const g = c.groups[sensGrp];
          const v = Math.round(g.vantage * 100);
          const b = Math.round(g.B4 * 100);
          return `
            <div class="wb-bar-row">
              <span class="wb-bar-lbl" style="width:180px;">${c.label}</span>
              <div class="wb-bar-track">
                <div style="position:absolute;top:0;bottom:0;left:0;width:${b}%;background:#D9D3C5;border-radius:3px;"></div>
                <div style="position:absolute;top:4px;bottom:4px;left:0;width:${v}%;background:var(--accent);border-radius:2px;"></div>
              </div>
              <span class="wb-bar-val tabular-nums accent" style="width:110px;">${v}% vs ${b}%</span>
            </div>
          `;
        })
        .join("");
      const wins = (sens.cases || []).filter((c) => c.groups[sensGrp].vantage > c.groups[sensGrp].B4).length;
      noteEl.textContent = `VANTAGE beats the best simple rule (B4) in ${wins} of ${(sens.cases || []).length} cases.`;
    }
    panel.querySelectorAll("[data-sn-grp]").forEach((btn) =>
      btn.addEventListener("click", () => {
        sensGrp = btn.dataset.snGrp;
        panel.querySelectorAll("[data-sn-grp]").forEach((b) => b.classList.toggle("active", b === btn));
        renderTornado();
      })
    );
    renderTornado();
  }
}

export async function renderMethod(container, subTab = "how") {
  const active = TABS.some(([k]) => k === subTab) ? subTab : "how";

  container.innerHTML = `
    <div class="wb-wrap">
      <header>
        <h1 class="page-title">Method &amp; trust</h1>
        <p class="page-intro">How VANTAGE works, what data it uses, and where the limits lie.</p>
      </header>

      <nav class="wb-tab-bar" aria-label="Method and trust sections">
        ${TABS.map(
          ([k, label]) =>
            `<a class="wb-tab${k === active ? " active" : ""}" href="#method/${k}" data-mt-tab="${k}">${label}</a>`
        ).join("")}
      </nav>

      <div id="method-panel" data-mt-active="${active}"></div>
    </div>
  `;

  const panel = document.getElementById("method-panel");
  if (active === "how") {
    await renderHowItWorks(panel);
  } else if (active === "data") {
    await renderDataAndChecks(panel);
  } else if (active === "assumptions") {
    await renderAssumptions(panel);
  }
}
