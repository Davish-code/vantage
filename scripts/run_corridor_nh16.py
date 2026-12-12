"""Usage: python scripts/run_corridor_nh16.py     (after build_national.py)   Writes data/app/corridor_nh16.json
CORRIDOR MODULE 2: NH-16 Kolkata -> Chennai (the highway named in the Round 1 report; about 1,700 km along the east coast).
Same rule as NH-48: a fast charger at least every 25 km, then a queue check per stop.
Known chargers here come from OpenChargeMap (national layer), fast points only, within 2 km of the road line.
HONEST LIMITS: waypoints are hand-entered (approximate line); OpenChargeMap is incomplete, so 'known' stops are a LOWER BOUND and the
number of NEW sites is an UPPER BOUND until official lists replace it; traffic is ASSUMED (C-TRAF-1, check NHAI counts)."""
import json, math, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.adequacy.queue_model import station_ok
from vantage.params import WMAX_MIN, CS2
WP = [("Kolkata", 22.5726, 88.3639), ("Kharagpur", 22.3460, 87.2320), ("Balasore", 21.4934, 86.9330), ("Bhadrak", 21.0545, 86.5150),
      ("Cuttack", 20.4625, 85.8830), ("Bhubaneswar", 20.2961, 85.8245), ("Brahmapur", 19.3150, 84.7941), ("Srikakulam", 18.2949, 83.8938),
      ("Vizianagaram", 18.1067, 83.3956), ("Visakhapatnam", 17.6868, 83.2185), ("Tuni", 17.3570, 82.5480), ("Rajahmundry", 17.0005, 81.8040),
      ("Eluru", 16.7107, 81.0952), ("Vijayawada", 16.5062, 80.6480), ("Guntur", 16.3067, 80.4365), ("Ongole", 15.5057, 80.0499),
      ("Nellore", 14.4426, 79.9865), ("Gudur", 14.1480, 79.8530), ("Sullurpeta", 13.7000, 80.0200), ("Chennai", 13.0827, 80.2707)]
LENGTH_ASSUMED = 1700.0     # C-LEN-1: road length ~1,700 km (assumed from public road records); waypoint legs are scaled to it
OSM_LINE = ROOT / "data/raw/corridors/nh16_line.json"      # made by scripts/convert_nh16_geojson.py from an Overpass export of the real road
MEASURED = OSM_LINE.exists()
if MEASURED:        # real road geometry: replaces the 20 hand-entered towns AND the assumed 1,700 km
    _l = json.load(open(OSM_LINE)); WP = [(f"road pt {i}", la, lo) for i, (la, lo) in enumerate(_l["points"])]; LENGTH_ASSUMED = float(_l["length_km"])
def hav(a, b):
    R = 6371.0; p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1]); dp = p2 - p1
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2; return 2 * R * math.asin(math.sqrt(h))
legs = [hav(a[1:], b[1:]) for a, b in zip(WP, WP[1:])]; CIRC = LENGTH_ASSUMED / sum(legs)
chain = [0.0]
for l in legs: chain.append(chain[-1] + CIRC * l)
L = chain[-1]
def at(km):
    for i in range(len(WP) - 1):
        if chain[i] <= km <= chain[i + 1]:
            t = (km - chain[i]) / (chain[i + 1] - chain[i]); return WP[i][1] + t * (WP[i + 1][1] - WP[i][1]), WP[i][2] + t * (WP[i + 1][2] - WP[i][2])
    return WP[-1][1:]
samp = [(k, *at(k)) for k in np.arange(0, L, 0.5)]
ocm = json.load(open(ROOT / "data/raw/national/ocm_india.json"))
known = []
for p in ocm:
    if not p["fast"]: continue
    d, k = min((hav((p["lat"], p["lon"]), (a, b)), kk) for kk, a, b in samp)
    if d <= 2.0: known.append(round(float(k), 1))
known = sorted(set(known)); MAXGAP = 25.0; pts = [0.0] + known + [L]; new = []
for a, b in zip(pts, pts[1:]):
    n = math.ceil((b - a) / MAXGAP) - 1
    for j in range(1, n + 1): new.append(round(a + (b - a) * j / (n + 1), 1))
allk = sorted(known + new)
def plugs_for(erl, s=30.0):
    c = max(1, int(math.ceil(erl)))
    while not station_ok(c, erl, s, WMAX_MIN, CS2): c += 1
    return c
SC = {"low": 500, "base": 2000, "high": 6000}; STOP = 0.15; PEAK = 0.10; SESSION = 30.0
res = {n: {"ev_per_day": v, "erlangs_per_stop": round(v * STOP * (MAXGAP / 100.0) * PEAK * SESSION / 60.0, 2),
           "plugs_per_stop": plugs_for(v * STOP * (MAXGAP / 100.0) * PEAK * SESSION / 60.0)} for n, v in SC.items()}
gaps_before = max(b - a for a, b in zip(pts, pts[1:])); gaps_after = max(b - a for a, b in zip([0.0] + allk, allk + [L]))
out = {"corridor": "NH-16 Kolkata-Chennai", "length_km": round(L, 1), "waypoints": [{"name": n, "lat": a, "lon": b, "km": round(c, 1)} for (n, a, b), c in zip(WP, chain)][::max(1, len(WP) // 40)],
       "known_fast_km": known, "new_site_km": new, "new_sites": [{"km": k, "lat": round(at(k)[0], 4), "lon": round(at(k)[1], 4)} for k in new],
       "max_gap_before_km": round(gaps_before, 1), "max_gap_after_km": round(gaps_after, 1), "rule_km": MAXGAP, "queue_per_stop": res,
       "assumptions": {"C-LEN-1": LENGTH_ASSUMED, "C-TRAF-1": SC, "C-STOP-1": STOP, "peak_share": PEAK, "session_min": SESSION, "wmax_min": WMAX_MIN, "scale_to_length": round(CIRC, 3)},
       "line_source": "OSM export (measured)" if MEASURED else "hand-entered towns (approximate)",
       "limits": ("Road line measured from an OpenStreetMap export. " if MEASURED else "Waypoint line is approximate. ") + "Known stops come from OpenChargeMap (incomplete) so new-site count is an UPPER BOUND. Traffic ASSUMED. Same method as NH-48."}
json.dump(out, open(ROOT / "data/app/corridor_nh16.json", "w"), indent=1)
print(out["length_km"], "km | known", len(known), "| new", len(new), "| max gap", out["max_gap_before_km"], "->", out["max_gap_after_km"], "| scale", round(CIRC, 3)); print(res)
