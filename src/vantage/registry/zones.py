"""Assign each station to a study zone using polygons from an Overpass GeoJSON export (pure Python, no GIS library).

Zone order matters: a point is given to the first zone that contains it. Delhi is the validated core zone;
the others are the NCR extension zone (lower confidence)."""
import json

ZONES = [("Delhi", "4", "core"), ("Gurugram", "5", "extension"), ("Faridabad", "5", "extension"),
         ("Ghaziabad", "5", "extension"), ("Noida", "8", "extension")]


def _inside(x, y, rings):
    """Ray casting; first ring is the outer boundary, later rings are holes."""
    res = False
    for k, ring in enumerate(rings):
        c = False
        n = len(ring)
        for i in range(n):
            x1, y1 = ring[i][:2]
            x2, y2 = ring[(i + 1) % n][:2]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        if k == 0:
            res = c
        elif c:
            res = False
    return res


def load_zones(path):
    polys = {}
    for f in json.load(open(path, encoding="utf-8"))["features"]:
        p = f["properties"]
        if f["geometry"]["type"] == "Polygon":
            polys[(p.get("name"), p.get("admin_level"))] = f["geometry"]["coordinates"]
    return [(n, role, polys[(n, lvl)]) for n, lvl, role in ZONES if (n, lvl) in polys]


def assign_zone(lat, lon, zones):
    for name, role, rings in zones:
        if _inside(lon, lat, rings):
            return name, role
    return "outside", "none"
