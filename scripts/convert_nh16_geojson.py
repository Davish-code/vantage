"""Usage: python scripts/convert_nh16_geojson.py path\\to\\export.geojson
Turns an Overpass-Turbo GeoJSON export of the NH 16 road (many separate road pieces) into ONE ordered line from the Kolkata end to the Chennai end.
Plain-language: it picks the piece that sits furthest north-east, then keeps joining the nearest piece end (within 3 km), flipping pieces when needed.
Pieces that run in parallel (the other carriageway) are skipped because their start point is already behind us.
Writes data/raw/corridors/nh16_line.json (a point about every 5 km + the measured length). run_corridor_nh16.py uses it automatically if it exists,
and then the 'assumed 1,700 km' and the hand-entered towns are replaced by a MEASURED line. Prints a warning if the length is far from 1,700 km."""
import json, math, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
if len(sys.argv) < 2: sys.exit(__doc__)
OUT = pathlib.Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "data/raw/corridors/nh16_line.json"
def hav(a, b):
    R = 6371.0; p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1]); dp = p2 - p1
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2; return 2 * R * math.asin(math.sqrt(h))
segs = []
for f in json.load(open(sys.argv[1], encoding="utf-8"))["features"]:
    g = f["geometry"]; parts = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]] if g["type"] == "LineString" else []
    for p in parts:
        if len(p) >= 2: segs.append([(c[1], c[0]) for c in p])        # (lat, lon)
if not segs: sys.exit("No LineString features found. Export the road as GeoJSON from Overpass Turbo (way/relation geometry).")
KOL, CHE = (22.5726, 88.3639), (13.0827, 80.2707); ux, uy = CHE[0] - KOL[0], CHE[1] - KOL[1]; nrm = math.hypot(ux, uy)
prog = lambda pt: ((pt[0] - KOL[0]) * ux + (pt[1] - KOL[1]) * uy) / nrm        # progress along Kolkata -> Chennai (degrees-ish)
start = min(segs, key=lambda s: min(prog(s[0]), prog(s[-1])))
if prog(start[-1]) < prog(start[0]): start = start[::-1]
chain = list(start); used = {id(start)}; JOIN_KM = 10.0
while True:
    best = None
    for s in segs:
        if id(s) in used: continue
        for rev in (False, True):
            t = s[::-1] if rev else s; d = hav(chain[-1], t[0])
            if d <= JOIN_KM and prog(t[-1]) > prog(chain[-1]) and (best is None or d < best[0]): best = (d, s, t)
    if not best: break
    used.add(id(best[1])); chain += best[2]
dense_km = sum(hav(a, b) for a, b in zip(chain, chain[1:]))
pts, acc = [chain[0]], 0.0
for a, b in zip(chain, chain[1:]):
    acc += hav(a, b)
    if acc >= 5.0: pts.append(b); acc = 0.0
if pts[-1] != chain[-1]: pts.append(chain[-1])
out = {"source": "OSM export " + pathlib.Path(sys.argv[1]).name, "length_km": round(dense_km, 1), "points": [[round(a, 5), round(b, 5)] for a, b in pts],
       "pieces_used": len(used), "pieces_total": len(segs), "start": list(chain[0]), "end": list(chain[-1])}
OUT.parent.mkdir(parents=True, exist_ok=True); json.dump(out, open(OUT, "w"))
print(f"{len(used)} of {len(segs)} road pieces joined | measured length {dense_km:.0f} km | start {chain[0]} | end {chain[-1]}")
if not 1400 <= dense_km <= 2000: print("WARNING: length is far from the expected ~1,700 km. Pieces may be missing (gaps > 3 km) or the export is not NH 16. Check on a map before using it.")
if hav(chain[0], KOL) > 60 or hav(chain[-1], CHE) > 60: print("WARNING: the line does not start near Kolkata or end near Chennai (within 60 km).")
