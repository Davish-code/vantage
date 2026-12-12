"""The 13 Delhi districts (OSM relations, admin_level 5) from an Overpass GeoJSON export.
Plain-language: tell which district a map point is in. Points that fall in a tiny gap between polygons go to the nearest district centre."""
import json
from vantage.registry.zones import _inside

DELHI_DISTRICTS = ["Outer North Delhi", "Old Delhi", "Central North Delhi", "North West Delhi", "West Delhi", "South West Delhi", "Central Delhi",
                   "New Delhi", "North Delhi", "North East Delhi", "East Delhi", "South East Delhi", "South Delhi"]

def load_districts(path):
    out = {}
    for f in json.load(open(path, encoding="utf-8"))["features"]:
        n = f["properties"].get("name")
        if f["geometry"]["type"] == "Polygon" and n in DELHI_DISTRICTS:
            out[n] = f["geometry"]["coordinates"]
    return [(n, out[n]) for n in DELHI_DISTRICTS if n in out]

def centroid(rings):
    r = rings[0]; return sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)

def assign_district(lat, lon, districts):
    for n, rings in districts:
        if _inside(lon, lat, rings): return n, True
    best = min(districts, key=lambda d: (centroid(d[1])[0] - lon) ** 2 + (centroid(d[1])[1] - lat) ** 2)
    return best[0], False
