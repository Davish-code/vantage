"""Usage: python scripts/run_optimize.py [existing_scale]
STEP 5 of VANTAGE-RECOMMEND: where to add new charge points in Delhi, within a plug budget.
Compares the MILP (queue- and grid-aware) with two simple baselines, all judged by the same evaluator.
existing_scale (default 12.7 = 1919/151): what-if that the registry holds the full official network
(missing stations assumed to sit where known ones do). Use 1 for the registry as it is.
Needs: data/interim/registry_v1_classified.csv (scripts/classify_unknown.py), population CSV, boundaries.
Writes outputs/optimize_delhi_summary.json, optimize_delhi_sites.csv (all budgets), optimize_delhi_map.png.
CANDIDATE SITES: real OSM sites (metro, mall, fuel, parking) if data/raw/candidates/delhi_sites_osm.json exists,
otherwise a 2 km grid of cell centres.
"""
import csv, json, sys, pathlib, time
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.params import GROUPS, PEAK_SHARE as PEAK, CF_INF
from vantage.grid.headroom import sample_headroom_kw, meta as grid_meta
from vantage.adequacy.e2sfca import band_weight, to_km
from vantage.optimize.candidates import load_candidates
from vantage.optimize.siting import (amax, amax_frac, max_plugs_for_transformer, evaluate, solve_siting,
                                     baseline_demand_proportional, baseline_uncovered_greedy)

SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else (1919 - 6) / 151   # official Delhi stations minus the 6 NDMC sites (a complete list, never scaled), over the 151 known non-NDMC Delhi rows
EV_TOTAL = 476964.0; SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}
G = GROUPS
zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    lat, lon = float(r["lat"]), float(r["lon"])
    if assign_zone(lat, lon, zones)[0] == "Delhi": cells.append((lat, lon, float(r["pop"])))
cells = np.array(cells); share = demand_share(cells[:, 0], cells[:, 1], cells[:, 2]); cxy = np.array([to_km(a, b) for a, b, _ in cells])
st = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in st]); pts = np.array([float(r["points"]) for r in st])
SC = np.array([1.0 if r["sources"] == "ndmc_pdf" else SCALE for r in st])   # NDMC rows are a complete official list: scale 1
# candidate sites: real OSM sites if the file exists, else every second cell (about 2 km apart)
CAND_FILE = ROOT / "data/raw/candidates/delhi_sites_osm.json"
cand_kind = None
if CAND_FILE.exists():
    sites_osm = load_candidates(CAND_FILE, lambda la, lo: assign_zone(la, lo, zones)[0] == "Delhi")
    clat = np.array([x["lat"] for x in sites_osm]); clon = np.array([x["lon"] for x in sites_osm]); cand_kind = [x["kind"] for x in sites_osm]
    cand_xy = np.array([to_km(a, b) for a, b in zip(clat, clon)]); cand = np.arange(len(sites_osm))
    print("using", len(cand), "real OSM candidate sites:", {k: cand_kind.count(k) for k in set(cand_kind)})
else:
    ilon = np.round((cells[:, 1] - cells[:, 1].min()) / 0.00833).astype(int); ilat = np.round((cells[:, 0] - cells[:, 0].min()) / 0.00833).astype(int)
    cand = np.where((ilon % 2 == 0) & (ilat % 2 == 0))[0]; cand_xy = cxy[cand]; clat = cells[cand, 0]; clon = cells[cand, 1]
    print("no OSM candidate file found, using", len(cand), "grid candidates")
base = sum(SPLIT.values()); ev = {"light": EV_TOTAL * (SPLIT["2W"] + SPLIT["3W"]) / base, "car": EV_TOTAL * SPLIT["4W"] / base}

S_J = sample_headroom_kw(len(cand))        # SYNTHETIC transformer headroom per candidate site (A-GRID-1, seed 7)
def dist(a, b): return np.sqrt((a[:, None, 0] - b[None, :, 0]) ** 2 + (a[:, None, 1] - b[None, :, 1]) ** 2)
D_ex, D_cand = dist(cxy, sxy), dist(cxy, cand_xy)
out = {"setup": {"existing_scale": round(SCALE, 2), "candidate_sites": int(len(cand)), "candidate_type": "real OSM sites (metro/mall/fuel/parking)" if cand_kind else "2 km grid", "existing_stations": len(st),
                 "transformer_headroom": grid_meta(), "note": "INDICATIVE. Load parameters are assumptions (same as run_queue.py)."}, "groups": {}}
