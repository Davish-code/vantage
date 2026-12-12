"""Usage: python scripts/run_sensitivity.py [existing_scale]
One-at-a-time sensitivity (Round 1 report: 'every result is shown over a +-50% range'; 'sensitivity on all priors').
For each assumption we move it to a low and a high value, keep everything else at the central value, and record for each vehicle group:
  - share of peak demand sitting in cells with CAI < 1 today (what-if full network)
  - share of peak demand served now, and after the VANTAGE MILP and the best simple rule (B4) at one mid budget (light 300, car 90 plugs)
Writes data/app/sensitivity.json. Takes about 15 minutes. INDICATIVE (transformer headroom is SYNTHETIC)."""
import csv, json, sys, pathlib, time, copy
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



from vantage.params import GROUPS, PEAK_SHARE, CS2, CF_INF, WMAX_MIN, HEADROOM
from vantage.adequacy.cai import cai, underserved_share
TL = 20
MID = {"light": 300, "car": 90}
CASES = [("base", "Central values", {}),
         ("phi_lo", "Charging use x0.5 (phi)", {"phi": 0.5}), ("phi_hi", "Charging use x1.5 (phi)", {"phi": 1.5}),
         ("pi_lo", "Peak-hour share 0.08", {"pi": 0.08}), ("pi_hi", "Peak-hour share 0.12", {"pi": 0.12}),
         ("s_lo", "Session length 15 min", {"s": 15}), ("s_hi", "Session length 45 min", {"s": 45}),
         ("cs_lo", "Charging-time variability Cs2 0.25", {"cs2": 0.25}), ("cs_hi", "Plain M/M/c (Cs2 1.0)", {"cs2": 1.0}),
         ("w_lo", "Longest wait 10 min", {"wmax": 10.0}), ("w_hi", "Longest wait 20 min", {"wmax": 20.0}),
         ("cf_lo", "CF-inf 0.5", {"cf": 0.5}), ("cf_hi", "CF-inf 0.8", {"cf": 0.8}),
         ("hr_flat", "Flat 150 kW headroom (first prototype)", {"headroom": "flat"}), ("hr_stress", "Stress: headroom x0.5", {"headroom": "stress"}),
         ("reach_lo", "Short reach (light 2.5 km, car 3.08 km)", {"reach": (2.5, 3.08)}), ("reach_hi", "Long reach (light 3.7 km, car 6 km)", {"reach": (3.7, 6.0)})]
out = {"setup": {"existing_scale": round(SCALE, 2), "budgets": MID, "note": "INDICATIVE one-at-a-time sensitivity; transformer headroom is SYNTHETIC (A-GRID-1)."}, "cases": []}
for cid, label, ov in CASES:
    row = {"id": cid, "label": label, "groups": {}}
    for g, p0 in G.items():
        p = dict(p0); s_min = ov.get("s", p["s"]); cs2 = ov.get("cs2", CS2); wmax = ov.get("wmax", WMAX_MIN); cf = ov.get("cf", CF_INF)
        reach = ov["reach"][0 if g == "light" else 1] if "reach" in ov else p["reach"]
        S = sample_headroom_kw(len(cand), stress=0.5 if ov.get("headroom") == "stress" else 1.0)
        if ov.get("headroom") == "flat": S = np.full(len(cand), 150.0)
        kcap = max_plugs_for_transformer(S, p["plug_kw"], cf)
        if p["kmax"]: kcap = np.minimum(kcap, p["kmax"])
        K = max(int(kcap.max()), 1)
        share_g = np.array([float(r["share_light"] if g == "light" else r["share_car"]) for r in st])
        e = ev[g] * demand_share(cells[:, 0], cells[:, 1], cells[:, 2], group=g) * p["sessions"] * ov.get("phi", 1.0) * ov.get("pi", PEAK) * s_min / 60.0
        cap_ex = np.array([amax_frac(c, s_min, wmax, cs2) if c > 0 else 0.0 for c in pts * share_g * SC])
        W_ex = band_weight(D_ex, reach); W_c = band_weight(D_cand, reach); tab = [amax(k, s_min, wmax, cs2) for k in range(0, K + 1)]
        now = evaluate(e, W_ex, cap_ex)
        under = underserved_share(cai(cxy, e, sxy, pts * share_g * SC, reach, s_min, wmax, cs2), e)
        B = MID[g]; t0 = time.time()
        pl, info = solve_siting(e, W_ex, cap_ex, W_c, tab, B, time_limit=TL, kmax_site=kcap)
        def score(pl): return evaluate(e, np.hstack([W_ex, W_c]), np.concatenate([cap_ex, [tab[min(int(v), K)] for v in pl]]))
        b4 = score(baseline_queue_aware_greedy(e, W_ex, cap_ex, W_c, tab, B, kmax_site=kcap))
        row["groups"][g] = {"pct_demand_underserved_now": round(100 * under, 1), "served_now": round(now, 3), "vantage": round(score(pl), 3), "B4": round(b4, 3),
                            "mean_max_plugs_per_site": round(float(kcap.mean()), 2), "total_erlangs": round(float(e.sum()), 1)}
    out["cases"].append(row); print(cid, {g: (v["pct_demand_underserved_now"], v["served_now"], v["vantage"], v["B4"]) for g, v in row["groups"].items()}, f"{time.time()-t0:.0f}s", flush=True)
json.dump(out, open(ROOT / "data/app/sensitivity.json", "w"), separators=(",", ":")); print("saved")
