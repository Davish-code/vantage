"""Usage: python scripts/run_adequacy_ncr.py
Adequacy for all five NCR zones under two EV scenarios (low / high).
Delhi = VAHAN observed (core). Faridabad = VAHAN HR-51 observed. Gurugram, Noida,
Ghaziabad = SCENARIO (their RTO counts were not available): low = Faridabad's observed
EVs per 1,000 people; high = half of Delhi's EVs per 1,000 people.
Writes outputs/adequacy_ncr_summary.json and outputs/adequacy_map_ncr_{low,high}.png
"""
import csv, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.registry.zones import load_zones, assign_zone
from vantage.adequacy.e2sfca import access, to_km

ZONES = ["Delhi", "Gurugram", "Faridabad", "Noida", "Ghaziabad"]
DELHI_EV = 476964.0
DELHI_SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}
FBD_EV = 4013.0                               # VAHAN HR-51, active
FBD_SPLIT = {"2W": 2852, "3W": 0, "4W": 1161}
UNKNOWN_WEIGHT, R_LIGHT, R_CAR = 0.5, 3.0, 5.0

zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    lat, lon = float(r["lat"]), float(r["lon"])
    z = assign_zone(lat, lon, zones)[0]
    if z in ZONES:
        cells.append((lat, lon, float(r["pop"]), ZONES.index(z)))
cells = np.array(cells); P, zi = cells[:, 2], cells[:, 3].astype(int)
cxy = np.array([to_km(a, b) for a, b, _, _ in cells])
zpop = {z: P[zi == i].sum() for i, z in enumerate(ZONES)}

st = list(csv.DictReader(open(ROOT / "data/interim/registry_v0.csv")))   # all 209, incl. border/outside
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in st])
pts = np.array([float(r["points"]) for r in st]); cls = [r["cls"] for r in st]
cap_l = np.array([p if c in ("swap", "ac_slow") else p * UNKNOWN_WEIGHT if c == "unknown" else 0 for p, c in zip(pts, cls)])
cap_f = np.array([p if c == "dc_fast" else p * UNKNOWN_WEIGHT if c == "unknown" else 0 for p, c in zip(pts, cls)])

def norm(d):
    s = sum(d.values()); return {k: v / s for k, v in d.items()}

def zone_ev(scenario):
    d_rate = DELHI_EV / zpop["Delhi"]; f_rate = FBD_EV / zpop["Faridabad"]
    rate = f_rate if scenario == "low" else 0.5 * d_rate
    ev, basis = {}, {}
    for z in ZONES:
        if z == "Delhi": ev[z], basis[z] = (DELHI_EV, norm(DELHI_SPLIT)), "observed (VAHAN, 23 DL RTOs)"
        elif z == "Faridabad": ev[z], basis[z] = (FBD_EV, norm(FBD_SPLIT)), "observed (VAHAN HR-51)"
        else:
            sp = norm(FBD_SPLIT) if scenario == "low" else norm(DELHI_SPLIT)
            ev[z], basis[z] = (zpop[z] * rate, sp), f"SCENARIO {scenario} ({rate*1000:.1f} EVs per 1,000 people)"
    return ev, basis

out = ROOT / "outputs"; out.mkdir(exist_ok=True)
summary = {"zone_population": {z: round(v) for z, v in zpop.items()}, "scenarios": {}}
for scen in ("low", "high"):
    ev, basis = zone_ev(scen)
    dem_l = np.zeros(len(cells)); dem_f = np.zeros(len(cells))
    for i, z in enumerate(ZONES):
        m = zi == i; sh = P[m] / P[m].sum(); tot, sp = ev[z]
        dem_l[m] = tot * (sp["2W"] + sp["3W"]) * sh; dem_f[m] = tot * sp["4W"] * sh
    A_l = access(cxy, dem_l, sxy, cap_l, R_LIGHT); A_f = access(cxy, dem_f, sxy, cap_f, R_CAR)
    res = {}
    for i, z in enumerate(ZONES):
        m = zi == i
        zl = round(100 * dem_l[m][A_l[m] <= 1e-9].sum() / max(dem_l[m].sum(), 1e-9), 1)
        zf = round(100 * dem_f[m][A_f[m] <= 1e-9].sum() / max(dem_f[m].sum(), 1e-9), 1)
        ml = round(float((A_l[m] * dem_l[m]).sum() / max(dem_l[m].sum(), 1e-9)), 2)
        mf = round(float((A_f[m] * dem_f[m]).sum() / max(dem_f[m].sum(), 1e-9)), 2)
        res[z] = {"evs": round(ev[z][0]), "basis": basis[z],
                  "pct_light_EVs_no_charger_in_reach": zl, "pct_car_EVs_no_fast_charger_in_reach": zf,
                  "light_pts_per_1000EV_avg": ml, "fast_pts_per_1000EV_avg": mf}
    summary["scenarios"][scen] = res
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(13, 6.4), dpi=130)
        for a, A, t in zip(ax, [A_l, A_f], ["Slow AC + swap (2W, 3W)", "Fast DC (cars)"]):
            cap = np.percentile(A[A > 0], 90) if (A > 0).any() else 1
            sc = a.scatter(cells[:, 1], cells[:, 0], c=np.minimum(A, cap), s=11, cmap="viridis", marker="s")
            a.scatter([float(r["lon"]) for r in st], [float(r["lat"]) for r in st], s=9, facecolors="none", edgecolors="red", linewidths=.6)
            a.set_title(t); a.set_xticks([]); a.set_yticks([]); plt.colorbar(sc, ax=a, fraction=.046).set_label("points per 1,000 EVs nearby")
        fig.suptitle(f"VANTAGE adequacy, Delhi-NCR, EV scenario: {scen.upper()}  |  INDICATIVE (Delhi validated core; others low confidence)", fontsize=11)
        plt.tight_layout(); plt.savefig(out / f"adequacy_map_ncr_{scen}.png")
    except ImportError:
        print("matplotlib missing: pip install matplotlib")
json.dump(summary, open(out / "adequacy_ncr_summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2))
