"""Usage: python scripts/run_requirement.py   (after run_forecast_monthly.py and run_heavy.py)
Charge points needed per year-end 2027-2030, from the MONTHLY forecast, by scenario (low/base/high).
Light (2W+3W) and car: range = pooled (lower) to stations-alone (upper), at charging use x0.5/1/2.
Heavy-duty: depot sizing (single value, +-50% from H-* assumptions). Writes data/app/requirement.json"""
import json, sys, math, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.params import GROUPS, PEAK_SHARE, WMAX_MIN, CS2
from vantage.adequacy.queue_model import station_ok
from vantage.heavy.heavy import BUS, GOODS, plugs_needed
fm = json.load(open(ROOT / "data/app/forecast_monthly.json"))
S = 4
def pooled(erl, s):
    c = max(1, int(math.ceil(erl)))
    while not station_ok(c, erl, s, WMAX_MIN, CS2): c += 1
    return c
def alone(erl, s):
    lo, hi = 0.0, float(S)
    for _ in range(60):
        m = (lo + hi) / 2
        if station_ok(S, m, s, WMAX_MIN, CS2): lo = m
        else: hi = m
    return int(math.ceil(erl / lo)) * S
def need(light, car, sm, by_class=False):
    p = u = 0; bc = {}
    for g, n in (("light", light), ("car", car)):
        erl = n * GROUPS[g]["sessions"] * sm * PEAK_SHARE * GROUPS[g]["s"] / 60.0
        a, b = pooled(erl, GROUPS[g]["s"]), alone(erl, GROUPS[g]["s"]); p += a; u += b; bc[g] = [a, b]
    return bc if by_class else [p, u]
# EFFECTIVE SUPPLY today (plugs by class). What-if: known non-NDMC Delhi stations scaled x12.67 to mimic the full official network; NDMC rows are complete (x1).
import csv
SCALE = (1919 - 6) / 151
reg = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")) if r["zone"] == "Delhi"]
SUP = {"what_if": {g: round(sum(float(r["points"]) * float(r["share_" + g]) * (1.0 if r["sources"] == "ndmc_pdf" else SCALE) for r in reg)) for g in ("light", "car")},
       "as_is": {g: round(sum(float(r["points"]) * float(r["share_" + g]) for r in reg)) for g in ("light", "car")}}
# NOTE for light vehicles: 'plugs' include battery-swap points; one swap slot serves a 5-minute session, so the model counts them as plugs of the 30-minute kind via the swap share (P-S-L).
st0 = fm["stock_2026_10"]
def block(light, car, bus, goods):
    hv = plugs_needed(bus, BUS) + plugs_needed(goods, GOODS)
    pub = {f"x{sm}": need(light, car, sm) for sm in (0.5, 1.0, 2.0)}; bc = {f"x{sm}": need(light, car, sm, True) for sm in (0.5, 1.0, 2.0)}
    # GAP = required - effective supply (what-if network), per class; range = pooled (lower bound) to stations-alone (upper bound), never below 0
    gap = {k: {g: [max(0, v[g][0] - SUP["what_if"][g]), max(0, v[g][1] - SUP["what_if"][g])] for g in v} for k, v in bc.items()}
    return {"stock": {"light": round(light), "car": round(car), "bus": round(bus), "goods": round(goods)},
            "public": pub, "by_class": bc, "gap": gap, "depot_plugs": hv}
out = {"supply_today_plugs": SUP, "today_2026_10": block(st0["2W"] + st0["3W"], st0["Car"], st0["Bus"], st0["Goods"]), "scenarios": {}}
for sc, d in fm["scenarios"].items():
    out["scenarios"][sc] = {y: block(d["2W"]["stock_end"][y] + d["3W"]["stock_end"][y], d["Car"]["stock_end"][y],
                                     d["Bus"]["stock_end"][y], d["Goods"]["stock_end"][y]) for y in ("2027", "2028", "2029", "2030")}
out["note"] = ("Public plugs = range from pooled (all plugs shared city-wide, lower bound) to every 4-plug station sized alone (upper). "
               "Depot plugs (buses and goods) are separate and come from assumptions H-BUS-1, H-GDS-1 (+-50%). Scrappage ignored; "
               "year-end = December. Charging use x1 = baseline sessions per EV per day (P-S-L, P-S-C).")
json.dump(out, open(ROOT / "data/app/requirement.json", "w"), indent=1)
for sc in out["scenarios"]: print(sc, out["scenarios"][sc]["2030"]["public"]["x1.0"], out["scenarios"][sc]["2030"]["depot_plugs"])
print("today", out["today_2026_10"]["public"]["x1.0"], out["today_2026_10"]["depot_plugs"])
