"""LIVE OPTIMIZER (Round 1: 'run the optimizer on demand, solve in under 60 s').
Plain-language: the website calls this with a group (2W/3W slow or cars fast) and a budget (plugs, or money in crore rupees);
we build the Delhi problem once (cached), solve the MILP, and return the sites with the same judge used everywhere else.
Rupee figures are ASSUMPTIONS (C-COST-1/2), same as scripts/run_cost_aware.py."""
import csv, time, pathlib, threading
import numpy as np
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.params import GROUPS, PEAK_SHARE, CIRCUITY
from vantage.grid.headroom import sample_headroom_kw
from vantage.adequacy.e2sfca import band_weight, to_km
from vantage.optimize.candidates import load_candidates
from vantage.optimize.siting import (amax, amax_frac, max_plugs_for_transformer, evaluate, solve_siting,
                                     baseline_demand_proportional, baseline_uncovered_greedy)
ROOT = pathlib.Path(__file__).resolve().parents[3]
from vantage.params import PLUG_INR, TRENCH_INR, PLUG_RANGE_INR, COST_SOURCE   # C-COST-1/2 (see params.py)
SCALE = (1919 - 6) / 151; EV_TOTAL = 476964.0; SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}
_cache = {}; _lock = threading.Lock()

def _build(network=False, stress=1.0):
    zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
    cells = np.array([(float(r["lat"]), float(r["lon"]), float(r["pop"])) for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv"))
                      if assign_zone(float(r["lat"]), float(r["lon"]), zones)[0] == "Delhi"])
    cxy = np.array([to_km(a, b) for a, b, _ in cells])
    st = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
    sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in st]); pts = np.array([float(r["points"]) for r in st])
    SC = np.array([1.0 if r["sources"] == "ndmc_pdf" else SCALE for r in st])
    sites = load_candidates(ROOT / "data/raw/candidates/delhi_sites_osm.json", lambda la, lo: assign_zone(la, lo, zones)[0] == "Delhi")
    kinds = [x["kind"] for x in sites]; cxy2 = np.array([to_km(x["lat"], x["lon"]) for x in sites])
    base = sum(SPLIT.values()); ev = {"light": EV_TOTAL * (SPLIT["2W"] + SPLIT["3W"]) / base, "car": EV_TOTAL * SPLIT["4W"] / base}
    S_J = sample_headroom_kw(len(sites), stress=stress)   # stress=0.5 -> 'tight grid' what-if (A-GRID-1)
    dist = lambda a, b: np.sqrt((a[:, None, 0] - b[None, :, 0]) ** 2 + (a[:, None, 1] - b[None, :, 1]) ** 2)
    D_ex, D_c = dist(cxy, sxy), dist(cxy, cxy2); reach_scale = 1.0
    if network:        # ROAD-NETWORK MODE: real road km from the OSM graph; reach = 10 min x 24 km/h = 4.0 km on the road itself (no 1.3 guess)
        from vantage.network.roadnet import RoadNet
        net = RoadNet.load(ROOT / "data/raw/pois/road_graph.npz"); lim = 1.05 * max(p["reach"] for p in GROUPS.values()) * CIRCUITY
        cl = (cells[:, 0], cells[:, 1])
        D_ex = net.distance_matrix(cl, (np.array([float(r["lat"]) for r in st]), np.array([float(r["lon"]) for r in st])), lim)
        D_c = net.distance_matrix(cl, (np.array([x["lat"] for x in sites]), np.array([x["lon"] for x in sites])), lim)
    ctx = {"sites": sites, "kinds": kinds, "trench": np.array([TRENCH_INR.get(k, TRENCH_INR["grid"]) for k in kinds], float), "groups": {}}
    reach = lambda p: p["reach"] * (CIRCUITY if network else 1.0)     # same time budget, measured along the road (light 3.08 -> 4.0 km, cars 5 -> 6.5 km)
    for g, p in GROUPS.items():
        kcap = max_plugs_for_transformer(S_J, p["plug_kw"])
        if p["kmax"]: kcap = np.minimum(kcap, p["kmax"])
        K = int(kcap.max()); e = ev[g] * demand_share(cells[:, 0], cells[:, 1], cells[:, 2], group=g) * p["sessions"] * PEAK_SHARE * p["s"] / 60.0
        share_g = np.array([float(r["share_light"] if g == "light" else r["share_car"]) for r in st])
        cap_ex = np.array([amax_frac(c, p["s"]) if c > 0 else 0.0 for c in pts * share_g * SC])
        ctx["groups"][g] = dict(kcap=kcap, K=K, e=e, cap_ex=cap_ex, W_ex=band_weight(D_ex, reach(p)), W_c=band_weight(D_c, reach(p)), tab=[amax(k, p["s"]) for k in range(K + 1)])
    return ctx

def context(network=False, stress=1.0):
    key = (bool(network), round(float(stress), 2))
    with _lock:
        if key not in _cache: _cache[key] = _build(*key)
    return _cache[key]

def optimize(group="light", plugs=300, crore=None, time_limit=50, network=False, stress=1.0):
    """plugs = plug budget; or crore = money budget (then trenching per site is inside the cost). Returns a plain dict."""
    c = context(network, stress); g = c["groups"][group]; e, W_ex, W_c, tab, kcap, K, cap_ex = g["e"], g["W_ex"], g["W_c"], g["tab"], g["kcap"], g["K"], g["cap_ex"]
    score = lambda pl: evaluate(e, np.hstack([W_ex, W_c]), np.concatenate([cap_ex, [tab[min(int(x), K)] for x in pl]]))
    t0 = time.time()
    if crore:
        pl, info = solve_siting(e, W_ex, cap_ex, W_c, tab, float(crore) * 1e7, time_limit=time_limit, kmax_site=kcap, plug_cost=PLUG_INR[group], site_cost=c["trench"]); mode = "money"
    else:
        pl, info = solve_siting(e, W_ex, cap_ex, W_c, tab, int(plugs), time_limit=time_limit, kmax_site=kcap); mode = "plugs"
    sec = time.time() - t0; n = int(plugs) if not crore else int(pl.sum())
    b2 = baseline_demand_proportional(e, W_c, n, kcap); b3 = baseline_uncovered_greedy(e, W_ex, W_c, n, kcap)
    cost = float((pl * PLUG_INR[group]).sum() + c["trench"][pl > 0].sum())
    return {"group": group, "mode": mode, "budget": float(crore) if crore else int(plugs), "served_now": round(evaluate(e, W_ex, cap_ex), 3), "served_after": round(score(pl), 3),
            "rule_demand_proportional": round(score(b2), 3), "rule_uncovered_greedy": round(score(b3), 3), "plugs": int(pl.sum()), "sites_used": int((pl > 0).sum()),
            "cost_crore": round(cost / 1e7, 2), "distance_mode": "road network" if network else "straight line x 1.3", "headroom": "tight grid (x%.2g)" % stress if stress != 1.0 else "central (A-GRID-1)", "seconds": round(sec, 1), "within_60s": sec <= 60, "solver": str(info["status"])[:60],
            "sites": [{"lat": round(c["sites"][j]["lat"], 5), "lon": round(c["sites"][j]["lon"], 5), "plugs": int(pl[j]), "kind": c["kinds"][j]} for j in np.nonzero(pl)[0]],
            "note": "INDICATIVE. What-if full official network; synthetic transformer headroom (A-GRID-1); plug prices from the BRPL booklet 2023, site/trenching costs assumed."}
