"""Load raw charger files (OSM GeoJSON from Overpass, OpenChargeMap JSON) into one common record format.

Common record (dict): source, source_id, name, operator, lat, lon, state, points, max_kw, swap, status,
last_checked, licence.  Nothing is dropped here; cleaning happens in registry/resolve.py.
"""
import json
from pathlib import Path


def _num(x):
    try:
        return float(str(x).split(";")[0])
    except (TypeError, ValueError):
        return None


def load_osm_geojson(path):
    out = []
    for f in json.load(open(path, encoding="utf-8"))["features"]:
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"][:2]
        kws = [_num(v) for k, v in p.items() if k.startswith("socket:") and k.endswith(":output")]
        kws = [k for k in kws if k]
        text = (p.get("name", "") + p.get("fixme", "") + p.get("description", "")).lower()
        out.append(dict(
            source="osm", source_id=f["id"], name=p.get("name", ""), operator=p.get("operator") or p.get("brand") or "",
            lat=lat, lon=lon, state="", points=_num(p.get("capacity")), max_kw=max(kws) if kws else None,
            swap=p.get("charging_station:battery_swapping") == "yes" or "swap" in text,
            status="disused" if ("disused:amenity" in p or p.get("access") == "no") else "",
            last_checked=p.get("check_date", ""), licence="ODbL"))
    return out


def load_ocm_json(path):
    out = []
    for c in json.load(open(path, encoding="utf-8")):
        a = c["AddressInfo"]
        conns = c.get("Connections") or []
        pts = c.get("NumberOfPoints") or sum((x.get("Quantity") or 1) for x in conns) or None
        kws = [x["PowerKW"] for x in conns if x.get("PowerKW")]
        out.append(dict(
            source="ocm", source_id=str(c["ID"]), name=a.get("Title") or "", operator=(c.get("OperatorInfo") or {}).get("Title", ""),
            lat=a["Latitude"], lon=a["Longitude"], state=(a.get("StateOrProvince") or "").strip(), points=pts,
            max_kw=max(kws) if kws else None, swap=False, status=(c.get("StatusType") or {}).get("Title", ""),
            last_checked=(c.get("DateLastVerified") or "")[:10], licence="CC BY 4.0"))
    return out


def load_all(raw_dir):
    raw_dir = Path(raw_dir)
    rows = []
    for p in sorted(raw_dir.glob("*osm*.geojson")):
        rows += load_osm_geojson(p)
    for p in sorted(raw_dir.glob("*ocm*.json")):
        rows += load_ocm_json(p)
    # the same OSM/OCM record can appear in overlapping exports (e.g. Delhi file inside the NCR file): keep one
    seen, out = set(), []
    for r in rows:
        k = (r["source"], r["source_id"])
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out
