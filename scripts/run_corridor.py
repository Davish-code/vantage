"""Usage: python scripts/run_corridor.py     Writes data/app/corridor.json
CORRIDOR MODULE, NH-48 Delhi -> Jaipur (about 270 km).
Plain-language: a driver on a highway needs a fast charger at least every 25 km (rule from the Round 1 report).
We lay a line along the road, mark where known fast chargers already are, and place new ones so no gap is longer than 25 km.
Then we check each stop's queue: with N electric cars per day on the road, how many plugs keep the average wait under 15 minutes?
HONEST LIMITS: the road line is made from ~14 hand-entered waypoints (APPROXIMATE, replace with OSM geometry when online);
our registry covers NCR only, so Rajasthan/Haryana stretches show 'no data', not 'no chargers'. Traffic numbers are ASSUMPTIONS (C-*)."""
import csv, json, math, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.adequacy.queue_model import station_ok
from vantage.params import WMAX_MIN, CS2
WP = [("Delhi (Dhaula Kuan)", 28.5917, 77.1618), ("Gurugram (Kherki Daula)", 28.3946, 76.9830), ("Manesar", 28.3551, 76.9370),
      ("Dharuhera", 28.2100, 76.7900), ("Bawal", 28.0800, 76.5800), ("Behror", 27.8900, 76.2800), ("Shahjahanpur", 27.7900, 76.1500),
      ("Kotputli", 27.7000, 76.2000), ("Shahpura", 27.3800, 75.9600), ("Chandwaji", 27.1400, 75.8800), ("Jaipur (Ajmer Rd)", 26.9200, 75.7800)]
def hav(a, b):
    R = 6371.0; p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1]); dp = p2 - p1
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2; return 2 * R * math.asin(math.sqrt(h))
CIRC = 1.15   # road is a little longer than the straight legs between waypoints (assumed C-CIRC-1)
chain = [0.0]
for a, b in zip(WP, WP[1:]): chain.append(chain[-1] + CIRC * hav(a[1:], b[1:]))
L = chain[-1]
def at(km):
    for i in range(len(WP) - 1):
        if chain[i] <= km <= chain[i + 1]:
            t = (km - chain[i]) / (chain[i + 1] - chain[i]); return WP[i][1] + t * (WP[i + 1][1] - WP[i][1]), WP[i][2] + t * (WP[i + 1][2] - WP[i][2])
    return WP[-1][1:]
# known DC fast stations within 2 km of the line
reg = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["cls"] in ("dc_fast", "unknown")]
samp = [(k, *at(k)) for k in np.arange(0, L, 0.5)]
known = []
for r in reg:
    la, lo = float(r["lat"]), float(r["lon"]); d, k = min((hav((la, lo), (a, b)), kk) for kk, a, b in samp)
    if d <= 2.0 and k > 15: known.append(round(float(k), 1))   # first 15 km is inside the Delhi city model, not the highway rule
known = sorted(set(known))
MAXGAP = 25.0; sites = list(known); pts = [0.0] + known + [L]; new = []
for a, b in zip(pts, pts[1:]):
    n = math.ceil((b - a) / MAXGAP) - 1
    for j in range(1, n + 1): new.append(round(a + (b - a) * j / (n + 1), 1))
allk = sorted(known + new)
def plugs_for(erl, s=30.0):
    c = max(1, int(math.ceil(erl)))
    while not station_ok(c, erl, s, WMAX_MIN, CS2): c += 1
    return c
SC = {"low": 500, "base": 2000, "high": 6000}   # C-TRAF-1: electric cars passing a point per day, both directions (ASSUMED; check NHAI counts)
STOP = 0.15; PEAK = 0.10; SESSION = 30.0      # C-STOP-1: share of passing EVs that fast-charge on this stretch; PEAK = share in busiest hour
spacing = MAXGAP; res = {}
for n, v in SC.items():
    # a car charges once per ~(range 250 km) so each stop sees (spacing/250) x stopping cars? simpler: stopping cars per day at one stop = v*STOP*(spacing/100)
    erl = v * STOP * (spacing / 100.0) * PEAK * SESSION / 60.0
    res[n] = {"ev_per_day": v, "erlangs_per_stop": round(erl, 2), "plugs_per_stop": plugs_for(erl)}
out = {"corridor": "NH-48 Delhi-Jaipur", "length_km": round(L, 1), "waypoints": [{"name": n, "lat": a, "lon": b, "km": round(c, 1)} for (n, a, b), c in zip(WP, chain)],
       "known_fast_km": known, "new_site_km": new, "new_sites": [{"km": k, "lat": round(at(k)[0], 4), "lon": round(at(k)[1], 4)} for k in new],
       "max_gap_before_km": round(max(b - a for a, b in zip(pts, pts[1:])), 1), "max_gap_after_km": round(max(b - a for a, b in zip([0.0] + allk, allk + [L])), 1),
       "rule_km": MAXGAP, "queue_per_stop": res, "assumptions": {"C-TRAF-1": SC, "C-STOP-1": STOP, "C-CIRC-1": CIRC, "peak_share": PEAK, "session_min": SESSION, "wmax_min": WMAX_MIN},
       "limits": "Waypoints approximate; registry covers NCR only (Rajasthan/Haryana stretches = no data, not no chargers); traffic ASSUMED. Pattern is ready for any other corridor."}
json.dump(out, open(ROOT / "data/app/corridor.json", "w"), indent=1)
print(out["length_km"], "km | known", known, "| new sites", len(new), "| max gap", out["max_gap_before_km"], "->", out["max_gap_after_km"]); print(res)
