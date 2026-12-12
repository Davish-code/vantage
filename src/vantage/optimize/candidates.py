"""Real candidate sites for the optimizer, from an OpenStreetMap (Overpass) JSON file.
Kinds kept: metro stations, malls, fuel stations, parking lots. Private parking is dropped.
Sites are thinned to one per ~600 m cell (metro > mall > fuel > parking) so the optimizer stays fast.
"""
import json, math

PRIORITY = {"metro": 0, "mall": 1, "fuel": 2, "parking": 3}

def kind_of(tags):
    if tags.get("railway") == "station" or tags.get("station") == "subway": return "metro"
    if tags.get("shop") == "mall": return "mall"
    if tags.get("amenity") == "fuel": return "fuel"
    if tags.get("amenity") == "parking": return "parking"
    return None

def load_candidates(path, inside, snap_deg=0.0055):
    """inside(lat, lon) -> bool (e.g. 'is in Delhi'). Returns list of dicts {lat, lon, kind, name}."""
    data = json.load(open(path, encoding="utf-8"))
    best = {}
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        k = kind_of(tags)
        if k is None or tags.get("access") in ("private", "no"): continue
        lat = el.get("lat", (el.get("center") or {}).get("lat")); lon = el.get("lon", (el.get("center") or {}).get("lon"))
        if lat is None or lon is None or not inside(lat, lon): continue
        key = (round(lat / snap_deg), round(lon / snap_deg))
        item = {"lat": lat, "lon": lon, "kind": k, "name": tags.get("name", "")}
        if key not in best or PRIORITY[k] < PRIORITY[best[key]["kind"]]: best[key] = item
    return list(best.values())
