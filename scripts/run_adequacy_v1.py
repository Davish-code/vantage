"""Usage: python scripts/run_adequacy_v1.py
Delhi adequacy using the classified registry (registry_v1_classified.csv): each station's points
count for cars / for 2W+3W according to share_car / share_light (observed 1/0, rule 0.9/0.1,
model = probability, no information = 0.5/0.5). Compares with the old all-unknown-50/50 result.
Run scripts/classify_unknown.py first. Writes outputs/adequacy_v1_compare.json
"""
import csv, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.registry.zones import load_zones, assign_zone
from vantage.adequacy.e2sfca import access, to_km

EV_TOTAL = 476964.0; SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}; R_LIGHT, R_CAR = 3.0, 5.0
zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    lat, lon = float(r["lat"]), float(r["lon"])
    if assign_zone(lat, lon, zones)[0] == "Delhi": cells.append((lat, lon, float(r["pop"])))
cells = np.array(cells); share = cells[:, 2] / cells[:, 2].sum(); cxy = np.array([to_km(a, b) for a, b, _ in cells])
st = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in st]); pts = np.array([float(r["points"]) for r in st])
base = sum(SPLIT.values()); ev_l = EV_TOTAL * (SPLIT["2W"] + SPLIT["3W"]) / base; ev_f = EV_TOTAL * SPLIT["4W"] / base

def zero_share(A, dem): return round(100 * dem[A <= 1e-9].sum() / dem.sum(), 1)
def run(cap_l, cap_f):
    A_l = access(cxy, ev_l * share, sxy, cap_l, R_LIGHT); A_f = access(cxy, ev_f * share, sxy, cap_f, R_CAR)
    return {"light_pct_no_charger_in_reach": zero_share(A_l, ev_l * share), "car_pct_no_fast_in_reach": zero_share(A_f, ev_f * share),
            "light_pts_per_1000EV": round(float((A_l * share).sum()), 2), "fast_pts_per_1000EV": round(float((A_f * share).sum()), 2)}
old_l = np.array([p if r["cls"] in ("swap", "ac_slow") else p * .5 if r["cls"] == "unknown" else 0 for p, r in zip(pts, st)])
old_f = np.array([p if r["cls"] == "dc_fast" else p * .5 if r["cls"] == "unknown" else 0 for p, r in zip(pts, st)])
new_l = np.array([p * float(r["share_light"]) for p, r in zip(pts, st)]); new_f = np.array([p * float(r["share_car"]) for p, r in zip(pts, st)])
res = {"before_all_unknown_50_50": run(old_l, old_f), "after_classified": run(new_l, new_f)}
json.dump(res, open(ROOT / "outputs" / "adequacy_v1_compare.json", "w"), indent=2); print(json.dumps(res, indent=2))
