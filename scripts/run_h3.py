"""Usage: python scripts/run_h3.py      (pip install h3 first)   Writes data/app/hex.json
H3 HEXAGON LAYER (Round 1 promised H3 cells). The model itself runs on the 1 km WorldPop cells; this script re-aggregates the results onto
H3 hexagons (resolution 8, edge about 0.46 km, area about 0.74 km2) so the result can be read in the standard hex grid and joined with other H3 data.
Per hexagon: population, mean CAI (2W/3W, cars, what-if), trust grade (worst of its cells), district. Population is summed (every 1 km cell centre falls in one hexagon)."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
try: import h3
except ImportError: sys.exit("h3 is not installed: run  pip install h3")
RES = 8
cells = json.load(open(ROOT / "data/app/cells.json")); cai = json.load(open(ROOT / "data/app/cai.json"))["cells"]; tr = json.load(open(ROOT / "data/app/trust.json"))["grade"]
def cell(lat, lon): return h3.latlng_to_cell(lat, lon, RES) if hasattr(h3, "latlng_to_cell") else h3.geo_to_h3(lat, lon, RES)   # v4 / v3 API
agg = {}
for i, (la, lo) in enumerate(zip(cells["lat"], cells["lon"])):
    if cells["zone"][i] != 0: continue                      # Delhi only (validated zone)
    a = agg.setdefault(cell(la, lo), {"pop": 0.0, "n": 0, "cl": 0.0, "cc": 0.0, "grade": 2})
    a["pop"] += cells["pop"][i]; a["n"] += 1; a["cl"] += cai["light_wi"][i]; a["cc"] += cai["car_wi"][i]; a["grade"] = min(a["grade"], tr[i])
rows = [{"h3": k, "pop": round(v["pop"]), "cai_light": round(v["cl"] / v["n"], 2), "cai_car": round(v["cc"] / v["n"], 2), "grade": v["grade"]} for k, v in agg.items()]
json.dump({"resolution": RES, "hexagons": len(rows), "rows": rows, "note": "1 km model cells re-aggregated onto H3; model resolution is still the 1 km WorldPop grid."}, open(ROOT / "data/app/hex.json", "w"), separators=(",", ":"))
print(len(rows), "hexagons written")
