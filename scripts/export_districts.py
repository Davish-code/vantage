"""Usage: python scripts/export_districts.py   -> data/app/districts.json (13 Delhi districts, outlines for the map; OSM, ODbL)"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.registry.districts import load_districts
def thin(ring, tol=0.0004):                      # drop points closer than ~40 m to the last kept point
    out = [ring[0]]
    for p in ring[1:-1]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > tol: out.append(p)
    return out + [ring[-1]]
d = [{"name": n, "ring": [[round(p[1], 4), round(p[0], 4)] for p in thin(r[0])]} for n, r in load_districts(ROOT / "data/raw/districts/export.geojson")]
json.dump({"source": "OpenStreetMap contributors (ODbL), admin_level 5 relations", "districts": d}, open(ROOT / "data/app/districts.json", "w"), separators=(",", ":"))
print(len(d), "districts,", sum(len(x["ring"]) for x in d), "points")