sites_rows = []; chosen = {}
for g, p in G.items():
    kcap = max_plugs_for_transformer(S_J, p["plug_kw"])           # most plugs each candidate's (synthetic) transformer allows
    if p["kmax"]: kcap = np.minimum(kcap, p["kmax"])
    K = int(kcap.max())
    e = ev[g] * demand_share(cells[:, 0], cells[:, 1], cells[:, 2], group=g) * p["sessions"] * PEAK * p["s"] / 60.0
    share_g = np.array([float(r["share_light"] if g == "light" else r["share_car"]) for r in st])
    cap_ex = np.array([amax_frac(c, p["s"]) if c > 0 else 0.0 for c in pts * share_g * SC])
    W_ex = band_weight(D_ex, p["reach"]); W_c = band_weight(D_cand, p["reach"])
    tab = [amax(k, p["s"]) for k in range(0, K + 1)]
    base_served = evaluate(e, W_ex, cap_ex)
    rows = {"max_plugs_per_new_site": K, "total_peak_load_erlangs": round(float(e.sum()), 1),
            "existing_capacity_erlangs": round(float(cap_ex.sum()), 1), "served_share_no_new_plugs": round(base_served, 3), "budgets": {}}
    for B in p["budgets"]:
        t0 = time.time(); plugs, info = solve_siting(e, W_ex, cap_ex, W_c, tab, B, kmax_site=kcap)
        def score(pl): return evaluate(e, np.hstack([W_ex, W_c]), np.concatenate([cap_ex, [tab[min(int(x), K)] for x in pl]]))
        b2 = baseline_demand_proportional(e, W_c, B, kcap); b3 = baseline_uncovered_greedy(e, W_ex, W_c, B, kcap)
        rows["budgets"][str(B)] = {"VANTAGE_milp": round(score(plugs), 3), "B2_demand_proportional": round(score(b2), 3),
                                   "B3_uncovered_greedy": round(score(b3), 3), "sites_used": int((plugs > 0).sum()),
                                   "plugs_used": int(plugs.sum()), "solver": str(info["status"])[:60], "seconds": round(time.time() - t0, 1)}
        chosen[(g, B)] = plugs
    out["groups"][g] = rows
    for B in p["budgets"]:
        plugs = chosen[(g, B)]
        for j in np.nonzero(plugs)[0]:
            sites_rows.append([g, B, round(float(clat[j]), 5), round(float(clon[j]), 5), int(plugs[j]), (cand_kind[j] if cand_kind else "grid")])
(ROOT / "outputs").mkdir(exist_ok=True)
json.dump(out, open(ROOT / "outputs/optimize_delhi_summary.json", "w"), indent=2); print(json.dumps(out, indent=2))
with open(ROOT / "outputs/optimize_delhi_sites.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["group", "budget_plugs", "lat", "lon", "new_plugs", "site_kind"]); w.writerows(sites_rows)
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 6), dpi=130)
    for a, g in zip(ax, G):
        mid = G[g]["budgets"][1]; pl = chosen[(g, mid)]
        a.scatter(cells[:, 1], cells[:, 0], c="#eeeeee", s=24, marker="s")
        a.scatter([float(r["lon"]) for r in st], [float(r["lat"]) for r in st], s=12, c="#555555", label="known stations")
        j = np.nonzero(pl)[0]
        a.scatter(clon[j], clat[j], s=25 * pl[j], c="#d62728", alpha=.8, label=f"recommended (size = plugs), budget {mid}")
        a.set_title(("Slow AC + swap (2W, 3W)" if g == "light" else "Fast DC (cars)")); a.set_xticks([]); a.set_yticks([]); a.legend(fontsize=8, loc="lower left")
    fig.suptitle("VANTAGE recommended new charge points, Delhi: INDICATIVE (grid-cell candidates, what-if registry)")
    plt.tight_layout(); plt.savefig(ROOT / "outputs/optimize_delhi_map.png"); print("map saved")
except ImportError:
    print("matplotlib missing")
