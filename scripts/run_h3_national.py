"""Usage: python scripts/run_h3_national.py     (pip install h3 first; after build_national.py)   Writes data/app/hex_national.json
NATIONAL H3 LAYER (Round 1: H3 resolution 6-7 nationally, 8 in cities). Puts every OpenChargeMap India station on H3 hexagons at resolution 6
(edge about 3.2 km) and 7 (edge about 1.2 km): stations, charge points and fast points per hexagon. Population per hexagon needs the national
WorldPop file (not downloaded yet), so this layer carries SUPPLY ONLY; the demand side stays at Delhi 1 km cells until that file is added."""
import json, pathlib, sys, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
try: import h3
except ImportError: sys.exit("h3 is not installed: pip install h3")
cell = (lambda la, lo, r: h3.latlng_to_cell(la, lo, r)) if hasattr(h3, "latlng_to_cell") else (lambda la, lo, r: h3.geo_to_h3(la, lo, r))
ocm = json.load(open(ROOT / "data/raw/national/ocm_india.json")); out = {}
for r in (6, 7):
    a = collections.defaultdict(lambda: [0, 0, 0])
    for p in ocm:
        v = a[cell(p["lat"], p["lon"], r)]; v[0] += 1; v[1] += p["points"]; v[2] += p["points"] if p["fast"] else 0
    out[f"res{r}"] = [{"h3": k, "stations": v[0], "points": v[1], "fast_points": v[2]} for k, v in a.items()]
    print("resolution", r, ":", len(a), "hexagons with a station")
out["note"] = "Supply side only (OpenChargeMap, incomplete). National population per hexagon needs WorldPop India (not yet loaded)."
json.dump(out, open(ROOT / "data/app/hex_national.json", "w"), separators=(",", ":"))
