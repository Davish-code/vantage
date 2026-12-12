"""Usage: python scripts/run_states.py    Writes data/app/states.json
NATIONAL / STATE LAYER (no charger positions: VAHAN gives counts only).
 1. For every state: EVs by class (VAHAN) -> public plugs needed today (queue model, pooled lower bound, same parameters as Delhi)
    and depot plugs for buses/goods (assumptions H-*). Plain meaning: 'how big is the charging job in this state'.
 2. For the 13 Delhi districts: CAI (new index) beside the LEGACY ratio 'EVs per charging point' so the two can be compared.
    District EVs = Delhi EVs shared by population (assumption P-DIST-1). Charging points = known stations x what-if scale."""
import csv, json, sys, math, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.params import GROUPS, PEAK_SHARE, WMAX_MIN, CS2
from vantage.adequacy.queue_model import station_ok
from vantage.heavy.heavy import BUS, GOODS, plugs_needed
from vantage.registry.districts import load_districts, assign_district
def pooled(erl, s):
    c = max(1, int(math.ceil(erl)))
    while not station_ok(c, erl, s, WMAX_MIN, CS2): c += 1
    return c
def public_plugs(light, car):
    t = 0
    for g, n in (("light", light), ("car", car)):
        erl = n * GROUPS[g]["sessions"] * PEAK_SHARE * GROUPS[g]["s"] / 60.0; t += pooled(erl, GROUPS[g]["s"]) if erl > 0 else 0
    return t
rows = []
for r in csv.DictReader(open(ROOT / "data/raw/vahan/state_ev_by_class.csv")):
    n = {k: float(r[k]) for k in ("2W", "3W", "Car", "Bus", "Goods", "Total")}
    pub = public_plugs(n["2W"] + n["3W"], n["Car"]); dep = plugs_needed(n["Bus"], BUS) + plugs_needed(n["Goods"], GOODS)
    rows.append({"state": r["state"], **{k: int(v) for k, v in n.items()}, "public_plugs_needed": pub, "depot_plugs_needed": dep,
                 "evs_per_public_plug_needed": round(n["Total"] / pub, 1) if pub else None})
rows.sort(key=lambda x: -x["Total"])
# districts: CAI beside legacy ratio
dist = load_districts(ROOT / "data/raw/districts/export.geojson"); trust = json.load(open(ROOT / "data/app/trust.json"))["districts"]
SCALE = (1919 - 6) / 151; DELHI_EV = 476964.0
reg = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
pts = {n: 0.0 for n, _ in dist}
for s in reg:
    d = assign_district(float(s["lat"]), float(s["lon"]), dist)[0]; pts[d] += float(s["points"]) * (1.0 if s["sources"] == "ndmc_pdf" else SCALE)
totpop = sum(t["pop"] for t in trust.values()); dr = []
for n, t in trust.items():
    ev = DELHI_EV * t["pop"] / totpop
    dr.append({"district": n, "evs_assumed": round(ev), "charge_points_whatif": round(pts[n]), "legacy_evs_per_point": round(ev / pts[n], 1) if pts[n] else None,
               "cai_light_median": t["light_cai_median"], "cai_car_median": t["car_cai_median"], "light_pct_pop_underserved": t["light_pct_pop_cai_lt1"], "car_pct_pop_underserved": t["car_pct_pop_cai_lt1"]})
out = {"states": rows, "districts": dr, "note": "State rows: counts only, no charger positions. Plugs are a queue-model lower bound at baseline use (pooled). District EVs are shared by population (P-DIST-1, assumed); charge points are known stations x what-if scale, so legacy ratios are INDICATIVE.",
       "india_total_evs": sum(r["Total"] for r in rows)}
json.dump(out, open(ROOT / "data/app/states.json", "w"), indent=1)
print(out["india_total_evs"], rows[0]["state"], rows[0]["public_plugs_needed"]); [print(d) for d in dr[:4]]
