"""Usage: python scripts/run_trust.py   (after run_cai.py)
TRUST LAYER. Gives every Delhi map cell a grade and a plain reason.
  grade 2 DECISION-GRADE : the verdict (CAI<1 or not) does not flip when we change the shaky inputs
                           (hidden stations x0.6/x1.4, demand x0.5/x2) AND the cell has >= 500 residents.
  grade 1 INDICATIVE     : the verdict flips under at least one change, very few residents, or NO known station within 6 km
                           (then 'under-served' could just be missing data).
  grade 0 LOW CONFIDENCE : outside Delhi (NCR extension: no official station count, EV rate borrowed).
Also writes a per-district table (drill-down). Writes data/app/trust.json"""
import csv, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.registry.districts import load_districts, assign_district
from vantage.adequacy.e2sfca import to_km
from vantage.adequacy.cai import cai
from vantage.params import GROUPS as G, PEAK_SHARE
ZONES = ["Delhi", "Gurugram", "Faridabad", "Noida", "Ghaziabad"]
SCALE = (1919 - 6) / 151; DELHI_EV = 476964.0; SPLIT = {"light": 211189 + 190397, "car": 66726}; TOT = sum(SPLIT.values())
zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson"); dist = load_districts(ROOT / "data/raw/districts/export.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    la, lo = float(r["lat"]), float(r["lon"]); z = assign_zone(la, lo, zones)[0]
    if z in ZONES: cells.append((la, lo, float(r["pop"]), ZONES.index(z)))
cells = np.array(cells); P = cells[:, 2]; zi = cells[:, 3].astype(int); N = len(cells); D = zi == 0
cxy = np.array([to_km(a, b) for a, b, _, _ in cells])
reg = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in reg]); pts = np.array([float(r["points"]) for r in reg])
SC = np.array([1.0 if r["sources"] == "ndmc_pdf" else SCALE for r in reg])
grade = np.zeros(N, int); why = [""] * N; res = {}
for g, p in G.items():
    shr = np.array([float(r["share_" + g]) for r in reg]); base_e = DELHI_EV * SPLIT[g] / TOT * demand_share(cells[D, 0], cells[D, 1], P[D], group=g) * p["sessions"] * PEAK_SHARE * p["s"] / 60.0
    ok = None; verdicts = []
    for sk in (0.6, 1.0, 1.4):
        for dk in (0.5, 1.0, 2.0):
            c = cai(cxy[D], base_e * dk, sxy, pts * shr * SC * (np.where(SC == 1.0, 1.0, sk)), p["reach"], p["s"]); verdicts.append(c < 1)
    V = np.array(verdicts); res[g] = V.all(0) | (~V).all(0)      # True = same verdict in all 9 variants
near = np.array([np.sqrt(((sxy - c) ** 2).sum(1)).min() for c in cxy[D]]); evid = near <= 6.0   # a known station within 6 km
stable = res["light"] & res["car"]; idx = np.where(D)[0]; pop_ok = P[D] >= 500
for j, i in enumerate(idx):
    if not evid[j]: grade[i] = 1; why[i] = "no known station within 6 km: cannot tell a real gap from missing data"
    elif stable[j] and pop_ok[j]: grade[i] = 2; why[i] = "verdict unchanged in all 9 stress cases"
    else: grade[i] = 1; why[i] = ("few residents (<500)" if not pop_ok[j] else "verdict flips if hidden stations or demand change")
for i in np.where(~D)[0]: why[i] = "NCR extension: no official station count, EV rate borrowed from Delhi"
# districts
dn = [assign_district(float(a), float(b), dist)[0] for a, b, *_ in cells[D]]; rows = {}
for j, n in enumerate(dn):
    r = rows.setdefault(n, {"cells": 0, "pop": 0.0, "decision_pop": 0.0, "stations_known": 0})
    r["cells"] += 1; r["pop"] += P[D][j]; r["decision_pop"] += P[D][j] * (grade[idx[j]] == 2)
for s in reg:
    n = assign_district(float(s["lat"]), float(s["lon"]), dist)[0]
    if n in rows: rows[n]["stations_known"] += 1
cai_j = json.load(open(ROOT / "data/app/cai.json"))["cells"]
for n in rows:
    m = np.array([x == n for x in dn]); pm = P[D][m]
    for g in G:
        v = np.array(cai_j[f"{g}_wi"])[D][m]; rows[n][f"{g}_cai_median"] = round(float(np.median(v)), 2); rows[n][f"{g}_pct_pop_cai_lt1"] = round(100 * float(pm[v < 1].sum() / pm.sum()), 1)
    rows[n]["pct_pop_decision_grade"] = round(100 * rows[n].pop("decision_pop") / rows[n]["pop"], 1); rows[n]["pop"] = round(rows[n]["pop"])
out = {"grade": grade.tolist(), "legend": {"2": "decision-grade", "1": "indicative", "0": "low confidence (NCR)"}, "districts": rows,
       "share_delhi_pop_decision_grade_pct": round(100 * float(P[grade == 2].sum() / P[D].sum()), 1), "reasons": sorted(set(why) - {""}),
       "test": "9 stress cases = hidden-station scale x0.6/1/1.4 times demand x0.5/1/2, both vehicle groups must agree"}
json.dump(out, open(ROOT / "data/app/trust.json", "w"), separators=(",", ":"))
print(out["share_delhi_pop_decision_grade_pct"], "% of Delhi residents in decision-grade cells"); print(json.dumps(rows, indent=0)[:900])
