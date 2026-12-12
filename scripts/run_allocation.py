"""Usage: python scripts/run_allocation.py [existing_scale]
PM E-DRIVE style allocation planner (Round 1 report, section 3.4): given a plug budget, fill the planning blocks
one small step at a time, always where the demand-weighted gain in CAI (capped at 1) per plug is largest.
Planning blocks are 4 x 4 km squares cut by the 13 real Delhi district boundaries (OSM), so every block belongs to exactly one district
and the result is also reported per district.
Existing network = known Delhi stations x existing_scale (what-if full network, same as the optimizer).
Because the method is greedy, a smaller budget is always the first part of a bigger one, so the app slider just
reads a checkpoint. Writes data/app/allocation.json. INDICATIVE.
"""
import csv, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.registry.districts import load_districts, assign_district, DELHI_DISTRICTS
from vantage.adequacy.e2sfca import band_weight, to_km
from vantage.adequacy.cai import a_star
from vantage.params import WMAX_MIN, PEAK_SHARE

SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else (1919 - 6) / 151   # official Delhi stations minus the 6 NDMC sites (a complete list, never scaled), over the 151 known non-NDMC Delhi rows
EV_TOTAL = 476964.0; SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}
from vantage.params import GROUPS
G = {"light": dict(GROUPS["light"], step=10, budget=3000, label="2W/3W slow AC + swap", national=48400),
     "car":   dict(GROUPS["car"], step=5,  budget=600,  label="Cars fast DC", national=22100)}
BLOCK_KM = 4.0
districts = load_districts(ROOT / "data/raw/districts/export.geojson")
zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    lat, lon = float(r["lat"]), float(r["lon"])
    if assign_zone(lat, lon, zones)[0] == "Delhi": cells.append((lat, lon, float(r["pop"])))
cell_dist = [assign_district(a, b, districts)[0] for a, b, _ in cells]
cells = np.array(cells); share = demand_share(cells[:, 0], cells[:, 1], cells[:, 2]); cxy = np.array([to_km(a, b) for a, b, _ in cells])
st = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in st]); pts = np.array([float(r["points"]) for r in st])
SC = np.array([1.0 if r["sources"] == "ndmc_pdf" else SCALE for r in st])   # NDMC rows are a complete official list: scale 1
base = sum(SPLIT.values()); ev = {"light": EV_TOTAL * (SPLIT["2W"] + SPLIT["3W"]) / base, "car": EV_TOTAL * SPLIT["4W"] / base}
bx = np.floor((cxy[:, 0] - cxy[:, 0].min()) / BLOCK_KM).astype(int); by = np.floor((cxy[:, 1] - cxy[:, 1].min()) / BLOCK_KM).astype(int)
keys = sorted(set(zip(cell_dist, bx.tolist(), by.tolist()))); bidx = {k: i for i, k in enumerate(keys)}; blk = np.array([bidx[k] for k in zip(cell_dist, bx.tolist(), by.tolist())]); NB = len(keys)
# block site = the cell nearest to the block's demand-weighted centre
cen = np.zeros((NB, 2)); sel = np.zeros(NB, int)
for b in range(NB):
    m = np.nonzero(blk == b)[0]; w = cells[m, 2]; c = (cxy[m] * w[:, None]).sum(0) / w.sum()
    sel[b] = m[np.argmin(((cxy[m] - c) ** 2).sum(1))]
bxy = cxy[sel]; blat, blon = cells[sel, 0], cells[sel, 1]
dist = lambda a, b: np.sqrt((a[:, None, 0] - b[None, :, 0]) ** 2 + (a[:, None, 1] - b[None, :, 1]) ** 2)
out = {"setup": {"existing_scale": round(SCALE, 2), "block_km": BLOCK_KM, "districts": len(districts), "blocks": NB, "wmax_min": WMAX_MIN,
                 "note": "INDICATIVE. Blocks are 4x4 km squares cut by the 13 real district boundaries; what-if full existing network; greedy by CAI gain per plug.",
                 "pm_edrive_national": {"e-4W fast": 22100, "e-bus": 1800, "e-2W/3W": 48400}}, "groups": {}}
for g, p in G.items():
    As = a_star(p["s"]); e = ev[g] * demand_share(cells[:, 0], cells[:, 1], cells[:, 2], group=g) * p["sessions"] * PEAK_SHARE * p["s"] / 60.0
    W_ex = band_weight(dist(cxy, sxy), p["reach"]); W_b = band_weight(dist(cxy, bxy), p["reach"])
    share_g = np.array([float(r["share_light"] if g == "light" else r["share_car"]) for r in st]); cap_ex = pts * share_g * SC
    x = np.zeros(NB)
    def cai_all(x):
        W = np.hstack([W_ex, W_b]); cap = np.concatenate([cap_ex, x]); catch = (W * e[:, None]).sum(0)
        R = np.where(catch > 0, cap / np.maximum(catch, 1e-12), 0.0); return (W * R[None, :]).sum(1) / As
    def obj(c): return float((e * np.minimum(c, 1.0)).sum())
    c0 = cai_all(x); cur = obj(c0); steps = int(p["budget"] / p["step"]); ck = sorted(set(int(round(i)) for i in np.linspace(0, steps, 11)))
    snaps = {0: x.copy()}
    for t in range(1, steps + 1):
        best, bg = -1, -1.0
        for b in range(NB):
            x[b] += p["step"]; gain = obj(cai_all(x)) - cur; x[b] -= p["step"]
            if gain > bg: bg, best = gain, b
        x[best] += p["step"]; cur += bg
        if t in ck: snaps[t] = x.copy()
    blocks = [{"id": f"B{b+1:02d}", "lat": round(float(blat[b]), 5), "lon": round(float(blon[b]), 5),
               "district": keys[b][0], "demand_share_pct": round(100 * float(e[blk == b].sum() / e.sum()), 1),
               "cai_before_demand_weighted": round(float((c0[blk == b] * e[blk == b]).sum() / e[blk == b].sum()), 2)} for b in range(NB)]
    cps = []
    for t in sorted(snaps):
        xs = snaps[t]; c = cai_all(xs)
        cps.append({"plugs": int(t * p["step"]), "allocation": [int(v) for v in xs],
                    "pct_demand_underserved": round(100 * float(e[c < 1].sum() / e.sum()), 1),
                    "avg_capped_cai": round(obj(c) / float(e.sum()), 3)})
        dd = {}
        for d in DELHI_DISTRICTS:
            m = np.array([keys[blk[i]][0] == d for i in range(len(blk))])
            if not m.any(): continue
            dd[d] = {"plugs": int(sum(xs[b] for b in range(NB) if keys[b][0] == d)), "demand_share_pct": round(100 * float(e[m].sum() / e.sum()), 1),
                     "pct_demand_underserved": round(100 * float(e[m & (c < 1)].sum() / max(e[m].sum(), 1e-12)), 1), "avg_capped_cai": round(float((np.minimum(c, 1)[m] * e[m]).sum() / max(e[m].sum(), 1e-12)), 3)}
        cps[-1]["districts"] = dd
    out["groups"][g] = {"label": p["label"], "national_pm_edrive_plugs": p["national"], "A_star": round(As, 3), "blocks": blocks, "checkpoints": cps}
    print(g, [(c["plugs"], c["pct_demand_underserved"]) for c in cps], flush=True)
for g in out["groups"]:                                   # per-block CAI after, at each checkpoint
    pass
json.dump(out, open(ROOT / "data/app/allocation.json", "w"), separators=(",", ":")); print("saved")
