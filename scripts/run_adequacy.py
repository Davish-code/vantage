"""Usage: python scripts/run_adequacy.py [ev_total]
First indicative adequacy map for Delhi. Needs:
  data/interim/registry_v0.csv      (python scripts/build_registry.py)
  data/raw/pop_ncr_1km.csv          (python scripts/clip_worldpop.py ...)
  data/raw/chargers/ncr_boundaries.geojson
Writes to outputs/: adequacy_cells_delhi.csv, adequacy_delhi.json, adequacy_map_delhi.png
"""
import csv, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.registry.zones import load_zones, assign_zone
from vantage.adequacy.e2sfca import access, to_km

EV_TOTAL = float(sys.argv[1]) if len(sys.argv) > 1 else 476964.0   # VAHAN active, Delhi
SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}                  # VAHAN type split, Delhi
UNKNOWN_WEIGHT = 0.5      # assumption: 'unknown'-class station serves each group at half weight
R_LIGHT, R_CAR = 3.0, 5.0 # km reach for 2W/3W and for cars

out = ROOT / "outputs"; out.mkdir(exist_ok=True)
zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    lat, lon = float(r["lat"]), float(r["lon"])
    if assign_zone(lat, lon, zones)[0] == "Delhi":
        cells.append((lat, lon, float(r["pop"])))
cells = np.array(cells); share = cells[:, 2] / cells[:, 2].sum()
cxy = np.array([to_km(a, b) for a, b, _ in cells])

st = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v0.csv")) if r["zone"] == "Delhi"]
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in st])
pts = np.array([float(r["points"]) for r in st]); cls = [r["cls"] for r in st]
cap_l = np.array([p if c in ("swap", "ac_slow") else p * UNKNOWN_WEIGHT if c == "unknown" else 0 for p, c in zip(pts, cls)])
cap_f = np.array([p if c == "dc_fast" else p * UNKNOWN_WEIGHT if c == "unknown" else 0 for p, c in zip(pts, cls)])

base = sum(SPLIT.values())
ev = {k: EV_TOTAL * v / base for k, v in SPLIT.items()}
dem_l, dem_f = (ev["2W"] + ev["3W"]) * share, ev["4W"] * share
A_l = access(cxy, dem_l, sxy, cap_l, R_LIGHT)
A_f = access(cxy, dem_f, sxy, cap_f, R_CAR)

def summ(A, dem):
    return {"ev_share_with_zero_access_pct": round(100 * dem[A <= 1e-9].sum() / dem.sum(), 1),
            "median_pts_per_1000EV": round(float(np.median(A)), 2),
            "mean_pts_per_1000EV_pop_weighted": round(float((A * share).sum()), 2)}

res = {"ev_total": EV_TOTAL, "stations_used": len(st), "points_used": float(pts.sum()),
       "slow_swap_2W3W": summ(A_l, dem_l), "fast_dc_cars": summ(A_f, dem_f),
       "note": "INDICATIVE: registry has ~8% of the official Delhi stations; unknown-class stations count 50%; no home-charging adjustment"}
json.dump(res, open(out / "adequacy_delhi.json", "w"), indent=2); print(json.dumps(res, indent=2))
with open(out / "adequacy_cells_delhi.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["lat", "lon", "pop", "pts_per_1000ev_slow_swap", "pts_per_1000ev_fast"])
    for i in range(len(cells)):
        w.writerow([cells[i, 0], cells[i, 1], round(cells[i, 2]), round(A_l[i], 2), round(A_f[i], 2)])
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 6), dpi=130)
    for a, A, t in zip(ax, [A_l, A_f], ["Slow AC + swap (2W, 3W; 3 km)", "Fast DC (cars; 5 km)"]):
        cap = np.percentile(A[A > 0], 90) if (A > 0).any() else 1
        sc = a.scatter(cells[:, 1], cells[:, 0], c=np.minimum(A, cap), s=26, cmap="viridis", marker="s")
        a.scatter([float(r["lon"]) for r in st], [float(r["lat"]) for r in st], s=14, facecolors="none", edgecolors="red", linewidths=.8)
        a.set_title(t); a.set_xticks([]); a.set_yticks([]); plt.colorbar(sc, ax=a, fraction=.046).set_label("points per 1,000 EVs nearby")
    fig.suptitle("VANTAGE adequacy map, Delhi: INDICATIVE"); plt.tight_layout(); plt.savefig(out / "adequacy_map_delhi.png")
    print("map saved:", out / "adequacy_map_delhi.png")
except ImportError:
    print("matplotlib not installed: pip install matplotlib (map skipped)")
