"""Usage: python scripts/run_cai.py [existing_scale]
Charging Adequacy Index (CAI = reachable plugs per Erlang / A*) for every NCR cell, per vehicle class.
  as-is   : the stations in our registry exactly as they are (it holds ~8% of Delhi's official stations, so this OVERSTATES the gap)
  what-if : Delhi only, known Delhi stations scaled x existing_scale (default 12.7 = 1919/151) to mimic the full official network
Also shows the old EVs-per-charge-point ratio beside it. Writes data/app/cai.json. INDICATIVE.
"""
import csv, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.registry.zones import load_zones, assign_zone
from vantage.adequacy.e2sfca import to_km
from vantage.adequacy.cai import cai, underserved_share, a_star
from vantage.params import WMAX_MIN, PEAK_SHARE

SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else (1919 - 6) / 151   # official Delhi stations minus the 6 NDMC sites (a complete list, never scaled), over the 151 known non-NDMC Delhi rows
ZONES = ["Delhi", "Gurugram", "Faridabad", "Noida", "Ghaziabad"]
DELHI_EV, FBD_EV = 476964.0, 4013.0
DELHI_SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}; FBD_SPLIT = {"2W": 2852, "3W": 0, "4W": 1161}
from vantage.params import GROUPS
G = GROUPS
norm = lambda d: {k: v / sum(d.values()) for k, v in d.items()}

zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    lat, lon = float(r["lat"]), float(r["lon"]); z = assign_zone(lat, lon, zones)[0]
    if z in ZONES: cells.append((lat, lon, float(r["pop"]), ZONES.index(z)))
cells = np.array(cells); P, zi = cells[:, 2], cells[:, 3].astype(int)
cxy = np.array([to_km(a, b) for a, b, _, _ in cells]); zpop = {z: P[zi == i].sum() for i, z in enumerate(ZONES)}
reg = list(csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")))
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in reg]); pts = np.array([float(r["points"]) for r in reg])
SC = np.array([1.0 if r["sources"] == "ndmc_pdf" else SCALE for r in reg])   # NDMC rows are a complete official list: scale 1
shr = {"light": np.array([float(r["share_light"]) for r in reg]), "car": np.array([float(r["share_car"]) for r in reg])}
is_delhi = np.array([r["zone"] == "Delhi" for r in reg])

def erlangs(scen, g):
    p = G[g]; rate = FBD_EV / zpop["Faridabad"] if scen == "low" else 0.5 * DELHI_EV / zpop["Delhi"]
    out = np.zeros(len(cells))
    for i, z in enumerate(ZONES):
        m = zi == i
        tot, sp = (DELHI_EV, norm(DELHI_SPLIT)) if z == "Delhi" else (FBD_EV, norm(FBD_SPLIT)) if z == "Faridabad" else (zpop[z] * rate, norm(FBD_SPLIT) if scen == "low" else norm(DELHI_SPLIT))
        ev = tot * ((sp["2W"] + sp["3W"]) if g == "light" else sp["4W"])
        out[m] = ev * demand_share(cells[m, 0], cells[m, 1], P[m], group=g) * p["sessions"] * PEAK_SHARE * p["s"] / 60.0
    return out

r1 = lambda a: [round(float(x), 2) for x in a]
out = {"wmax_min": WMAX_MIN, "a_star": {g: round(a_star(G[g]["s"]), 3) for g in G}, "what_if_scale": round(SCALE, 2), "cells": {}, "zones": {}, "legacy": {}}
for g, p in G.items():
    for scen in ("low", "high"):
        e = erlangs(scen, g); plugs = pts * shr[g]
        c = cai(cxy, e, sxy, plugs, p["reach"], p["s"]); out["cells"][f"{g}_{scen}"] = r1(c)
        for i, z in enumerate(ZONES):
            m = zi == i
            out["zones"].setdefault(scen, {}).setdefault(z, {})[g] = {"asis_pct_demand_underserved": round(100 * underserved_share(c[m], e[m]), 1),
                                                                    "asis_pct_no_station_in_reach": round(100 * float(e[m][c[m] <= 1e-9].sum() / e[m].sum()), 1)}
    # what-if: Delhi cells only, Delhi stations x SCALE
    e = erlangs("low", g); m = zi == 0
    c_wi = cai(cxy[m], e[m], sxy[is_delhi], pts[is_delhi] * shr[g][is_delhi] * SC[is_delhi], p["reach"], p["s"])
    full = np.full(len(cells), -1.0); full[m] = c_wi; out["cells"][f"{g}_wi"] = r1(full)
    out["zones"].setdefault("what_if", {})[g] = {"pct_demand_underserved": round(100 * underserved_share(c_wi, e[m]), 1),
                                                  "pct_cells_underserved": round(100 * float((c_wi < 1).mean()), 1)}
    # underserved even though the citywide average looks fine
    supply = (pts[is_delhi] * shr[g][is_delhi] * SC[is_delhi]).sum(); out["legacy"][g] = {"city_avg_plugs_per_Erlang": round(float(supply / e[m].sum()), 2),
        "A_star": out["a_star"][g], "citywide_ratio_CAI": round(float(supply / e[m].sum() / a_star(G[g]["s"])), 2)}
out["legacy"]["delhi_evs_per_official_point"] = round(DELHI_EV / 2452, 0); out["legacy"]["delhi_evs_per_official_station"] = round(DELHI_EV / 1919, 0)
(ROOT / "data/app").mkdir(parents=True, exist_ok=True)
json.dump(out, open(ROOT / "data/app/cai.json", "w"), separators=(",", ":")); json.dump({k: v for k, v in out.items() if k != "cells"}, open(ROOT / "outputs/cai_summary.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "cells"}, indent=1))
