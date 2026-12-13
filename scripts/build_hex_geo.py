"""Usage: python scripts/build_hex_geo.py      (pip install h3 first; after run_h3_national.py)   Writes data/app/hex_national_geo.json
Plain-language: hex_national.json lists hexagons by ID only. A browser cannot turn an ID into a shape without a library,
so this script writes the six corner points of every hexagon (lat, lon) so the national map can draw them offline.
Display only: no new numbers, the station counts are copied from hex_national.json."""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
try: import h3
except Exception: print("Install h3 first:  pip install h3"); sys.exit(1)
corners = h3.cell_to_boundary if hasattr(h3, "cell_to_boundary") else h3.h3_to_geo_boundary   # h3 v4 / v3
src = json.load(open(ROOT / "data/app/hex_national.json")); out = {"note": "hexagon corners for display only (lat, lon)"}
for res in ("res6", "res7"):
    rows = []
    for r in src.get(res, []):
        rows.append({"h3": r["h3"], "stations": r["stations"], "points": r["points"], "fast_points": r["fast_points"],
                     "b": [[round(la, 3), round(lo, 3)] for la, lo in corners(r["h3"])]})
    out[res] = rows
json.dump(out, open(ROOT / "data/app/hex_national_geo.json", "w"), separators=(",", ":"))
print({k: len(v) for k, v in out.items() if isinstance(v, list)}, (ROOT / "data/app/hex_national_geo.json").stat().st_size // 1024, "KB")
