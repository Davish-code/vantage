"""Usage: python scripts/run_cost_aware.py   (after run_optimize.py; needs the same data)
COST-AWARE PLAN (Round 1: trenching inside the option cost). Question: for the SAME rupee spend, does choosing sites by
total cost (plugs + cable/civil work at that site) serve more EVs than counting plugs only?
Step 1: take the plug-count plan (VANTAGE, middle budget) and price it with C-COST-1/2.
Step 2: re-solve with the budget in rupees (site cost per candidate by site type) -> cost-aware plan.
Both are scored by the same evaluator. Writes data/app/costaware.json.  RUPEES ARE ASSUMPTIONS (C-COST-*)."""
import csv, json, sys, pathlib, time
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.params import GROUPS, PEAK_SHARE as PEAK
from vantage.grid.headroom import sample_headroom_kw
from vantage.adequacy.e2sfca import band_weight, to_km
from vantage.optimize.candidates import load_candidates
from vantage.optimize.siting import amax, amax_frac, max_plugs_for_transformer, evaluate, solve_siting
from vantage.params import PLUG_INR, TRENCH_INR, PLUG_RANGE_INR, COST_SOURCE   # C-COST-1/2 (see params.py)
SCALE = (1919 - 6) / 151; EV_TOTAL = 476964.0; SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}
zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = np.array([(float(r["lat"]), float(r["lon"]), float(r["pop"])) for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv"))
                  if assign_zone(float(r["lat"]), float(r["lon"]), zones)[0] == "Delhi"])
cxy = np.array([to_km(a, b) for a, b, _ in cells])
st = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in st]); pts = np.array([float(r["points"]) for r in st])
SC = np.array([1.0 if r["sources"] == "ndmc_pdf" else SCALE for r in st])
sites_osm = load_candidates(ROOT / "data/raw/candidates/delhi_sites_osm.json", lambda la, lo: assign_zone(la, lo, zones)[0] == "Delhi")
kinds = [x["kind"] for x in sites_osm]; cand_xy = np.array([to_km(x["lat"], x["lon"]) for x in sites_osm])
trench = np.array([TRENCH_INR.get(k, TRENCH_INR["grid"]) for k in kinds], float)
base = sum(SPLIT.values()); ev = {"light": EV_TOTAL * (SPLIT["2W"] + SPLIT["3W"]) / base, "car": EV_TOTAL * SPLIT["4W"] / base}
S_J = sample_headroom_kw(len(sites_osm))
dist = lambda a, b: np.sqrt((a[:, None, 0] - b[None, :, 0]) ** 2 + (a[:, None, 1] - b[None, :, 1]) ** 2)
D_ex, D_cand = dist(cxy, sxy), dist(cxy, cand_xy)
out = {"note": "Same rupee spend, two ways to plan. " + COST_SOURCE, "groups": {}}
for g, p in GROUPS.items():
    kcap = max_plugs_for_transformer(S_J, p["plug_kw"])
    if p["kmax"]: kcap = np.minimum(kcap, p["kmax"])
    K = int(kcap.max())
    e = ev[g] * demand_share(cells[:, 0], cells[:, 1], cells[:, 2], group=g) * p["sessions"] * PEAK * p["s"] / 60.0
    share_g = np.array([float(r["share_light"] if g == "light" else r["share_car"]) for r in st])
    cap_ex = np.array([amax_frac(c, p["s"]) if c > 0 else 0.0 for c in pts * share_g * SC])
    W_ex = band_weight(D_ex, p["reach"]); W_c = band_weight(D_cand, p["reach"]); tab = [amax(k, p["s"]) for k in range(0, K + 1)]
    score = lambda pl: evaluate(e, np.hstack([W_ex, W_c]), np.concatenate([cap_ex, [tab[min(int(x), K)] for x in pl]]))
    cost = lambda pl: float((pl * PLUG_INR[g]).sum() + trench[pl > 0].sum())
    out["groups"][g] = {"budgets": {}, "served_no_new": round(evaluate(e, W_ex, cap_ex), 3)}
    for B in p["budgets"]:
        t0 = time.time(); pl1, _ = solve_siting(e, W_ex, cap_ex, W_c, tab, B, kmax_site=kcap); rs = cost(pl1)
        pl2, info = solve_siting(e, W_ex, cap_ex, W_c, tab, rs, kmax_site=kcap, plug_cost=PLUG_INR[g], site_cost=trench)
        out["groups"][g]["budgets"][str(B)] = {"spend_cr": round(rs / 1e7, 2),
            "plug_count_plan": {"served": round(score(pl1), 3), "sites": int((pl1 > 0).sum()), "plugs": int(pl1.sum()), "cost_cr": round(cost(pl1) / 1e7, 2)},
            "cost_aware_plan": {"served": round(score(pl2), 3), "sites": int((pl2 > 0).sum()), "plugs": int(pl2.sum()), "cost_cr": round(cost(pl2) / 1e7, 2)},
            "seconds": round(time.time() - t0, 1)}
        print(g, B, out["groups"][g]["budgets"][str(B)])
json.dump(out, open(ROOT / "data/app/costaware.json", "w"), indent=1); print("wrote data/app/costaware.json")
