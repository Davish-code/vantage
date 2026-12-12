"""Usage: python scripts/run_poi.py     Writes data/app/poi.json   (needs data/raw/pois/poi_points.json from process_osm_xml.py)
PLACES-OF-INTEREST DEMAND CHECK. Plain-language: demand follows people AND places. We move the weight w of places from 0 (residents only) to 0.5 and
report how much of the peak demand is served TODAY (no new plugs) and how much of the demand sits in the busiest 5% of cells."""
import csv, json, sys, pathlib, time
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.adequacy.e2sfca import band_weight, to_km
from vantage.optimize.candidates import load_candidates
from vantage.params import WMAX_MIN
from vantage.params import GROUPS, PEAK_SHARE as PEAK, CF_INF
from vantage.grid.headroom import sample_headroom_kw, meta as grid_meta
from vantage.optimize.siting import (amax, amax_frac, max_plugs_for_transformer, evaluate, solve_siting,
                                     baseline_demand_proportional, baseline_uncovered_greedy,
                                     baseline_mop_grid, baseline_queue_aware_greedy)

SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else (1919 - 6) / 151   # official Delhi stations minus the 6 NDMC sites (a complete list, never scaled), over the 151 known non-NDMC Delhi rows
EV_TOTAL = 476964.0; SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}
G = GROUPS
zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    lat, lon = float(r["lat"]), float(r["lon"])
    if assign_zone(lat, lon, zones)[0] == "Delhi": cells.append((lat, lon, float(r["pop"])))
cells = np.array(cells); share = demand_share(cells[:, 0], cells[:, 1], cells[:, 2]); cxy = np.array([to_km(a, b) for a, b, _ in cells])
st = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in st]); pts = np.array([float(r["points"]) for r in st])
SC = np.array([1.0 if r["sources"] == "ndmc_pdf" else SCALE for r in st])   # NDMC rows are a complete official list: scale 1
# candidate sites: real OSM sites if the file exists, else every second cell (about 2 km apart)
CAND_FILE = ROOT / "data/raw/candidates/delhi_sites_osm.json"
cand_kind = None
if CAND_FILE.exists():
    sites_osm = load_candidates(CAND_FILE, lambda la, lo: assign_zone(la, lo, zones)[0] == "Delhi")
    clat = np.array([x["lat"] for x in sites_osm]); clon = np.array([x["lon"] for x in sites_osm]); cand_kind = [x["kind"] for x in sites_osm]
    cand_xy = np.array([to_km(a, b) for a, b in zip(clat, clon)]); cand = np.arange(len(sites_osm))
    print("using", len(cand), "real OSM candidate sites:", {k: cand_kind.count(k) for k in set(cand_kind)})
else:
    ilon = np.round((cells[:, 1] - cells[:, 1].min()) / 0.00833).astype(int); ilat = np.round((cells[:, 0] - cells[:, 0].min()) / 0.00833).astype(int)
    cand = np.where((ilon % 2 == 0) & (ilat % 2 == 0))[0]; cand_xy = cxy[cand]; clat = cells[cand, 0]; clon = cells[cand, 1]
    print("no OSM candidate file found, using", len(cand), "grid candidates")
base = sum(SPLIT.values()); ev = {"light": EV_TOTAL * (SPLIT["2W"] + SPLIT["3W"]) / base, "car": EV_TOTAL * SPLIT["4W"] / base}

S_J = sample_headroom_kw(len(cand))        # SYNTHETIC transformer headroom per candidate site (A-GRID-1, seed 7)
def dist(a, b): return np.sqrt((a[:, None, 0] - b[None, :, 0]) ** 2 + (a[:, None, 1] - b[None, :, 1]) ** 2)
D_ex, D_cand = dist(cxy, sxy), dist(cxy, cand_xy)


import vantage.demand_blend as D
if not D.POI_FILE.exists(): sys.exit(print("no places file yet (run scripts/process_osm_xml.py): skipping") or 0)
cnt = json.load(open(D.POI_FILE))["counts"]; out = {"w_values": [0.0, 0.15, 0.3, 0.5], "places_used": cnt, "assumption": "A-POI-1 weight w = 0.30 (range 0-0.5); hotels count half (A-POI-2)", "groups": {}}
for g, p in G.items():
    share_g = np.array([float(r["share_light"] if g == "light" else r["share_car"]) for r in st])
    cap_ex = np.array([amax_frac(c, p["s"]) if c > 0 else 0.0 for c in pts * share_g * SC]); W_ex = band_weight(D_ex, p["reach"]); rows = []
    for w in out["w_values"]:
        sh = D.demand_share(cells[:, 0], cells[:, 1], cells[:, 2], weight=w); e = ev[g] * sh * p["sessions"] * PEAK * p["s"] / 60.0
        top = np.sort(sh)[::-1][: max(1, int(0.05 * len(sh)))].sum()
        rows.append({"w": w, "peak_demand_served_today": round(float(evaluate(e, W_ex, cap_ex)), 3), "demand_in_top5pct_cells": round(float(top), 3)})
    out["groups"][g] = rows; print(g, rows)
json.dump(out, open(ROOT / "data/app/poi.json", "w"), indent=1)
