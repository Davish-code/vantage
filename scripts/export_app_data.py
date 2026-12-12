"""Usage: python scripts/export_app_data.py
Packs every result the app needs into data/app/*.json (the app only READS these, so the demo is fast and works offline).
Run after: build_registry, classify_unknown, run_adequacy, run_adequacy_ncr, run_queue, run_forecast, run_optimize.
"""
import csv, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.adequacy.e2sfca import access, to_km

OUT = ROOT / "outputs"; APP = ROOT / "data" / "app"; APP.mkdir(parents=True, exist_ok=True)
ZONES = ["Delhi", "Gurugram", "Faridabad", "Noida", "Ghaziabad"]
DELHI_EV, FBD_EV = 476964.0, 4013.0
DELHI_SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}; FBD_SPLIT = {"2W": 2852, "3W": 0, "4W": 1161}
UNKNOWN_W, R_LIGHT, R_CAR = 0.5, 3.0, 5.0
norm = lambda d: {k: v / sum(d.values()) for k, v in d.items()}

zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    lat, lon = float(r["lat"]), float(r["lon"]); z = assign_zone(lat, lon, zones)[0]
    if z in ZONES: cells.append((lat, lon, float(r["pop"]), ZONES.index(z)))
cells = np.array(cells); P, zi = cells[:, 2], cells[:, 3].astype(int)
cxy = np.array([to_km(a, b) for a, b, _, _ in cells]); zpop = {z: P[zi == i].sum() for i, z in enumerate(ZONES)}

reg = list(csv.DictReader(open(ROOT / "data/interim/registry_v0.csv")))
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in reg]); pts = np.array([float(r["points"]) for r in reg]); cls = [r["cls"] for r in reg]
cap_l = np.array([p if c in ("swap", "ac_slow") else p * UNKNOWN_W if c == "unknown" else 0 for p, c in zip(pts, cls)])
cap_f = np.array([p if c == "dc_fast" else p * UNKNOWN_W if c == "unknown" else 0 for p, c in zip(pts, cls)])

cols = {}
for scen in ("low", "high"):
    rate = FBD_EV / zpop["Faridabad"] if scen == "low" else 0.5 * DELHI_EV / zpop["Delhi"]
    dl = np.zeros(len(cells)); df = np.zeros(len(cells))
    for i, z in enumerate(ZONES):
        m = zi == i
        tot, sp = (DELHI_EV, norm(DELHI_SPLIT)) if z == "Delhi" else (FBD_EV, norm(FBD_SPLIT)) if z == "Faridabad" else (zpop[z] * rate, norm(FBD_SPLIT) if scen == "low" else norm(DELHI_SPLIT))
        shl = demand_share(cells[m, 0], cells[m, 1], P[m], group="light"); shc = demand_share(cells[m, 0], cells[m, 1], P[m], group="car"); dl[m] = tot * (sp["2W"] + sp["3W"]) * shl; df[m] = tot * sp["4W"] * shc
    cols[scen] = (access(cxy, dl, sxy, cap_l, R_LIGHT), access(cxy, df, sxy, cap_f, R_CAR))
r2 = lambda a: [round(float(x), 2) for x in a]
json.dump({"zones": ZONES, "lat": [round(float(x), 5) for x in cells[:, 0]], "lon": [round(float(x), 5) for x in cells[:, 1]],
           "pop": [int(x) for x in P], "zone": [int(x) for x in zi],
           "light_low": r2(cols["low"][0]), "fast_low": r2(cols["low"][1]), "light_high": r2(cols["high"][0]), "fast_high": r2(cols["high"][1])},
          open(APP / "cells.json", "w"), separators=(",", ":"))

wait = {}
qf = OUT / "queue_delhi_stations.csv"
if qf.exists():
    for r in csv.DictReader(open(qf)): wait[r["station_id"]] = r
cl = {r["station_id"]: r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv"))}
stations = []
for r in reg:
    c = cl.get(r["station_id"], r); q = wait.get(r["station_id"], {})
    def f(x):
        try: v = float(x); return None if v == float("inf") else round(v, 1)
        except (TypeError, ValueError): return None
    stations.append({"id": r["station_id"], "lat": round(float(r["lat"]), 5), "lon": round(float(r["lon"]), 5), "name": r.get("name") or "(unnamed)",
                     "operator": r.get("operator") or "", "cls": c.get("cls", r["cls"]), "basis": c.get("cls_basis", ""), "points": float(r["points"]),
                     "zone": c.get("zone", ""), "score": float(r.get("verification_score") or 0), "sources": r.get("sources", ""),
                     "light_wait": f(q.get("light_wait_min")), "car_wait": f(q.get("car_wait_min"))})
json.dump(stations, open(APP / "stations.json", "w"), separators=(",", ":"))

sites = {}
for r in csv.DictReader(open(OUT / "optimize_delhi_sites.csv")):
    sites.setdefault(f'{r["group"]}_{r["budget_plugs"]}', []).append([float(r["lat"]), float(r["lon"]), int(r["new_plugs"]), r.get("site_kind", "grid")])
json.dump(sites, open(APP / "sites.json", "w"), separators=(",", ":"))

load = lambda n: json.load(open(OUT / n)) if (OUT / n).exists() else {}
summary = {"adequacy_delhi": load("adequacy_delhi.json"), "ncr": load("adequacy_ncr_summary.json"), "queue": load("queue_delhi_summary.json"),
           "optimize": load("optimize_delhi_summary.json"), "forecast": load("forecast_delhi_summary.json"), "classifier": load("adequacy_v1_compare.json"),
           "n_stations": len(stations)}
json.dump(summary, open(APP / "summary.json", "w"), indent=1)
print("app data written to", APP, "| cells", len(cells), "| stations", len(stations), "| site sets", list(sites))
