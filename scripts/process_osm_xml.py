"""Usage: python scripts/process_osm_xml.py data/raw/osm/NewDelhi.osm.gz
Turns ONE downloaded OpenStreetMap extract (no Overpass needed) into two things, using only the standard library + numpy + scipy:
  1. data/raw/pois/poi_points.json : places that attract cars and bikes (offices, malls/shops, hospitals, colleges, hotels, transit hubs), as [lat, lon, kind]
  2. data/app/circuity.json        : MEASURED road-distance / straight-line ratio from the real drivable road network (replaces the 1.3 guess)
Get the file: open https://download.bbbike.org/osm/bbbike/NewDelhi/ in a browser and download  NewDelhi.osm.gz  (OSM XML, about 100-200 MB).
Takes a few minutes. ODbL: (c) OpenStreetMap contributors."""
import gzip, json, math, random, sys, pathlib
import xml.etree.ElementTree as ET
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
ROOT = pathlib.Path(__file__).resolve().parents[1]
src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else sys.exit(__doc__)
BBOX = (28.40, 76.80, 28.95, 77.40)       # Delhi and a margin
DRIVE = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link", "living_street"}
def kind(t):
    if t.get("office"): return "office"
    if t.get("shop") in ("mall", "supermarket", "department_store") or t.get("amenity") == "marketplace": return "mall"
    if t.get("amenity") in ("hospital", "clinic"): return "hospital"
    if t.get("amenity") in ("college", "university"): return "college"
    if t.get("tourism") in ("hotel", "attraction"): return "hotel"
    if t.get("railway") in ("station",) or t.get("station") == "subway" or t.get("amenity") == "bus_station": return "transit"
    return None
def open_xml(p): return gzip.open(p, "rb") if str(p).endswith(".gz") else open(p, "rb")
nodes, pois, ways = {}, [], []
def inb(la, lo): return BBOX[0] <= la <= BBOX[2] and BBOX[1] <= lo <= BBOX[3]
cur = None
for ev, el in ET.iterparse(open_xml(src), events=("start", "end")):          # one streaming pass; nodes always come before ways in OSM files
    if ev == "end" and el.tag == "node":
        la, lo = float(el.get("lat")), float(el.get("lon"))
        if inb(la, lo):
            nodes[int(el.get("id"))] = (la, lo)
            t = {c.get("k"): c.get("v") for c in el if c.tag == "tag"}
            k = kind(t) if t else None
            if k: pois.append([round(la, 5), round(lo, 5), k])
        el.clear()
    elif ev == "end" and el.tag == "way":
        t = {c.get("k"): c.get("v") for c in el if c.tag == "tag"}; refs = [int(c.get("ref")) for c in el if c.tag == "nd"]
        k = kind(t)
        if t.get("highway") in DRIVE and t.get("access") not in ("private", "no"): ways.append((t.get("highway"), refs))
        elif k:
            pts = [nodes[r] for r in refs if r in nodes]
            if pts: pois.append([round(sum(p[0] for p in pts) / len(pts), 5), round(sum(p[1] for p in pts) / len(pts), 5), k])
        el.clear()
(ROOT / "data/raw/pois").mkdir(parents=True, exist_ok=True)
cnt = {}
for p in pois: cnt[p[2]] = cnt.get(p[2], 0) + 1
json.dump({"points": pois, "counts": cnt, "source": "OpenStreetMap contributors (ODbL), extract " + src.name}, open(ROOT / "data/raw/pois/poi_points.json", "w"), separators=(",", ":"))
print("POIs", cnt)
# road traffic proxy T: road length x class weight, binned to ~500 m
CLS_W = {"motorway": 4, "trunk": 4, "primary": 3, "secondary": 2, "tertiary": 1.5, "unclassified": 0.4, "residential": 0.3, "living_street": 0.2}
def hav0(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1]); dp = p2 - p1
    return 12742 * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))
bins = {}
for hw, refs in ways:
    wgt = CLS_W.get((hw or "").replace("_link", ""), 0.3)
    for a, b in zip(refs, refs[1:]):
        if a in nodes and b in nodes:
            la, lo = (nodes[a][0] + nodes[b][0]) / 2, (nodes[a][1] + nodes[b][1]) / 2; k = (round(la / 0.005), round(lo / 0.005))
            bins[k] = bins.get(k, 0.0) + hav0(nodes[a], nodes[b]) * wgt
rp = [[round(k[0] * 0.005, 4), round(k[1] * 0.005, 4), round(v, 3)] for k, v in bins.items()]
json.dump({"points": rp, "source": "OpenStreetMap contributors (ODbL); weight = road length x class weight (motorway/trunk 4, primary 3, secondary 2, tertiary 1.5, minor 0.2-0.4)"}, open(ROOT / "data/raw/pois/road_points.json", "w"), separators=(",", ":"))
print("road traffic bins", len(rp))
# road graph
idx, rows, cols, w = {}, [], [], []
def hav(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1]); dp = p2 - p1
    return 12742 * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))
for _hw, refs in ways:
    for a, b in zip(refs, refs[1:]):
        if a in nodes and b in nodes:
            for n in (a, b): idx.setdefault(n, len(idx))
            d = hav(nodes[a], nodes[b]); rows += [idx[a], idx[b]]; cols += [idx[b], idx[a]]; w += [d, d]
n = len(idx); print("road nodes", n, "edges", len(w) // 2)
if n < 100: sys.exit("too few road nodes: is this the right file?")
G = coo_matrix((w, (rows, cols)), shape=(n, n)).tocsr(); inv = {v: k for k, v in idx.items()}
# save the graph for network-distance mode (src/vantage/network/roadnet.py)
_inv = np.zeros((n, 2)); [_inv.__setitem__(i, nodes[k]) for k, i in idx.items()]
_u = np.array(rows[0::2]); _v = np.array(cols[0::2]); _l = np.array(w[0::2])
np.savez_compressed(ROOT / "data/raw/pois/road_graph.npz", lat=_inv[:, 0], lon=_inv[:, 1], src=_u, dst=_v, len_km=_l); print("road graph saved:", n, "junctions")
rng = random.Random(5); ids = list(range(n)); ratios = []
for s in rng.sample(ids, min(40, n)):
    dist = dijkstra(G, directed=False, indices=s, limit=12.0)
    near = np.where(np.isfinite(dist) & (dist > 1.0))[0]
    for t in rng.sample(list(near), min(25, len(near))):
        sd = hav(nodes[inv[s]], nodes[inv[int(t)]])
        if sd > 0.8: ratios.append(dist[t] / sd)
r = np.array(ratios)
out = {"pairs": int(len(r)), "median": round(float(np.median(r)), 3), "p10": round(float(np.percentile(r, 10)), 3), "p90": round(float(np.percentile(r, 90)), 3), "assumed_before": 1.3,
       "source": "drivable road graph from OpenStreetMap (ODbL); pairs 1-12 km apart straight-line (>0.8 km)", "use": "set CIRCUITY in src/vantage/params.py to the median; the reach distances change slightly"}
(ROOT / "data/app").mkdir(exist_ok=True); json.dump(out, open(ROOT / "data/app/circuity.json", "w"), indent=1); print(out)
