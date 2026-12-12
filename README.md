# VANTAGE: EV charging decisions for Delhi-NCR (and a path to all of India)

> **Team TensorVolt** · Techfest 2026-27, IIT Bombay · EV Infra & Green Mobility AI Challenge · **Challenge 1: EV Infra Map India**
> Finale: 16-18 December 2026 · Status: **INDICATIVE decision-support prototype, built on public data and stated assumptions.**

VANTAGE answers one practical question: **where in Delhi-NCR are EV drivers left without a usable charger, how many charge points will the city need by 2030, and where should the next plugs go for the most benefit per rupee?** It then shows how the same method scales to states and highways across India.

Everything in this repository is reproducible: raw public files go in, one command rebuilds every result, and a small web app plus an API show the answers. Every number is labelled **observed**, **scenario**, **assumed** or **synthetic**, so nobody has to guess how much to trust it.

---

## Table of contents
1. [What VANTAGE does, in plain words](#1-what-vantage-does-in-plain-words)
2. [Headline results](#2-headline-results)
3. [System architecture](#3-system-architecture)
4. [The five layers plus the trust layer](#4-the-five-layers-plus-the-trust-layer)
5. [Data sources and lineage](#5-data-sources-and-lineage)
6. [The pipeline, step by step](#6-the-pipeline-step-by-step)
7. [UNIFY: building one honest station registry](#7-unify-building-one-honest-station-registry)
8. [ALIGN: where EVs charge and how well they are served](#8-align-where-evs-charge-and-how-well-they-are-served)
9. [ESTIMATE: forecast and charge points needed](#9-estimate-forecast-and-charge-points-needed)
10. [RECOMMEND: where to add plugs](#10-recommend-where-to-add-plugs)
11. [TRUST: how sure are we](#11-trust-how-sure-are-we)
12. [Beyond Delhi: national layer, states and highways](#12-beyond-delhi-national-layer-states-and-highways)
13. [DECIDE: the API, the database and the web app](#13-decide-the-api-the-database-and-the-web-app)
14. [Parameters and assumptions registry](#14-parameters-and-assumptions-registry)
15. [Honest limits and what is not achieved](#15-honest-limits-and-what-is-not-achieved)
16. [Tools actually used vs the Round 1 report](#16-tools-actually-used-vs-the-round-1-report)
17. [Repository layout](#17-repository-layout)
18. [Setup and run guide](#18-setup-and-run-guide)
19. [Testing and the self-check](#19-testing-and-the-self-check)
20. [Adding new data later](#20-adding-new-data-later)
21. [Troubleshooting](#21-troubleshooting)
22. [Glossary](#22-glossary)
23. [Team, licences and credits](#23-team-licences-and-credits)

---

## 1. What VANTAGE does, in plain words

Imagine Delhi cut into 1 km squares. In each square we ask five things:

1. **How many EVs live and travel here?** (from VAHAN vehicle counts, population, places that attract trips, roads, density and fleets)
2. **How many chargers can those EVs actually reach in a 10-minute trip?** (our registry of stations, merged from three sources)
3. **Will they have to queue?** (a queueing model, Erlang C, with a 15-minute average-wait target)
4. **What will the city need by 2030?** (a monthly forecast per vehicle class, with low / base / high scenarios)
5. **If we can build N plugs, which sites give the most benefit?** (an integer optimiser that respects transformer limits and, optionally, rupee budgets)

The score for each square is the **Charging Adequacy Index (CAI)**. A CAI below 1 means the square is **under-served**: the plugs it can reach are fewer than the plugs needed to keep average waits at 15 minutes or less.

Seven questions from the Challenge brief, and where each is answered:

| # | Question | Where answered |
|---|---|---|
| 1 | Where are the chargers? | UNIFY registry (section 7), **Map** tab |
| 2 | Where are EVs and where do they charge? | ALIGN demand model (section 8) |
| 3 | Is the network adequate? | CAI + queue model (section 8), **Overview**, **Map** |
| 4 | How many charge points by 2030? | ESTIMATE (section 9), **Forecast 2030** tab |
| 5 | Where should new plugs go, and at what cost? | RECOMMEND (section 10), **Where to build** tab |
| 6 | How do we share a national budget? | National layer and PM E-DRIVE split (section 12), **Allocation** tab |
| 7 | How sure are we? | TRUST (section 11), **Method & trust** tab |

---

## 2. Headline results

Figures below come from the run of **11-12 December 2026** (what-if: the registry scaled to the full official network). They regenerate whenever `run_all.py` is rerun; the app always shows the live values.

| Question | Result |
|---|---|
| Active EVs in Delhi (VAHAN) | **4,76,964** (2W 211k, 3W 190k, cars 67k) |
| Registry size vs official benchmark | **229** stations vs about **1,919** officially |
| Delhi 2W/3W EVs with no slow charger or swap point in reach (registry sample) | **50.8%** |
| Delhi electric cars with no DC fast charger in reach (registry sample) | **26.2%** |
| Delhi 2W/3W peak demand in under-served cells (CAI < 1), even with the full official network assumed | **65.5%** |
| City-wide average CAI (looks fine, hides the gaps) | **1.99** |
| Served with short waits today, 2W/3W / cars | **38%** / **56%** |
| After adding 300 slow plugs at VANTAGE sites (2W/3W) | **66%**, simple rules reach 48-54% |
| After adding 90 fast plugs at VANTAGE sites (cars) | **76%**, simple rules reach 63-64% |
| VANTAGE lead over the best simple rule | about **12 points** in both groups |
| Public charge points Delhi needs by end-2030 (base, monthly forecast) | **3,939-5,012** (today 1,189-1,512), plus about **10,414** depot plugs for buses and goods vehicles |
| Delhi EVs by Dec 2030 | **13,97,938** base, range **11,76,772-16,25,746** |
| NH-16 Kolkata-Chennai (measured from OpenStreetMap) | **1,672 km**, **31** fast stops already in open data, **56** new stops keep every gap at or under 25 km |
| Cross-checks | OR-Tools vs HiGHS differ by **0.04 points**; real road distance lowers all absolute numbers by about 3-4 points, the VANTAGE lead stays about 10 points |

How the answer moved as we added data (the conclusion stayed stable):

```mermaid
flowchart LR
    A["First full run<br/>2W/3W 39% today, 67% after plan"] --> B["+ road traffic, density,<br/>fleet flag: 40% -> 68%"]
    B --> C["+ night lights (VIIRS)<br/>38% -> 66%"]
    C --> D["Real road distance:<br/>another 3-4 points lower,<br/>lead stays about 10 points"]
```

---

## 3. System architecture

The system has four parts: raw data, a Python pipeline that turns it into small JSON result files, an optional PostGIS database, and a FastAPI server that serves a single-page web app. The demo works fully offline from the JSON files.

```mermaid
flowchart TB
    subgraph RAW["Raw public data (data/raw)"]
        OSM["OpenStreetMap<br/>chargers, places, roads,<br/>districts, boundaries"]
        OCM["OpenChargeMap<br/>India stations"]
        NDMC["NDMC official station list"]
        VAHAN["VAHAN (MoRTH)<br/>active EVs, monthly registrations"]
        WP["WorldPop 1 km population"]
        VI["VIIRS night lights"]
        WC["ESA WorldCover 10 m"]
        CEN["Census 2011"]
        BR["BRPL booklet 2023<br/>charger prices"]
    end

    subgraph PIPE["Python pipeline (scripts + src/vantage)"]
        direction TB
        P1["UNIFY<br/>registry"]
        P2["ALIGN<br/>demand + CAI"]
        P3["ESTIMATE<br/>forecast + requirement"]
        P4["RECOMMEND<br/>optimiser"]
        P5["TRUST<br/>grades, sensitivity"]
        P1 --> P2 --> P3 --> P4
        P2 --> P5
        P4 --> P5
    end

    subgraph OUT["Results (data/app/*.json)"]
        J["about 40 small JSON layers"]
    end

    subgraph SERVE["Serving"]
        DB[("PostGIS<br/>optional")]
        API["FastAPI<br/>/api/layers, /api/optimize,<br/>/api/near, /api/where"]
        WEB["Web app<br/>6 tabs"]
    end

    RAW --> PIPE --> J
    J --> API
    J -. "load_postgis.py" .-> DB
    DB -. "VANTAGE_USE_DB=1" .-> API
    API --> WEB
    WEB -- "Run optimizer button" --> API
```

Key design choices:

- **Pre-built results.** The app only reads `data/app/*.json`, so the demo is fast and needs no internet.
- **Database is optional.** If PostGIS is off or fails, the API falls back to the JSON files automatically; `/api/health` says which backend is active.
- **One place for numbers.** `src/vantage/params.py` holds every design number, so code, report and app agree (a test checks this).
- **No hidden GIS stack.** Own readers for OSM XML and shapefiles, plain NumPy and SciPy for maths, so a fresh laptop installs only a handful of packages.

---

## 4. The five layers plus the trust layer

```mermaid
flowchart LR
    U["UNIFY<br/>one verified station list<br/>from OSM + OCM + NDMC"]
    A["ALIGN<br/>EVs spread over 1 km cells<br/>access score + CAI"]
    E["ESTIMATE<br/>queue model, monthly forecast,<br/>charge points needed"]
    R["RECOMMEND<br/>integer program picks sites<br/>within a budget"]
    D["DECIDE<br/>API + web app + PostGIS"]
    T["TRUST<br/>grades, stress tests, hold-out,<br/>assumption registry"]
    U --> A --> E --> R --> D
    T -. "labels every layer" .-> U
    T -.-> A
    T -.-> E
    T -.-> R
```

| Layer | Question it answers | Main code |
|---|---|---|
| UNIFY | What chargers exist and how sure are we of each record? | `src/vantage/registry/*`, `scripts/build_registry.py` |
| ALIGN | Where do EVs charge, and how well served is each 1 km square? | `src/vantage/demand_blend.py`, `adequacy/*` |
| ESTIMATE | How many EVs and charge points by 2030? | `src/vantage/forecast/*`, `scripts/run_forecast_*.py`, `run_requirement.py` |
| RECOMMEND | Which sites get the next N plugs? | `src/vantage/optimize/*` |
| DECIDE | How do people use it? | `src/vantage/api/main.py`, `web/index.html` |
| TRUST | How far can we trust each number? | `scripts/run_trust.py`, `run_sensitivity.py`, `run_holdout.py` |

---

## 5. Data sources and lineage

| Source | Used for | Licence / status | Location in repo |
|---|---|---|---|
| OpenStreetMap | chargers, candidate sites (metro, mall, fuel, parking), places of interest, 13 Delhi districts, road network | ODbL | `data/raw/osm`, `data/raw/chargers`, `data/raw/pois`, `data/raw/candidates`, `data/raw/districts` |
| OpenChargeMap | station registry (Delhi-NCR) and India-wide layer | CC BY 4.0 | `data/raw/chargers`, `data/raw/national/ocm_india.json` |
| NDMC published station list | official stations in NDMC area (AC 3 x 3.3 kW per station, DC 15 kW) | public PDF | `data/raw/chargers/ndmc_stations.csv` |
| VAHAN dashboard (MoRTH) | active EVs by class, monthly registrations (Delhi plus six states) | public aggregates | `data/raw/vahan`, `data/raw/vahan/states` |
| WorldPop 1 km | resident population per square (India 1,409,367,597) | CC BY 4.0 | `data/raw/worldpop`, `data/raw/pop_ncr_1km.csv` |
| VIIRS night lights (2025) | trip-pull proxy (30% of commercial pull, assumed) | open | `data/raw/viirs` |
| ESA WorldCover 10 m (2021) | built-up share per square, a quality check only | open | `data/raw/worldcover` |
| Census 2011 (PCA + houses) | cross-check of population growth, persons per household, urban share, workers | public | `data/raw/census` |
| DataMeet state and district shapefiles | place stations in states and districts | open | `data/raw/national` |
| BRPL Consumer Information Booklet 2023 and EV Connection FAQ | measured charger prices and tariffs | public PDFs | cited in `params.py` |
| CEA report EVCSPCI_13008 (June 2026) | plausibility check of electricity use only | public | cited in the assumptions page |
| Official Delhi EV portal totals (1,919 stations) | benchmark only, never used as station positions | public totals | used as a constant |
| **Synthetic:** transformer headroom per candidate site | grid limit per site (no open feeder data exists) | generated, seed 7 | `src/vantage/grid/headroom.py` |

Lineage from raw file to what you see on screen:

```mermaid
flowchart LR
    subgraph S["Raw"]
        o1["osm .geojson / .osm.gz"]
        o2["ocm .json"]
        o3["ndmc_stations.csv"]
        v1["VAHAN csv"]
        w1["WorldPop tif"]
        n1["VIIRS tif"]
        l1["WorldCover tif"]
    end
    o1 & o2 & o3 --> R0["registry_v0.csv"] --> R1["registry_v1_classified.csv"]
    w1 --> pop["pop_ncr_1km.csv<br/>pop_india_1km.csv"]
    n1 --> vir["viirs_ncr_1km.csv"]
    l1 --> lc["landcover_ncr_1km.csv"]
    o1 --> poi["pois, road_points,<br/>road_graph.npz"]
    R1 & pop & vir & poi --> dem["demand_blend.py"]
    dem --> cai["CAI per cell<br/>cai.json, cells.json"]
    v1 --> fc["forecast_monthly.json<br/>requirement.json"]
    cai & fc --> opt["optimiser<br/>plan.json, costaware.json"]
    cai --> tr["trust.json, sensitivity.json"]
    cai & fc & opt & tr --> app["data/app/*.json"] --> web["Web app"]
```

---

## 6. The pipeline, step by step

`python scripts/run_all.py` runs 42 steps in a fixed order (about 45 minutes; 7 steps are marked slow because they solve optimisation problems). It stops at the first failure and tells you how to resume with `--from <step>`.

```mermaid
flowchart TB
    subgraph G1["1. Registry (UNIFY)"]
        s1["build_registry"] --> s2["add_ndmc"] --> s3["classify_unknown"] --> s4["eval_matcher"] --> s5["export_registry_quality"] --> s6["export_districts"]
    end
    subgraph G2["2. Extra data (ALIGN inputs)"]
        s7["convert_viirs"] --> s8["convert_worldcover"]
    end
    subgraph G3["3. Adequacy and queue (ALIGN)"]
        s9["run_adequacy"] --> s10["run_adequacy_ncr"] --> s11["run_queue"]
    end
    subgraph G4["4. Forecast (ESTIMATE)"]
        s12["run_forecast"] --> s13["run_forecast_monthly"] --> s14["run_forecast_ml"] --> s15["run_forecast_states"] --> s16["run_heavy"] --> s17["run_requirement"]
    end
    subgraph G5["5. Optimiser (RECOMMEND) - slow"]
        s18["run_optimize"] --> s19["run_scenarios"] --> s20["run_baselines"] --> s21["run_allocation"]
    end
    subgraph G6["6. Trust and extras"]
        s22["run_cai"] --> s23["run_holdout"] --> s24["run_trust"] --> s25["run_depots"] --> s26["run_sensitivity"] --> s27["run_curve"] --> s28["run_home"] --> s29["run_poi"] --> s30["run_fleet"]
    end
    subgraph G7["7. Corridors and costs"]
        s31["run_corridor"] --> s32["run_plan_cost"] --> s33["run_cost_aware"] --> s34["run_network_mode"]
    end
    subgraph G8["8. National layer"]
        s35["run_states"] --> s36["build_national"] --> s37["convert_worldpop"] --> s38["build_national_pop"] --> s39["build_census"] --> s40["run_corridor_nh16"]
    end
    subgraph G9["9. Export"]
        s41["export_assumptions"] --> s42["export_app_data"]
    end
    G1 --> G2 --> G3 --> G4 --> G5 --> G6 --> G7 --> G8 --> G9
```

| Step | Stage | What it does | Main output |
|---|---|---|---|
| `build_registry` | UNIFY | Reads OSM and OCM charger files, merges records within 30 m | `data/interim/registry_v0.csv`, `ledger_v0.json` |
| `add_ndmc` | UNIFY | Adds the official NDMC list (AC: 3 points x 3.3 kW; DC: 1 point x 15 kW) | registry rows with source `ndmc_pdf` |
| `classify_unknown` | UNIFY | Guesses charger type of "unknown" stations from operator, name and plug count | `registry_v1_classified.csv` |
| `eval_matcher` | UNIFY | Scores the merge rule against 200 hand-labelled pairs | `matcher_eval.json` |
| `export_registry_quality` | UNIFY | Field completeness, kW ledger, last change | `registry_quality.json`, `kw_ledger.json` |
| `export_districts` | UNIFY | 13 Delhi districts as outlines | `districts.json` |
| `convert_viirs` | ALIGN | Night-light radiance per 1 km square (reads only the NCR window of a 10 GB file) | `viirs_ncr_1km.csv`, `viirs_check.json` |
| `convert_worldcover` | ALIGN | Built-up, tree, crop, water share per square | `landcover_ncr_1km.csv`, `landcover_check.json` |
| `run_adequacy` | ALIGN | First indicative adequacy map for Delhi | `outputs/adequacy_delhi.json`, map PNG |
| `run_adequacy_ncr` | ALIGN | All five NCR zones x low/high EV scenario | `outputs/adequacy_ncr_summary.json`, maps |
| `run_queue` | ALIGN | Queue-aware adequacy (Erlang C) with observed EVs | `outputs/queue_delhi_summary.json`, station CSV |
| `run_forecast` | ESTIMATE | Early yearly forecast (superseded by the monthly one; kept for comparison) | `outputs/forecast_delhi_summary.json` |
| `run_forecast_monthly` | ESTIMATE | Monthly class-wise damped Holt forecast, low/base/high | `forecast_monthly.json` |
| `run_forecast_ml` | ESTIMATE | Gradient-boosting and logistic baselines, same back-test | `forecast_ml.json` |
| `run_forecast_states` | ESTIMATE | State forecasts and plugs needed (path A: own history; path B: assumed) | `forecast_states.json` |
| `run_heavy` | ESTIMATE | Bus and goods depot need, calibrated on CEA June 2026, +-50% | `heavy.json` |
| `run_requirement` | ESTIMATE | Public charge points needed per year-end 2027-2030, by scenario | `requirement.json` |
| `run_optimize` (slow) | RECOMMEND | Where to add plugs within plug budgets, per vehicle group | `outputs/optimize_delhi_summary.json`, sites CSV, map |
| `run_scenarios` (slow) | RECOMMEND | Scenario grid for the Map sliders (charging use 0.5x, 1x, 2x; three budgets) | `scenarios.json` |
| `run_baselines` (slow) | RECOMMEND | Equal-budget comparison with 4 baselines and 2 ablations | `baselines.json` |
| `run_allocation` | RECOMMEND | PM E-DRIVE style block allocation (4 x 4 km blocks, 13 districts) | `allocation.json` |
| `run_cai` | TRUST | CAI per cell per vehicle class | `cai.json` |
| `run_holdout` | TRUST | Hide 30% of known stations, recompute CAI, check the flags | `holdout.json` |
| `run_trust` | TRUST | Grade each Delhi cell (decision-grade / indicative / low confidence) | `trust.json` |
| `run_depots` | ESTIMATE | Share city-wide depot need across districts | `depots.json` |
| `run_sensitivity` (slow) | TRUST | One-at-a-time sensitivity on all priors | `sensitivity.json` |
| `run_curve` (slow) | RECOMMEND | Coverage vs budget curve (diminishing returns) | `curve.json` |
| `run_home` | ESTIMATE | How home charging changes the picture | `home.json` |
| `run_poi` | TRUST | Weight of places moved 0 to 0.5 to test demand logic | `poi.json` |
| `run_fleet` | ALIGN | Fleet-only chargers are not public capacity | `fleet.json` |
| `run_corridor` | NATIONAL | NH-48 Delhi to Jaipur (about 270 km) | `corridor.json` |
| `run_plan_cost` | RECOMMEND | Each plan as hardware plus trenching, in rupees | `plan.json`, `sites.json` |
| `run_cost_aware` (slow) | RECOMMEND | Same rupee spend: plug-count plan vs cost-aware plan | `costaware.json` |
| `run_network_mode` (slow) | RECOMMEND | Re-run the headline on real road distance | `network_mode.json` |
| `run_states` | NATIONAL | State layer from VAHAN counts | `states.json` |
| `build_national` | NATIONAL | OCM stations into states and districts; PM E-DRIVE budget split | `national.json` |
| `convert_worldpop`, `build_national_pop` | NATIONAL | India 1 km population; EVs and plugs per 100,000 people | `national_pop.json` |
| `build_census` | NATIONAL | Census 2011 cross-check | `census.json` |
| `run_corridor_nh16` | NATIONAL | NH-16 Kolkata to Chennai | `corridor_nh16.json` |
| `export_assumptions` | TRUST | Every assumption with value, range, source and deviation from Round 1 | `assumptions.json` |
| `export_app_data` | DECIDE | Packs the remaining app layers (cells, stations, summary and more) into `data/app` | `cells.json`, `stations.json`, `summary.json`, ... |

Not part of the chain (run when needed): `load_postgis.py`, `run_h3.py`, `run_h3_national.py`, `crosscheck_ortools.py`, `add_official_list.py`, `convert_nh16_geojson.py`, `convert_vahan_state.py`, `registry_changelog.py`, `selfcheck.py`.

---

## 7. UNIFY: building one honest station registry

Three sources describe chargers differently. UNIFY turns them into one list and keeps a record of how sure it is.

```mermaid
flowchart TB
    A["OpenStreetMap chargers<br/>(Overpass GeoJSON)"] --> N["Common record format<br/>ingest/chargers.py"]
    B["OpenChargeMap JSON"] --> N
    C["NDMC official list"] --> N
    N --> P["Find candidate pairs<br/>closer than 30 m"]
    P --> M{"Same station?<br/>distance + name check"}
    M -- "yes" --> MG["Merge into one station<br/>keep every source"]
    M -- "no" --> K["Keep as separate stations"]
    MG --> V["Verification score<br/>0 to 1"]
    K --> V
    V --> CL["Classify unknown type<br/>operator, name, plug count<br/>-> AC slow / DC fast / swap"]
    CL --> Z["Assign study zone<br/>Delhi core, NCR extension"]
    Z --> L["kW ledger<br/>how much power is known vs guessed"]
    Z --> R["registry_v1_classified.csv"]
    H["200 hand-labelled pairs"] -. "tests the rule" .-> M
```

How it works:

- **Common format** (`src/vantage/ingest/chargers.py`): name, operator, location, plug count, power, connector, source, timestamps.
- **Merge rule** (`registry/resolve.py`): records within **30 m** are candidates (Round 1 said 50 m; we measured and used 30 m). A name check can veto a merge; if `rapidfuzz` is installed, near-identical spellings no longer count as a name conflict.
- **Honest completeness:** every field carries how complete it is. The kW ledger (`registry/ledger.py`) separates power we know from power we had to assume.
- **Classification** (`registry/classify.py`): "unknown" stations get probabilities of being DC fast, AC slow or swap from operator and name text, with the basis recorded (`cls_basis`).
- **Zones** (`registry/zones.py`): pure-Python point-in-polygon assigns Delhi (validated core) and Gurugram, Faridabad, Ghaziabad, Noida (NCR extension, lower confidence).
- **Merge-rule test:** 200 hand-labelled pairs from four team members (`make_pair_sheet.py`, `eval_matcher.py`), weighted back to the real mix of pairs (`registry/evaluate.py`).
- **Change log:** `registry_changelog.py` compares two snapshots so the last change is visible on the page.
- **NDMC rule:** one AC station = 3 points of 3.3 kW (slow); one DC station = 1 point of 15 kW (fast). NDMC rows are official and count once.

**Current size:** 229 stations in Delhi-NCR; the official portal reports about 1,919 for Delhi, and its station-by-station list could not be downloaded. The rest of the pipeline treats this honestly (section 8, "what-if").

`scripts/add_official_list.py` is a plug-and-play loader that merges any CSV with latitude and longitude into the registry the day a real list arrives.

---

## 8. ALIGN: where EVs charge and how well they are served

### 8.1 Spreading EVs over 1 km squares

Delhi's 4,76,964 active EVs are split into classes (2W 211,189; 3W 190,397; cars 66,726) and spread over WorldPop 1 km squares by `src/vantage/demand_blend.py`. The weights are layered so each new data source can switch itself off if its file is missing, and the totals always sum to the city total.

```mermaid
flowchart TB
    T["City EV total by class<br/>VAHAN"] --> D["demand_share(cell, class)"]
    RES["Residents<br/>WorldPop 1 km"] --> W1["1 · Residents vs places<br/>weight of places w = 0.30"]
    POI["Places that attract trips<br/>offices, malls, hospitals,<br/>colleges, hotels, transit (OSM)"] --> PL["Places score"]
    VII["VIIRS night lights"] --> PL
    PL --> W1["places = 0.7 x OSM places<br/>+ 0.3 x night lights"]
    W1 --> W2["2 · Road traffic pull<br/>delta = 0.10<br/>(motorway 4, primary 3, minor 0.3)"]
    W2 --> W3["3 · Density effect g(u)<br/>dense flat-living areas charge more in public<br/>a = 0.40, total unchanged"]
    W3 --> W4["4 · Fleet flag<br/>cars 15%, 2W/3W 10% placed by<br/>places and roads, not by residence"]
    W4 --> D
    T --> D
    D --> E["EVs per cell<br/>sum equals city total"]
    E --> ERL["x public sessions per EV per day<br/>x peak-hour share 0.10<br/>x session length / 60<br/>= peak demand in Erlangs"]
```

| Part | Formula or rule | Parameter (range) |
|---|---|---|
| Residents vs places | blend with weight of places `w` | 0.30 (0-0.5), assumed |
| Night lights | places = (1 - lambda) x OSM places + lambda x VIIRS | lambda 0.30 (0-0.5), assumed (A-VIIRS-1) |
| Road traffic | extra pull by road class from OSM | delta 0.10 (0-0.2), assumed (P-ROAD) |
| Density | g(u) = 1 - a + 2a x min(1, density / 15,000) | a 0.40 (0-0.6), assumed (P-G) |
| Fleets | share placed by places and roads | cars 0.15, 2W/3W 0.10 (0-0.3), assumed (P-FLEET) |
| Public share per day | phi | 2W/3W 0.25 (0.125-0.375), cars 0.10 (0.05-0.15), Round 1 priors |
| Peak-hour share | pi | 0.10, Round 1 prior |
| Session length | minutes | 30 (swap 5), assumed |

Land cover (ESA WorldCover) is **not** a demand driver; it is a quality check on the population grid: on average 19.5% of a square is built-up, and 10.4% of NCR residents live in squares with under 5% built-up land.

### 8.2 Reach and the access score (E2SFCA)

A charger counts only if it is within a **10-minute trip**:

| Group | Reach used | Meaning |
|---|---|---|
| 2W/3W | 3.08 km straight line | 4.0 km along the road at 24 km/h, divided by the road factor 1.3 |
| Cars | 5.0 km straight line | 6.5 km along the road, divided by 1.3 |

The enhanced two-step floating catchment area method (`adequacy/e2sfca.py`) uses three distance bands with weights **1.0 / 0.68 / 0.22**, so nearby plugs count fully and far plugs count less. **Road-network mode** (`network/roadnet.py`) replaces the 1.3 shortcut with real shortest paths on the OSM road graph (Dijkstra from SciPy); measured circuity in Delhi is 1.26.

### 8.3 Queue model and CAI

```mermaid
flowchart LR
    LOAD["Peak demand per cell<br/>Erlangs"] --> Q
    PLUGS["Plugs in reach<br/>distance-weighted"] --> Q
    Q["Erlang C waiting model<br/>with Allen-Cunneen correction<br/>(1 + Cs2) / 2 = 0.75"] --> A["A* = plugs per Erlang that keep<br/>average wait at 15 min or less<br/>(typical 4-plug site)"]
    PLUGS --> CAI
    A --> CAI["CAI = reachable plugs per Erlang / A*"]
    CAI --> J{"CAI below 1?"}
    J -- "yes" --> U["Under-served<br/>(red on the map)"]
    J -- "no" --> OK["Adequate"]
```

- `adequacy/queue_model.py` implements Erlang C (M/M/c) with an Allen-Cunneen correction for non-exponential charging times. `Cs2 = 0.5` is assumed (range 0.25-1.0).
- **CAI** (`adequacy/cai.py`) = (plugs a cell can reach per Erlang of peak demand) / A*. **CAI below 1 means under-served.**
- **City averages hide gaps:** the Delhi-wide average CAI is 1.99, yet 65.5% of 2W/3W peak demand sits in under-served cells. That is why the app shows shares of demand, not just averages.
- **What-if network:** the registry holds about 8% of the official stations, so known stations are scaled up by (1,919 - 6) / 151 = **12.67** as a what-if (NDMC official rows count once). Every "served" number is therefore **INDICATIVE**, and the page says so.
- **Zones:** Delhi = observed VAHAN EV counts; Faridabad = observed VAHAN (HR-51); Gurugram, Noida, Ghaziabad = **scenarios** (low/high), because their EV counts are not public.
- **Fleet-only chargers** (taxi or bus fleets) are not counted as public capacity (`run_fleet.py`).

---

## 9. ESTIMATE: forecast and charge points needed

```mermaid
flowchart TB
    V["VAHAN monthly registrations<br/>per class: 2W, 3W, Car, Bus, Goods<br/>3 files per state (2019-26)"] --> H["Damped Holt model per class<br/>chosen by a 12-month back-test"]
    V --> ML["Gradient boosting baseline<br/>(XGBoost if installed, else scikit-learn)"]
    V --> LG["Logistic S-curve baseline"]
    H --> BT["Back-test: hide last 12 months,<br/>predict them, compare WAPE"]
    ML --> BT
    LG --> BT
    BT --> WIN["Holt wins 4 of 5 classes<br/>(Bus near tie) -> Holt is headline"]
    H --> BRK["Break rule for 3-wheelers<br/>(structural break, flat level)"]
    BRK --> SC["Scenarios"]
    SC --> LOW["Low: half the growth"]
    SC --> BASE["Base"]
    SC --> HIGH["High: cars = larger of base x 1.25<br/>or policy ramp (30% of 199,000 new cars a year)"]
    LOW & BASE & HIGH --> STK["EV stock at each year end"]
    STK --> REQ["Charge points needed<br/>public share phi + queue model"]
    STK --> DEP["Depots for Bus and Goods<br/>(calibrated vs CEA June 2026, +-50%)"]
    REQ --> OUT["3,939-5,012 public points by 2030<br/>+ about 10,414 depot plugs"]
    DEP --> OUT
```

- **Why damped Holt:** the history is short (about four years of monthly data), so a small, damped trend model is safer than a flexible one. It was chosen by a 12-month back-test (hide the last 12 months, predict them, compare WAPE). The back-test also scores gradient boosting and a logistic S-curve; Holt is most accurate on 4 of 5 classes (Bus is a near tie). `src/vantage/forecast/ev_growth.py` and `scripts/run_forecast_monthly.py`.
- **Scenarios:** Low = half of the base growth. Base = Holt. High for cars = the larger of base x 1.25 and the **policy ramp**: Delhi's EV policy target of 30% of new cars, applied to **199,000 new cars and cabs a year** (assumption A-POL-1, measured from VAHAN: FY22-23 191,724; FY23-24 203,244; FY24-25 191,863; FY25-26 201,085). Today about 15% of new Delhi cars are electric.
- **Result:** Delhi EVs by Dec 2030 = 13,97,938 (base), 11,76,772 (low), 16,25,746 (high).
- **Charge points needed** (`run_requirement.py`): stock x public share (phi) x peak share x session length gives Erlangs, then the queue model gives plugs. Result 3,939-5,012 public points by end-2030 (today 1,189-1,512).
- **Heavy-duty vehicles** (`heavy/heavy.py`): buses and goods carriers charge mostly overnight at depots, so we size depots (energy, plugs, grid load) for all Delhi, calibrated against CEA June 2026 measured public-charging electricity, with a +-50% range (about 10,414 depot plugs).
- **States** (`run_forecast_states.py`): **Path A** (own monthly VAHAN history) for Uttar Pradesh, Maharashtra, Karnataka, Rajasthan, Tamil Nadu and Bihar; **Path B** (assumed Delhi growth multiple, A-STATE-1) for the rest. Path B probably overstates growth and is labelled ASSUMED on the page. One command per extra state (section 20) switches it to Path A.

---

## 10. RECOMMEND: where to add plugs

### 10.1 The optimisation problem

In plain words: **pick sites and plug counts, within a budget, so that as many EVs as possible are served by a station that is (a) near them, (b) not overloaded, and (c) small enough for its transformer.** It is a capacitated covering problem solved as a mixed-integer program (`src/vantage/optimize/siting.py`, SciPy HiGHS).

```mermaid
flowchart TB
    subgraph IN["Inputs"]
        E["Peak demand per cell (Erlangs)"]
        S["Existing stations<br/>(what-if full network)"]
        C["Candidate sites<br/>real OSM places: metro, mall,<br/>fuel station, parking"]
        H["Transformer headroom per site<br/>SYNTHETIC, seed 7"]
        BUD["Budget: plugs, or rupees<br/>(plugs + trenching)"]
    end
    subgraph MODEL["Mixed-integer program"]
        V["Choose plugs k per candidate site"]
        K1["Cap per site:<br/>transformer limit with coincidence factor<br/>CF(x) = 0.6 + 0.4 / x, and kmax 8 for 2W/3W"]
        K2["Queue capacity:<br/>a site with k plugs carries at most A(k) Erlangs<br/>(Erlang C, average wait at most 15 min)"]
        K3["Each cell is served by plugs in reach,<br/>distance-weighted (1 / 0.68 / 0.22)"]
        OBJ["Maximise demand served"]
    end
    IN --> MODEL
    V --> K1 & K2 & K3 --> OBJ
    OBJ --> RES["Sites, plugs per site,<br/>served share now vs after"]
    RES --> JUDGE["Same judge scores every method"]
```

- **Why integers:** a site gets 0, 1, 2, ... plugs, and the queue model is nonlinear in plug count, so capacities are tabulated per plug count and the program picks one.
- **Candidate sites** (`optimize/candidates.py`): real OpenStreetMap places with a `kind` (metro, parking, fuel, mall, grid). Ownership, space and grid capacity are **not** verified.
- **Transformer limit** (`grid/headroom.py`, `max_plugs_for_transformer`): headroom is a **synthetic** truncated normal (mean 150 kW, sd 50, minimum 20, seed 7), so every run is identical. A stress case halves it. Plug power is 7.4 kW (2W/3W slow) or 60 kW (car fast).
- **Vehicle groups:** `light` (2W/3W; 7.4 kW; budgets 100/300/600 plugs; at most 8 plugs per site) and `car` (60 kW; budgets 30/90/180 plugs).

### 10.2 Money inside the budget (cost-aware mode)

Opening a site with k plugs costs `k x plug price + that site's cable and civil work`. The planner then prefers cheap sites for the same rupee spend.

| Cost item | Value | Status |
|---|---|---|
| 2W/3W slow plug (3.3 kW AC point) | Rs 18,600 (range 9,314-60,000) | **Measured**, BRPL Consumer Information Booklet 2023 (optimistic anchor: private-grade) |
| Car fast plug (60 kW) | Rs 10.7 lakh (range 8-13 lakh) | **Extrapolated** from the 15 kW DC price of Rs 17,846 per kW |
| Site and trenching | Rs 2-8 lakh by site type: fuel 2, metro 3, parking 3, mall 4, grid 8 lakh | **Assumed** |
| Discom connection fees, EV tariff, subsidies | Rs 3,540-9,440 per site; Rs 4.50 per kWh; Rs 6,000-18,000 per charger | from the BRPL documents, context only |

Result: at the same rupee spend the cost-aware plan serves more demand for cheap slow chargers (cabling is a large share of cost), and about the same for cars (a Rs 3 lakh trench barely matters next to a Rs 10 lakh plug). Code: `scripts/run_cost_aware.py`, `run_plan_cost.py`, constants in `params.py`.

### 10.3 What VANTAGE is compared with

Same demand, same candidate sites, same judge, same budget (`scripts/run_baselines.py`):

| Method | Idea |
|---|---|
| **B1** | Ministry-of-Power style rule: 2 plugs in each empty 3 km square, most demand first |
| **B2** | Follow the demand: plugs in proportion to demand |
| **B3** | Cover the uncovered: greedy on cells with no station in reach |
| **B4** | Queue- and grid-aware greedy: the strongest simple rule |
| **VANTAGE** | The optimiser above |
| Ablation: no queue model | Each plug assumed to carry a fixed 0.7 Erlang |
| Ablation: no grid limit | Sites may exceed their transformer limit (counts infeasible sites) |

Headline (what-if full network): 2W/3W with 300 plugs 38% to **66%** vs best simple rule 54%; cars with 90 plugs 56% to **76%** vs 64%.

### 10.4 The live optimizer

The **Run optimizer** button calls the API, which builds the Delhi problem once (cached) and solves on demand; the target is under 60 seconds (measured 4-27 s; the first call after a server start is slower because it builds the context).

```mermaid
sequenceDiagram
    participant U as User (browser)
    participant W as Web app
    participant A as FastAPI /api/optimize
    participant L as live.optimize()
    participant S as solve_siting (HiGHS)
    U->>W: choose vehicle, budget, grid, distance
    W->>A: GET /api/optimize?group=light&plugs=300&grid=0.5&network=0
    A->>L: optimize(group, plugs or crore, network, stress)
    L->>L: context(network, stress) from cache or build once
    L->>S: solve capacitated covering MILP
    S-->>L: plugs per site
    L->>L: judge: served now, after, best simple rules
    L-->>A: JSON (sites, served, cost, seconds, headroom label)
    A-->>W: 200 OK
    W-->>U: table, bars and sites drawn on the map
```

Options: `group=light|car`, `plugs=N` or `crore=X` (money budget with trenching), `network=1` (real road distance), `grid=0.5` (tight grid: headroom halved, range 0.25-1.5).

### 10.5 Other RECOMMEND outputs

- **Allocation planner** (`run_allocation.py`): given a plug budget, fills Delhi's **4 x 4 km blocks** (each inside one of the 13 real districts) where the CAI gain per plug is largest; results per block and per district; CSV export.
- **Coverage vs budget** (`run_curve.py`): diminishing returns, VANTAGE vs the strongest simple rule.
- **Scenario grid** (`run_scenarios.py`): charging use 0.5x, 1x, 2x with three budgets, for the Map sliders.
- **Second solver** (`crosscheck_ortools.py`): the same MILP in Google OR-Tools differs from HiGHS by **0.04 points**, so the answer does not depend on the solver.
- **Tight grid:** with headroom halved, the car plan loses about 5 points and its lead over the best simple rule shrinks (2W/3W is unaffected). This is the most grid-sensitive result and is flagged as such.

---

## 11. TRUST: how sure are we

Every cell and every number carries a label, and the app never presents an indicative number as a measurement.

```mermaid
flowchart TB
    CELL["Each Delhi 1 km cell"] --> T1{"Outside Delhi?"}
    T1 -- "yes" --> G0["Grade 0: LOW CONFIDENCE<br/>NCR extension: no official count,<br/>EV rate borrowed from Delhi"]
    T1 -- "no" --> T2{"No known station within 6 km,<br/>or very few residents?"}
    T2 -- "yes" --> G1["Grade 1: INDICATIVE<br/>a gap may just be missing data"]
    T2 -- "no" --> T3{"Verdict CAI below 1 unchanged in<br/>all 9 stress cases, and 500+ residents?"}
    T3 -- "yes" --> G2["Grade 2: DECISION-GRADE"]
    T3 -- "no" --> G1
```

The 9 stress cases = hidden-station scale x0.6 / 1 / 1.4 times demand x0.5 / 1 / 2, and both vehicle groups must agree.

| Trust tool | What it does | Script |
|---|---|---|
| **Cell grades** | decision-grade, indicative, low confidence with a plain reason; per-district drill-down | `run_trust.py` |
| **Sensitivity** | one assumption at a time (17 cases): charging use x0.5 / x1.5, peak-hour share 0.08 / 0.12, session length 15 / 45 min, charging-time variability Cs2 0.25 / 1.0, longest wait 10 / 20 min, coincidence factor 0.5 / 0.8, flat or halved transformer headroom, short or long reach | `run_sensitivity.py` |
| **Hold-out check** | hide 30% of known stations, recompute CAI from the other 70%, ask whether hidden stations sit in cells the index calls under-served (200 random splits) | `run_holdout.py` |
| **Assumption registry** | every assumption with ID, value, range, source, and any deviation from the Round 1 report (DEV-) | `export_assumptions.py`, `params.py` |
| **CEA plausibility check** | model electricity vs measured Delhi public-charging electricity, June 2026 | assumptions page |
| **Merge-rule test** | 200 hand-labelled pairs, weighted to the real mix | `eval_matcher.py` |
| **Self-check** | PASS / WARN / FAIL for every result file, key ranges and API layers | `selfcheck.py` |
| **Chips in the UI** | Observed, Scenario, Assumed, Synthetic, Indicative | web app |

**The hold-out check did not confirm the under-served flags, and we say so.** Real stations cluster, so a hidden station usually has neighbours that already cover its cell: hidden stations were *less* likely than random to sit in flagged cells (enrichment 0.21 for 2W/3W, 0.10 for cars; 1.0 would mean no signal). We therefore tell users to rely on decision-grade cells only, and we do not claim the CAI back-test as validated.

---

## 12. Beyond Delhi: national layer, states and highways

```mermaid
flowchart TB
    OCM["OpenChargeMap India<br/>1,872 stations"] --> PIP["Point-in-polygon<br/>(own shapefile reader)"]
    SHP["DataMeet state and district shapefiles"] --> PIP
    PIP --> ST["Stations per state and district<br/>205 of 641 districts have one"]
    ST --> COMP["Completeness check<br/>Delhi: 33 in OCM vs about 1,919 official = 1.7%"]
    VAHAN2["VAHAN state EV counts"] --> NEED["Public plugs needed per state<br/>queue model"]
    WP2["WorldPop India 1 km<br/>1,409,367,597 people"] --> PER["EVs and plugs per 100,000 people"]
    CEN2["Census 2011"] --> CHK["Growth ratio check<br/>normal 1.10-1.20"]
    NEED --> RULEA["Rule A: share budget in proportion to need"]
    ST --> RULEB["Rule B: Rule A minus stations already in open data"]
    RULEA --> ALLOC["PM E-DRIVE split<br/>22,100 e-4W fast, 1,800 e-bus,<br/>48,400 e-2W/3W"]
    RULEB --> ALLOC
    PER --> APP2["Allocation tab"]
    CHK --> APP2
    ALLOC --> APP2
```

- **Completeness is stated, not hidden.** OpenChargeMap holds 33 Delhi stations against about 1,919 official (1.7%), so the supply side of the national layer is a **lower bound**. The strong national results are the need and the budget split. The page says "not in the open data", never "no chargers".
- **PM E-DRIVE split** (`build_national.py`): Rule A shares each national budget across states in proportion to need; Rule B first subtracts the stations already known in open data.
- **Population view** (`build_national_pop.py`): population from WorldPop, EVs and plugs per 100,000 people. Uttar Pradesh has the most EVs, but per person Maharashtra (969 per 100,000) and Tamil Nadu (915) lead; Bihar (456) and West Bengal (351) lag.
- **Census 2011 cross-check** (`build_census.py`): context only (it says nothing about vehicles): growth ratio of WorldPop 2020 over Census 2011 (normal 1.10-1.20), persons per household, urban share, office and service workers share, and Delhi's 9 census districts.
- **H3 hexagons** (`run_h3.py`, `run_h3_national.py`): the model itself runs on 1 km squares; hexagons are a re-packaging for display and for a national view (resolution 6: 1,025 hexagons with a station; resolution 7: 1,378).

### Highway corridors

```mermaid
flowchart LR
    WP3["Road line<br/>NH-16: measured from OSM export (1,672 km)<br/>NH-48: Delhi to Jaipur (about 270 km)"] --> KN["Known fast stops within 2 km<br/>(OpenChargeMap, fast points only)"]
    KN --> RULE["Rule: a fast charger at least every 25 km"]
    RULE --> NEW["New stops needed<br/>NH-16: 56 new, 31 known"]
    TRAF["Traffic scenarios<br/>500 / 2,000 / 6,000 EVs a day (assumed)"] --> QS["Per stop: 15% stop, 10% peak,<br/>30-minute session -> Erlangs"]
    NEW --> QS --> PL["Plugs per stop<br/>2 / 5 / 13 (wait at most 15 min)"]
```

- NH-16 road geometry comes from an Overpass export (`convert_nh16_geojson.py` chains 2,133 road pieces into one 1,672 km line); without that file the script falls back to 20 hand-entered towns scaled to an assumed 1,700 km.
- **Limits:** known stops come from incomplete OpenChargeMap data, so new-stop counts are an **upper bound**; the 840 km "longest gap today" is a data gap, not a real gap; traffic is assumed (NHAI counts would replace it).

---

## 13. DECIDE: the API, the database and the web app

### 13.1 API (FastAPI)

Start: `uvicorn vantage.api.main:app --app-dir src --port 8000`. Interactive docs at `/docs`.

| Endpoint | Purpose |
|---|---|
| `GET /` | the web app (single HTML page) |
| `GET /api/health` | which backend is active (PostGIS or JSON files) |
| `GET /api/layers/{name}` | any of about 40 result layers (see section 17) |
| `GET /api/optimize` | live optimiser (`group`, `plugs` or `crore`, `network`, `grid`) |
| `GET /api/near?lat&lon&km&cls` | stations within a radius (PostGIS `ST_DWithin` on a geography, real metres) |
| `GET /api/where?lat&lon` | district and nearest cell's trust grade, CAI for light and car |

```mermaid
flowchart LR
    REQ["GET /api/layers/name"] --> D{"VANTAGE_USE_DB = 1 ?"}
    D -- "no" --> J["Read data/app/name.json"]
    D -- "yes" --> Q["SELECT doc FROM vantage.layer_json"]
    Q --> OK{"Database answered?"}
    OK -- "yes" --> R["Return document"]
    OK -- "no, any error" --> J
    J --> R
```

### 13.2 Database (PostGIS, optional)

`docker compose up -d` starts PostGIS; `python scripts/load_postgis.py` loads it. **Re-run `load_postgis.py` after every pipeline run**, because the page reads the database copy when `VANTAGE_USE_DB=1`.

```mermaid
erDiagram
    STATION {
        text id PK
        text name
        text operator
        text cls
        real points
        text zone
        text sources
        geometry geom
    }
    CELL {
        int idx PK
        text zone
        real pop
        smallint grade
        real cai_light_wi
        real cai_car_wi
        geometry geom
    }
    DISTRICT {
        text name PK
        geometry geom
    }
    LAYER_JSON {
        text name PK
        jsonb doc
    }
    DISTRICT ||--o{ CELL : "contains"
    DISTRICT ||--o{ STATION : "contains"
```

(`LAYER_JSON` is a store of the pre-built result documents; the three spatial tables answer `/api/near` and `/api/where`. The relationships drawn are spatial containment, not database foreign keys.)

### 13.3 Web app

A single HTML page (`web/index.html`) with plain JavaScript and canvas drawing, six tabs, no build step.

```mermaid
flowchart TB
    APP["Web app"] --> T1["Overview"]
    APP --> T2["Map"]
    APP --> T3["Forecast 2030"]
    APP --> T4["Where to build"]
    APP --> T5["Allocation"]
    APP --> T6["Method and trust"]
    T1 --> o1["Headline cards, NCR zone table,<br/>simple answer"]
    T2 --> o2["1 km cells coloured by access or CAI,<br/>stations, recommended sites, allocation blocks,<br/>trust hatching, sliders, CSV and JSON export"]
    T3 --> o3["Registrations and 3 scenarios,<br/>plugs needed, class forecasts, backtest,<br/>heavy-duty depots, model check, states"]
    T4 --> o4["VANTAGE vs rules, sensitivity, equal-budget table,<br/>live optimizer, cost-aware plan, coverage curve,<br/>districts, home, fleet, depots, NH-48, NH-16,<br/>road-distance check"]
    T5 --> o5["Allocation planner, plugs per district,<br/>India-wide layer, PM E-DRIVE split, Census check"]
    T6 --> o6["How it works, honest limits, data sources,<br/>registry quality, night lights and land cover,<br/>assumptions and sensitivity"]
```

Offline use: all results are pre-built, so the demo needs no internet (leave "Street basemap" unticked). `start_demo.ps1` starts the database if it can, falls back to JSON, runs the self-check and opens the browser.

---

## 14. Parameters and assumptions registry

All design numbers live in `src/vantage/params.py` and are exported to the app (`assumptions.json`) with a source and a range. A test (`tests/test_params_alignment.py`) checks that code, report and app agree.

| ID | Parameter | Value | Range | Status |
|---|---|---|---|---|
| P-PI | Peak-hour share of daily charging (pi) | 0.10 | 0.08-0.12 | Round 1 prior |
| P-PHI-L | Share of 2W/3W charging in public per day (phi) | 0.25 | 0.125-0.375 | Round 1 prior |
| P-PHI-C | Share of cars charging in public per day (phi) | 0.10 | 0.05-0.15 | Round 1 prior |
| P-S-C | Car fast-DC session length (min) | 30 | 15-45 | Round 1 |
| P-S-L | 2W/3W session length in the model (min) | 30 | 15-45 | assumed (swap is 5 min in Round 1) |
| P-W | Longest average queue wait (min) | 15 | 10-20 | Round 1 |
| P-CS2 | Charging-time variability Cs2 (Allen-Cunneen) | 0.5 | 0.25-1.0 | formula from Round 1, value assumed |
| P-CF | Coincidence factor for many plugs, CF(x) = CF_inf + (1 - CF_inf) / x | CF_inf 0.6 | 0.5-0.8 | Round 1 |
| P-GRID | Transformer headroom per site (kW) | mean 150 (sd 50, min 20, seed 7) | 75-225, plus x0.5 stress | **synthetic** (A-GRID-1) |
| P-T | Travel-time limit (min) at 24 km/h, circuity 1.3 | 10 | 7-15 | Round 1 |
| P-POI | Weight of places in where EVs charge (w) | 0.30 | 0-0.5 | assumed |
| P-ROAD | Weight of road-traffic pull (delta) | 0.10 | 0-0.2 | assumed |
| P-G | Density effect g(u) = 1 - a + 2a x min(1, density / 15,000) | a = 0.40 | 0-0.6 | assumed |
| P-FLEET | Fleet share (placed by places and roads) | cars 0.15, 2W/3W 0.10 | 0-0.3 | assumed |
| P-VIIRS | Night-light share of the commercial pull (A-VIIRS-1) | 0.30 | 0-0.5 | assumed |

Other labelled values: **A-POL-1** 199,000 new cars and cabs a year in Delhi (measured from VAHAN); **A-STATE-1** Delhi growth multiple used for states without their own history (assumed, probably overstates); **C-COST-1/2** plug prices (measured / extrapolated) and site cost (assumed); **C-TRAF-1** highway traffic 500 / 2,000 / 6,000 EVs a day (assumed); **C-LEN-1** 1,700 km fallback length for NH-16 (assumed, replaced by the measured 1,672 km when the OSM export is present); **C-STOP-1** 15% of through traffic stops to charge.

Where this repository differs from the Round 1 report, the difference is listed on the **Method & trust** tab as `DEV-` items.

---

## 15. Honest limits and what is not achieved

VANTAGE is a decision-support prototype. These are the things a reader must know.

**Data limits**

1. **The registry is a sample.** It holds 229 stations against about 1,919 officially reported for Delhi, and the official station-by-station list could not be downloaded (the official portal shows only the total). Known stations are scaled up as a what-if, so every "served" and "under-served" number is **indicative**.
2. **OpenChargeMap is incomplete** (33 Delhi stations, 1.7% of the official count), so the national supply layer is a **lower bound**.
3. **Gurugram, Noida and Ghaziabad EV counts are scenarios**, not measurements.
4. **Transformer headroom is synthetic.** No open feeder data exists; only the Delhi distribution companies have it.
5. **Site and trenching costs are assumed** (Rs 2-8 lakh); only plug prices are measured or extrapolated.
6. **29 of 35 states use an assumed growth multiple**; only six have their own monthly VAHAN history.
7. **NH-16 traffic is assumed**, and its known stops come from incomplete data.
8. **Census 2011 is context only**; it says nothing about vehicles and is 13+ years old.
9. **Land cover:** 10.4% of NCR residents live in squares that the 10 m map calls mostly open (under 5% built-up), so the population grid is approximate at the edges.

**Method limits**

10. **The CAI back-test did not confirm the under-served flags** (section 11). Rely on decision-grade cells.
11. **Behaviour is assumed:** sessions, session length, peak share, home-charging access and the weight of places are assumptions with ranges.
12. **1 km cells and a road factor:** road distance uses circuity 1.3 (measured 1.26); the optional road-network mode lowers all absolute numbers by about 3-4 points and keeps VANTAGE's lead.
13. **Candidate sites are real places but not verified** for ownership, space or grid capacity.
14. **The tight-grid case is the most sensitive result:** with headroom halved, the car plan loses about 5 points and its lead over simple rules shrinks.

**Not built, because the data was not available**

- BEE EV Yatra, Switch Delhi and operator station lists (no open file or the portal was down)
- VAHAN counts by district outside Delhi
- A full national station registry
- Feeder or transformer data
- NHAI traffic counts

**An open question to prepare for:** the CAQM direction reportedly sets a target of 32,062 EV charging points in Delhi by December 2029, while VANTAGE estimates 3,939-5,012 *public* charge points by 2030 (plus about 10,414 depot plugs). The difference may come from how a "charging point" is defined (private, captive and depot points versus public ones). The definition should be checked before presenting.

---

## 16. Tools actually used vs the Round 1 report

| Area | Round 1 report named | What the code actually uses |
|---|---|---|
| Optimiser | OR-Tools | **SciPy HiGHS** (primary), **OR-Tools** as an optional cross-check (agrees to 0.04 points) |
| Forecast | XGBoost, logistic | **Damped Holt** (headline, wins 4 of 5 classes); gradient boosting (XGBoost if installed) and logistic as baselines |
| Geometry and roads | OSMnx, NetworkX, GeoPandas | Own OSM and shapefile readers, **SciPy Dijkstra** road graph, NumPy |
| Station matching | 50 m rule, RapidFuzz | **30 m** rule; RapidFuzz optional |
| Population grid | 100 m | **1 km** WorldPop cells |
| Hexagons | H3 at national resolution 6-7, 8 in cities | **H3 as a display re-packaging** (Delhi plus national 6 and 7); the model runs on 1 km cells |
| Front end | React, MapLibre, deck.gl | **Plain JavaScript and canvas**, no build step |
| Database and API | PostGIS, FastAPI | **PostGIS, FastAPI** (as planned) |
| Rasters | rasterio | **rasterio or tifffile**, windowed reading |

Core packages: NumPy, SciPy, FastAPI, Uvicorn, pytest, matplotlib, psycopg. Optional: xgboost, scikit-learn, rapidfuzz, ortools, h3, rasterio, tifffile, openpyxl, xlrd (`requirements-optional.txt`).

---

## 17. Repository layout

```text
vantage/
|-- README.md                    this file
|-- requirements.txt             core packages
|-- requirements-optional.txt    optional extras
|-- docker-compose.yml           PostGIS for the optional database
|-- start_demo.ps1               one-click demo start (PowerShell)
|-- scripts/                     one script per pipeline step, plus converters and tools
|   |-- run_all.py               runs all 42 steps in order (--from, --skip-slow, --list)
|   |-- selfcheck.py             PASS / WARN / FAIL check before a demo
|   |-- load_postgis.py          copy results into PostGIS
|   |-- add_official_list.py     merge any station CSV into the registry
|   |-- convert_*.py             VAHAN states, WorldPop, VIIRS, WorldCover, NH-16 GeoJSON
|   `-- run_*.py, build_*.py, export_*.py
|-- src/vantage/
|   |-- params.py                every design number, with sources and ranges
|   |-- demand_blend.py          where EVs charge: people, places, roads, density, fleets, night lights
|   |-- rasterio_lite.py        windowed GeoTIFF reader
|   |-- ingest/                  load raw charger files
|   |-- registry/                resolve, classify, zones, districts, ledger, pairs, evaluate, changelog
|   |-- adequacy/                e2sfca, queue_model, cai
|   |-- forecast/                ev_growth (damped Holt and baselines)
|   |-- heavy/                   bus and goods depot model
|   |-- grid/                    synthetic transformer headroom
|   |-- optimize/                siting (MILP), candidates, live (on-demand solver)
|   |-- network/                 roadnet (real road distance)
|   |-- national/                shp (shapefile reader)
|   `-- api/main.py              FastAPI server
|-- web/index.html               the single-page app
|-- tests/                       16 test files
|-- data/
|   |-- raw/                     downloaded public data (osm, chargers, vahan, worldpop, viirs, worldcover, census, national, corridors, ...)
|   |-- interim/                 registry snapshots, change log
|   |-- labelling/               the 200-pair hand-labelling task
|   `-- app/                     the JSON result layers the app reads
`-- outputs/                     intermediate summaries, CSVs and PNG maps
```

The result layers in `data/app/` (each served at `/api/layers/<name>`): `cells`, `stations`, `sites`, `scenarios`, `summary`, `cai`, `allocation`, `baselines`, `forecast_monthly`, `heavy`, `districts`, `assumptions`, `sensitivity`, `registry_quality`, `matcher_eval`, `changelog`, `kw_ledger`, `requirement`, `holdout`, `trust`, `plan`, `costaware`, `national`, `viirs_check`, `landcover_check`, `census`, `national_pop`, `forecast_ml`, `forecast_states`, `crosscheck_ortools`, `hex_national`, `network_mode`, `corridor_nh16`, `corridor`, `curve`, `states`, `home`, `fleet`, `depots`, `hex`, `poi`, `circuity`. Optional ones (hex, hex_national, poi, crosscheck_ortools, forecast_ml, viirs_check, landcover_check, national_pop, census, network_mode, circuity) show WARN rather than FAIL in the self-check if missing.

---

## 18. Setup and run guide

**Requirements:** Python 3.11 or newer (developed on 3.13), several GB of free disk for the raw data (the global night-lights file alone is about 10 GB; only a window is read), Docker only if you want the database.

```bash
# 1. install
pip install -r requirements.txt
pip install -r requirements-optional.txt     # optional extras

# 2. run the app (all results are pre-built, works offline)
uvicorn vantage.api.main:app --app-dir src --port 8000
# open http://127.0.0.1:8000   (interactive API docs at /docs)
```

On Windows PowerShell, put each command on **one line**.

```mermaid
flowchart TB
    A["Fresh laptop"] --> B["pip install -r requirements.txt"]
    B --> C{"Have data/app/*.json ?"}
    C -- "yes" --> D["uvicorn ... --port 8000"]
    C -- "no" --> E["Put raw files in data/raw"]
    E --> F["python scripts/run_all.py<br/>about 45 min"]
    F --> G["python -m pytest -q"]
    G --> D
    D --> H{"Want the database?"}
    H -- "yes" --> I["docker compose up -d<br/>python scripts/load_postgis.py<br/>set VANTAGE_USE_DB=1"]
    H -- "no" --> J["Open the browser"]
    I --> J
    J --> K["python scripts/selfcheck.py"]
```

**Rebuild every result from the raw files**

```bash
python scripts/run_all.py --list          # show the steps
python scripts/run_all.py                 # about 45 minutes
python scripts/run_all.py --skip-slow     # skip the 7 slow optimiser steps
python scripts/run_all.py --from run_cai  # resume from a step
python -m pytest -q
```

**Optional database**

```powershell
docker compose up -d
python scripts/load_postgis.py
$env:VANTAGE_USE_DB=1
uvicorn vantage.api.main:app --app-dir src --port 8000
```

The default connection is read from `VANTAGE_DB_URL` (local demo defaults are in `docker-compose.yml`; change them for any shared deployment). If the database is off, the API falls back to the JSON files; `/api/health` shows which one is in use.

**Demo day**

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\start_demo.ps1
```

---

## 19. Testing and the self-check

`python -m pytest -q` runs the test suite (49 passed on the team laptop). The tests cover the maths and the data rules, not the web page.

| Test file | What it protects |
|---|---|
| `test_queue_model.py` | Erlang C waiting times and the Allen-Cunneen correction |
| `test_e2sfca.py` | distance-band access score |
| `test_cai.py` | CAI definition and the under-served threshold |
| `test_siting.py` | the optimiser: budget, per-site limits, cost mode avoids an expensive site |
| `test_baselines.py` | the four simple rules |
| `test_candidates.py` | candidate-site loading |
| `test_resolve.py`, `test_pairs_eval.py` | station merge rule and its scoring |
| `test_classify.py` | charger-type guessing for unknown stations |
| `test_districts.py` | district assignment |
| `test_ev_growth.py` | forecast models on short series |
| `test_heavy.py` | depot model |
| `test_national.py` | shapefile reader and point-in-polygon |
| `test_roadnet.py` | real-road shortest path on a test grid |
| `test_params_alignment.py` | code, report and app use the same numbers |
| `test_s27_tools.py` | NH-16 converter, station-list loader (dry run), tight-grid live optimiser |

`python scripts/selfcheck.py` is the demo-day safety net: it opens every result file, checks key numbers are in a believable range (for example Delhi EVs by 2030 between 1 and 2 million and low < base < high), and, if the app is running, asks the API for each layer. Output is PASS, WARN or FAIL per line; any FAIL means fix before the demo.

---

## 20. Adding new data later

| New data | Command |
|---|---|
| **A state's monthly VAHAN history** (3 downloads, 2019-21, 2022-24, 2025-26) | `python scripts/convert_vahan_state.py "Karnataka" "data\raw\vahan\state_downloads\Karnataka\ka-19-21.csv" "data\raw\vahan\state_downloads\Karnataka\ka-22-24.csv" "data\raw\vahan\state_downloads\Karnataka\ka-25-26.csv" --drop-last` then `python scripts/run_forecast_states.py` (the state moves from path B to path A) |
| **An official station list** (CSV with latitude and longitude) | `python scripts/add_official_list.py list.csv --dry-run`, then without `--dry-run`, then `python scripts/run_all.py --from run_adequacy`. The what-if scale factor (1,919 - 6) / 151 must be re-derived after a full list is merged. |
| **A real NH-16 road line** (Overpass Turbo GeoJSON export) | `python scripts/convert_nh16_geojson.py export.geojson` then `python scripts/run_corridor_nh16.py` |
| **After any rerun with the database on** | `python scripts/load_postgis.py`, restart the API, hard-refresh the browser |

Overpass Turbo query for NH-16 (the box covers Chennai to Kolkata):

```text
[out:json][timeout:300];
way["highway"~"^(trunk|primary)$"]["ref"~"(^|;)NH ?16(;|$)"](12.8,79.9,22.7,88.6);
out geom;
```

---

## 21. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| PowerShell prints usage text, then errors like "module 'data' could not be loaded" | A command was split across lines. **One command = one line.** |
| "No such file" for a path with a space (for example `Uttar Pradesh`) | Quote every path: `"data\raw\vahan\state_downloads\Uttar Pradesh\up-19-21.csv"` |
| The page still shows old numbers after a rerun | With `VANTAGE_USE_DB=1` the page reads the database copy. Run `python scripts/load_postgis.py`, restart `uvicorn`, hard-refresh (Ctrl+F5). |
| `run_all.py` stops at a step | Fix the error, then `python scripts/run_all.py --from <that step>` |
| `ModuleNotFoundError` for rasterio, h3, ortools, xgboost | Install the optional libraries; the scripts that use them skip politely if missing. `tifffile` also works instead of rasterio. |
| `convert_worldcover.py` prints "Wrong tile?" | Delhi is in tile `N27E075` (27-30 N, 75-78 E). Use the **Map** product `ESA_WorldCover_10m_2021_v200_N27E075_Map.tif`, not "InputQuality" and not `N27E078`. |
| WorldPop file is huge | Use the 1 km file (`ind_ppp_2020_1km_Aggregated.tif`, about 18 MB), not the 100 m files. |
| "The API is not running" on the live optimizer | Start `uvicorn` (section 18). The rest of the page works without it. |
| `.\start_demo.ps1` is blocked | `Set-ExecutionPolicy -Scope Process Bypass`, then run it again. |
| The first live-optimizer click is slow | It builds the Delhi problem once (about 10 s), then solves in seconds. |
| NH-16 conversion warns the line does not end near Chennai | Some road pieces have gaps larger than the joining limit. Raise `JOIN_KM` in `convert_nh16_geojson.py` from 3.0 to 10.0 and rerun. |
| `selfcheck.py` shows FAIL | The message names the missing or broken layer; rerun `run_all.py --from <step>`. |

---

## 22. Glossary

| Term | Plain meaning |
|---|---|
| **2W / 3W / 4W** | two-wheelers, three-wheelers (including e-rickshaws), four-wheelers (cars) |
| **A\*** | plugs per Erlang that keep the average wait at 15 minutes or less (for a typical 4-plug site) |
| **Ablation** | the optimiser with one idea removed, to show that idea matters |
| **Allen-Cunneen correction** | adjusts the queue formula when charging times are not perfectly random |
| **CAI** | Charging Adequacy Index = plugs a cell can reach per Erlang of demand, divided by A*. Below 1 = under-served. |
| **Circuity** | road distance divided by straight-line distance (1.3 assumed, 1.26 measured) |
| **Coincidence factor** | not all plugs on one transformer run at full power at once; CF(x) = CF_inf + (1 - CF_inf) / x |
| **Damped Holt** | a simple trend forecast whose growth fades with time, safer on short histories |
| **Decision-grade** | a cell whose verdict does not flip under the stress tests and has 500+ residents |
| **DISCOM** | electricity distribution company (BSES Rajdhani, BSES Yamuna, Tata Power-DDL, NDMC) |
| **E2SFCA** | enhanced two-step floating catchment area: a distance-weighted measure of access |
| **Enrichment** | in the hold-out check, how much more often hidden stations fall in flagged cells than random places do (1.0 = no signal) |
| **Erlang** | one unit of continuous demand; one plug fully busy for an hour = 1 Erlang |
| **Erlang C** | the standard waiting-line formula for c servers (plugs) |
| **H3** | a hexagonal grid system used here for display |
| **Headroom** | spare transformer capacity available for chargers (kW) |
| **HiGHS** | the optimisation solver inside SciPy |
| **Hold-out** | hiding part of the data to test whether the method still finds it |
| **Lakh / crore** | 1,00,000 / 1,00,00,000 (Indian number system) |
| **MILP** | mixed-integer linear program |
| **NDMC** | New Delhi Municipal Council |
| **OCM** | OpenChargeMap |
| **PM E-DRIVE** | the central government scheme funding EV charging, buses and 2W/3W |
| **Path A / B** | state forecast from its own history (A) or from an assumed Delhi growth multiple (B) |
| **VAHAN** | the Ministry of Road Transport and Highways vehicle registration dashboard |
| **VIIRS** | satellite night-light imagery |
| **WAPE** | weighted absolute percentage error; lower is better |
| **What-if network** | the registry scaled up to the official total, so results do not depend on missing stations |
| **WorldPop / WorldCover** | 1 km population grid / 10 m land-cover map |

---

## 23. Team, licences and credits

**Team TensorVolt** (team ID TM-7604362D4DA): Davish Talreja (team leader), Sneha Saha, Akshay P J, Palash Banik, Dipanjan Dhar.

**Event:** Techfest 2026-27, IIT Bombay, EV Infra & Green Mobility AI Challenge, Challenge 1: EV Infra Map India. Finale 16-18 December 2026.

**Licences and attribution**
- Code: no licence file has been added yet; add one before publishing the repository.
- Data keeps its own licences: OpenStreetMap (c) OpenStreetMap contributors, ODbL; OpenChargeMap, CC BY 4.0; WorldPop, CC BY 4.0. VAHAN, NDMC, BRPL, CEA, Census and DataMeet files are public documents or open data used as cited. ESA WorldCover and VIIRS night lights are credited to their providers.
- The official Delhi total of 1,919 stations is used only as a benchmark.

**Honesty statement:** VANTAGE is **indicative**. It is built on public data and stated assumptions, and each number on screen says whether it is observed, scenario, assumed or synthetic. Use decision-grade cells for decisions, and treat everything else as a map of where to look.
