"""Usage: python scripts/build_state_shapes.py      Writes data/app/state_shapes.json
Plain-language: the national map in the web app needs the OUTLINE of every state. The outlines already sit in
data/raw/national/Admin2.shp (DataMeet, used for putting stations into states). This script copies them, makes them
much simpler (fewer points, about 2-3 km detail) and saves a small file the browser can draw.
Names are matched to the state names in data/app/national.json. Nothing is invented: shapes come from the DataMeet file."""
import json, re, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.national.shp import read_dbf, read_polygons
N = ROOT / "data/raw/national"; TOL = 0.025          # degrees, about 2.8 km
def norm(s): return re.sub(r"[^a-z]", "", s.lower().replace("&", "and").replace("islands", "island").replace("the ", ""))

ALIAS = {"Andaman & Nicobar": "Andaman & Nicobar Island", "Dadra and Nagar Haveli and Daman and Diu": "UT of DNH and DD"}   # shapefile spelling -> national.json spelling

def dp(pts, tol):
    """Douglas-Peucker line simplification (iterative, numpy)."""
    n = len(pts)
    if n <= 4: return pts
    keep = np.zeros(n, bool); keep[0] = keep[-1] = True; stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1: continue
        p, q = pts[a], pts[b]; seg = pts[a + 1:b] - p; d = q - p; L = float(np.hypot(*d))
        dist = np.hypot(*(seg.T)) if L == 0 else np.abs(d[0] * seg[:, 1] - d[1] * seg[:, 0]) / L
        k = int(np.argmax(dist))
        if dist[k] > tol: m = a + 1 + k; keep[m] = True; stack += [(a, m), (m, b)]
    return pts[keep]

def area(r): x, y = r[:, 0], r[:, 1]; return abs(float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))) / 2

names = [r["ST_NM"] for r in read_dbf(N / "Admin2.dbf")]; shapes = read_polygons(N / "Admin2.shp")
nat = json.load(open(ROOT / "data/app/national.json"))["states"]; byk = {norm(s["state"]): s["state"] for s in nat}
out = []; unmatched = []; tot = 0
for nm, sh in zip(names, shapes):
    if sh is None: continue
    rings = sorted(sh["rings"], key=area, reverse=True); keep = []
    for k, r in enumerate(rings):
        if k == 0 or area(r) > 0.01 or (len(rings) > 0 and sum(area(x) for x in rings) < 0.5):   # small island states keep their islands
            s = dp(np.asarray(r, float), TOL)
            if len(s) >= 4: keep.append([[round(float(x), 2), round(float(y), 2)] for x, y in s])
    name = byk.get(norm(nm)) or ALIAS.get(nm)
    if name is None: unmatched.append(nm); name = nm
    tot += sum(len(r) for r in keep); out.append({"state": name, "rings": keep})
(ROOT / "data/app").mkdir(exist_ok=True)
json.dump({"source": "DataMeet Admin2 state outlines, simplified to about 2.8 km (display only)", "tolerance_deg": TOL, "states": out},
          open(ROOT / "data/app/state_shapes.json", "w"), separators=(",", ":"))
size = (ROOT / "data/app/state_shapes.json").stat().st_size
print(f"{len(out)} states, {tot} points, {size/1024:.0f} KB. Not matched to national.json names: {unmatched or 'none'}")
missing = [s["state"] for s in nat if s["state"] not in {o['state'] for o in out}]
print("national.json states with no outline:", missing or "none")
