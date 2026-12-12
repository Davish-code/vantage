"""Usage: python scripts/run_home.py     Writes data/app/home.json
HOME-CHARGING ADJUSTMENT. Plain-language: if more people can charge at home, fewer need the public network.
We split the existing public-charging share phi into: need (share of vehicles that need a charge on a day) x (1 - home_access).
The split is chosen so today's phi is unchanged (light 0.5 x 0.5 = 0.25; car 0.3 x 0.33 = 0.10): same results as before, but now you can move home access.
Then we recompute 'peak demand served' TODAY (no new plugs) as home access changes. All values ASSUMED (A-HOME-*), ranges shown."""
import csv, json, sys, pathlib, time
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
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


HOME0 = {"light": 0.50, "car": 0.667}      # A-HOME-L / A-HOME-C: share of owners with a home or work charger today (ASSUMED; no official figure)
NEED = {"light": 0.50, "car": 0.30}         # A-NEED-L / A-NEED-C: share of vehicles that need a charge on a given day (ASSUMED)
out = {"assumptions": {"A-HOME": HOME0, "A-NEED": NEED, "kind": "ASSUMED; chosen so need x (1-home) equals the existing phi", "check_phi": {g: round(NEED[g] * (1 - HOME0[g]), 3) for g in NEED}}, "groups": {}}
for g, p in G.items():
    share_g = np.array([float(r["share_light"] if g == "light" else r["share_car"]) for r in st])
    cap_ex = np.array([amax_frac(c, p["s"]) if c > 0 else 0.0 for c in pts * share_g * SC])
    W_ex = band_weight(D_ex, p["reach"]); rows = []
    for h in (0.2, 0.35, 0.5, 0.65, 0.8, 0.9):
        m = (1 - h) / (1 - HOME0[g]); e = ev[g] * demand_share(cells[:, 0], cells[:, 1], cells[:, 2], group=g) * p["sessions"] * m * PEAK * p["s"] / 60.0
        rows.append({"home_access": h, "public_load_vs_baseline": round(m, 2), "peak_demand_served_today": round(float(evaluate(e, W_ex, cap_ex)), 3)})
    out["groups"][g] = {"label": "2W/3W slow AC + swap" if g == "light" else "Cars fast DC", "baseline_home_access": HOME0[g], "rows": rows}
    print(g, rows)
json.dump(out, open(ROOT / "data/app/home.json", "w"), indent=1)
