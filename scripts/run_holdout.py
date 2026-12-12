"""Usage: python scripts/run_holdout.py   (after run_cai.py)
HOLD-OUT CHECK of the adequacy index. Hide 30% of the known Delhi stations, recompute CAI from the other 70%,
then ask: do the hidden (real) stations sit in places the index calls under-served (CAI<1)?
If the index carries signal, hidden stations should be 'enriched' in under-served cells compared with
population-weighted random places. Enrichment 1.0 = no signal. 200 random splits. Writes data/app/holdout.json"""
import csv, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.adequacy.e2sfca import to_km
from vantage.adequacy.cai import cai
from vantage.params import GROUPS as G, PEAK_SHARE
DELHI_EV = 476964.0; SPLIT = {"light": (211189 + 190397), "car": 66726}; TOT = sum(SPLIT.values())
zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cl = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    la, lo = float(r["lat"]), float(r["lon"])
    if assign_zone(la, lo, zones)[0] == "Delhi": cl.append((la, lo, float(r["pop"])))
cl = np.array(cl); P = cl[:, 2]; cxy = np.array([to_km(a, b) for a, b, _ in cl])
reg = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
nd = np.array([r["sources"] == "ndmc_pdf" for r in reg]); reg = [r for r, n in zip(reg, nd) if not n]  # NDMC list is complete: not part of the test
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in reg]); pts = np.array([float(r["points"]) for r in reg])
n = len(reg); rng = np.random.default_rng(11); out = {"n_known_stations": n, "hide_share": 0.3, "splits": 200, "groups": {}}
for g, p in G.items():
    shr = np.array([float(r["share_" + g]) for r in reg]); e = DELHI_EV * SPLIT[g] / TOT * demand_share(cl[:, 0], cl[:, 1], P, group=g) * p["sessions"] * PEAK_SHARE * p["s"] / 60.0
    # nearest cell of each station
    cell_of = np.array([np.argmin(((cxy - s) ** 2).sum(1)) for s in sxy]); enr, hid_u, base_u = [], [], []
    for _ in range(200):
        hide = rng.choice(n, int(round(0.3 * n)), replace=False); keep = np.setdiff1d(np.arange(n), hide)
        scale = (1919 - 6) / 151 / 0.7
        c = cai(cxy, e, sxy[keep], pts[keep] * shr[keep] * scale, p["reach"], p["s"])
        under = c < 1
        h = under[cell_of[hide]].mean(); b = float((P * under).sum() / P.sum())   # population-weighted share of under-served places
        hid_u.append(h); base_u.append(b); enr.append(h / b if b > 0 else np.nan)
    out["groups"][g] = {"hidden_in_underserved_pct": round(100 * float(np.mean(hid_u)), 1), "population_in_underserved_pct": round(100 * float(np.mean(base_u)), 1),
                        "enrichment": round(float(np.nanmean(enr)), 2), "enrichment_p5_p95": [round(float(np.nanpercentile(enr, 5)), 2), round(float(np.nanpercentile(enr, 95)), 2)]}
pc = np.array([P[np.argmin(((cxy - s) ** 2).sum(1))] for s in sxy])
out["demand_check"] = {"median_pop_in_station_cells": round(float(np.median(pc))), "median_pop_all_cells": round(float(np.median(P))),
                       "share_of_stations_in_top_third_populated_cells_pct": round(100 * float((pc >= np.percentile(P, 66.7)).mean()), 1)}
out["reading"] = ("RESULT: enrichment is below 1. Real stations cluster, so a hidden station usually has neighbours that already cover its cell; "
                  "this test therefore CANNOT confirm under-served flags and we do not claim it does. What it does show (demand_check): real stations "
                  "sit in more populated cells, so the demand layer points the right way. Under-served flags stay INDICATIVE.")
json.dump(out, open(ROOT / "data/app/holdout.json", "w"), indent=1); print(json.dumps(out, indent=1))
