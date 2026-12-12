"""Usage: python scripts/run_scenarios.py [existing_scale]
Scenario grid for the app sliders: for each vehicle group, charging-use level (0.5x, 1x, 2x the baseline
sessions per EV) and plug budget, solve the siting MILP and compare with the two simple rules.
Also builds a "why here" card for every recommended site.
Writes data/app/scenarios.json (used by the app). Takes about 10-15 minutes. INDICATIVE.
Same inputs as run_optimize.py (it needs the same files).
"""
import csv, json, sys, pathlib, time
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.adequacy.e2sfca import band_weight, to_km
from vantage.optimize.candidates import load_candidates
from vantage.params import WMAX_MIN
from vantage.params import GROUPS, PEAK_SHARE as PEAK, CF_INF
from vantage.grid.headroom import sample_headroom_kw, meta as grid_meta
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

INTENS = [0.5, 1.0, 2.0]
TL = 30
app = ROOT / "data" / "app"; app.mkdir(parents=True, exist_ok=True)
res = {"setup": {"existing_scale": round(SCALE, 2), "candidate_sites": int(len(cand)), "transformer_headroom": grid_meta(),
                 "candidate_type": "real OSM sites (metro/mall/fuel/parking)" if cand_kind else "2 km grid",
                 "intensities": INTENS, "wmax_min": WMAX_MIN, "note": "INDICATIVE. Load parameters are assumptions; intensity multiplies sessions per EV per day."}, "groups": {}}
dnear = dist(cand_xy, sxy).min(axis=1) if len(sxy) else np.full(len(cand), 99.0)
for g, p in G.items():
    kcap = max_plugs_for_transformer(S_J, p["plug_kw"])           # most plugs each candidate's (synthetic) transformer allows
    if p["kmax"]: kcap = np.minimum(kcap, p["kmax"])
    K = int(kcap.max())
    share_g = np.array([float(r["share_light"] if g == "light" else r["share_car"]) for r in st])
    cap_ex = np.array([amax_frac(c, p["s"]) if c > 0 else 0.0 for c in pts * share_g * SC])
    W_ex = band_weight(D_ex, p["reach"]); W_c = band_weight(D_cand, p["reach"]); tab = [amax(k, p["s"]) for k in range(0, K + 1)]
    no_exist = (W_ex.sum(axis=1) <= 1e-9)                      # cells with no known station in reach
    res["groups"][g] = {"label": "2W/3W slow AC + swap" if g == "light" else "Cars fast DC", "budgets": p["budgets"], "max_plugs": K, "runs": {}}
    for m in INTENS:
        e = ev[g] * demand_share(cells[:, 0], cells[:, 1], cells[:, 2], group=g) * p["sessions"] * m * PEAK * p["s"] / 60.0
        now = evaluate(e, W_ex, cap_ex)
        for B in p["budgets"]:
            t0 = time.time(); plugs, info = solve_siting(e, W_ex, cap_ex, W_c, tab, B, time_limit=TL, kmax_site=kcap)
            def score(pl): return evaluate(e, np.hstack([W_ex, W_c]), np.concatenate([cap_ex, [tab[min(int(x), K)] for x in pl]]))
            b2 = baseline_demand_proportional(e, W_c, B, kcap); b3 = baseline_uncovered_greedy(e, W_ex, W_c, B, kcap)
            sites = []
            for j in np.nonzero(plugs)[0]:
                reach = W_c[:, j] > 0; dem = float(e[reach].sum()); unc = float(e[reach & no_exist].sum())
                x = int(plugs[j]); cf = CF_INF + (1 - CF_INF) / x if x else 0
                sites.append({"lat": round(float(clat[j]), 5), "lon": round(float(clon[j]), 5), "plugs": x, "kind": cand_kind[j] if cand_kind else "grid",
                              "demand_erlang": round(dem, 2), "share_of_group_demand_pct": round(100 * dem / e.sum(), 2),
                              "pct_demand_without_any_station": round(100 * unc / dem, 0) if dem > 0 else 0,
                              "nearest_known_station_km": round(float(dnear[j]), 2),
                              "grid_load_kw": round(x * p["plug_kw"] * cf, 0), "grid_limit_kw": round(float(S_J[j])), "grid_is_synthetic": True,
                              "design_note": f"{x} plugs carry up to {tab[x]:.1f} Erlangs at <={WMAX_MIN:.0f} min mean wait"})
            res["groups"][g]["runs"][f"{m}_{B}"] = {"intensity": m, "budget": B, "now": round(now, 3), "vantage": round(score(plugs), 3),
                "rule_demand": round(score(b2), 3), "rule_uncovered": round(score(b3), 3), "plugs_used": int(plugs.sum()),
                "solver": str(info["status"])[:40], "sites": sorted(sites, key=lambda z: -z["demand_erlang"])}
            print(g, m, B, res["groups"][g]["runs"][f"{m}_{B}"]["vantage"], f"{time.time()-t0:.0f}s", flush=True)
json.dump(res, open(app / "scenarios.json", "w"), separators=(",", ":")); print("saved", app / "scenarios.json")
