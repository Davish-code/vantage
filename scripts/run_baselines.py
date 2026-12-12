"""Usage: python scripts/run_baselines.py [existing_scale]
Equal-budget comparison on REAL Delhi data (Round 1 report, section 4): same demand, same candidate sites, same judge
(the LP evaluator under the queue-based capacity), same budget for every method, at the baseline charging use.
  B1  Ministry-of-Power style 3 km square rule     B2  follow the demand        B3  cover the uncovered
  B4  queue- and grid-aware greedy (strongest simple baseline)                  VANTAGE  optimiser (MILP)
Ablations (VANTAGE with one idea removed, scored by the same judge):
  no queue model : each plug is assumed to carry a fixed 0.7 Erlang instead of using the pooled Erlang C table
  no grid limit  : sites may exceed the transformer limit (shows how many sites would be infeasible)
Writes data/app/baselines.json and outputs/baselines_delhi.json. Takes about 10 minutes. INDICATIVE.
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
                                     baseline_demand_proportional, baseline_uncovered_greedy,
                                     baseline_mop_grid, baseline_queue_aware_greedy)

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


TL = 30
res = {"setup": {"existing_scale": round(SCALE, 2), "candidate_sites": int(len(cand)), "wmax_min": WMAX_MIN, "charging_use": "1x baseline", "transformer_headroom": grid_meta(),
                 "note": "INDICATIVE. Same judge for every method. B1 puts 2 plugs in each empty 3 km square, most demand first."}, "groups": {}}
for g, p in G.items():
    kcap = max_plugs_for_transformer(S_J, p["plug_kw"])           # most plugs each candidate's (synthetic) transformer allows
    if p["kmax"]: kcap = np.minimum(kcap, p["kmax"])
    K = int(kcap.max())
    share_g = np.array([float(r["share_light"] if g == "light" else r["share_car"]) for r in st])
    cap_ex = np.array([amax_frac(c, p["s"]) if c > 0 else 0.0 for c in pts * share_g * SC])
    W_ex = band_weight(D_ex, p["reach"]); W_c = band_weight(D_cand, p["reach"]); tab = [amax(k, p["s"]) for k in range(0, K + 1)]
    e = ev[g] * demand_share(cells[:, 0], cells[:, 1], cells[:, 2], group=g) * p["sessions"] * PEAK * p["s"] / 60.0; now = evaluate(e, W_ex, cap_ex)
    def score(pl): return evaluate(e, np.hstack([W_ex, W_c]), np.concatenate([cap_ex, [tab[min(int(v), K)] for v in pl]]))
    res["groups"][g] = {"label": "2W/3W slow AC + swap" if g == "light" else "Cars fast DC", "now": round(now, 3), "max_plugs_per_site": K, "budgets": {}}
    for B in p["budgets"]:
        row = {}
        row["B1_mop_3km_rule"] = score(baseline_mop_grid(e, cxy, sxy, cand_xy, B, kcap))
        row["B2_follow_demand"] = score(baseline_demand_proportional(e, W_c, B, kcap))
        row["B3_cover_uncovered"] = score(baseline_uncovered_greedy(e, W_ex, W_c, B, kcap))
        row["B4_queue_grid_greedy"] = score(baseline_queue_aware_greedy(e, W_ex, cap_ex, W_c, tab, B, kmax_site=kcap))
        pl, _ = solve_siting(e, W_ex, cap_ex, W_c, tab, B, time_limit=TL, kmax_site=kcap); row["VANTAGE"] = score(pl)
        naive = [0.7 * k for k in range(0, K + 1)]
        pl2, _ = solve_siting(e, W_ex, cap_ex, W_c, naive, B, time_limit=TL, kmax_site=kcap); row["ablation_no_queue_model"] = score(pl2)
        K2 = K + 4; tab2 = [amax(k, p["s"]) for k in range(0, K2 + 1)]
        pl3, _ = solve_siting(e, W_ex, cap_ex, W_c, tab2, B, time_limit=TL)
        s3 = evaluate(e, np.hstack([W_ex, W_c]), np.concatenate([cap_ex, [tab2[int(v)] for v in pl3]]))
        row["ablation_no_grid_limit"] = s3; row["no_grid_limit_sites_over_limit"] = int((pl3 > kcap).sum()); row["no_grid_limit_sites"] = int((pl3 > 0).sum())
        res["groups"][g]["budgets"][str(B)] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()}
        print(g, B, res["groups"][g]["budgets"][str(B)], flush=True)
json.dump(res, open(ROOT / "data/app/baselines.json", "w"), separators=(",", ":")); json.dump(res, open(ROOT / "outputs/baselines_delhi.json", "w"), indent=1); print("saved")
