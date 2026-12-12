"""Usage: python scripts/run_forecast_states.py     Writes data/app/forecast_states.json
STATE-LEVEL FORECAST AND REQUIREMENT (Round 1: forecast per region and class; requirement by state).
Two paths, chosen per state automatically:
  A. REAL monthly history: if data/raw/vahan/states/<State name>.csv exists (columns: month,2W,3W,Car,Bus,Goods; month like 2024-Jan),
     the same damped-Holt model as Delhi is fitted for that state (3 scenarios: low = half growth, base, high = +25%).
  B. FALLBACK (what you have today, since VAHAN gives us only state TOTALS): the state's class stock grows by the SAME multiple as Delhi's
     class stock (assumption A-STATE-1). This is crude, labelled ASSUMED, and every state row says which path it used.
Then public plugs needed by the queue model (same as run_states.py), per scenario, for end-2030."""
import csv, json, math, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.params import GROUPS, PEAK_SHARE, WMAX_MIN, CS2
from vantage.adequacy.queue_model import station_ok
from vantage.heavy.heavy import BUS, GOODS, plugs_needed
def pooled(erl, s):
    c = max(1, int(math.ceil(erl)))
    while not station_ok(c, erl, s, WMAX_MIN, CS2): c += 1
    return c
def public(light, car):
    t = 0
    for g, n in (("light", light), ("car", car)):
        erl = n * GROUPS[g]["sessions"] * PEAK_SHARE * GROUPS[g]["s"] / 60.0; t += pooled(erl, GROUPS[g]["s"]) if erl > 0 else 0
    return t
def holt(y, h):
    best = None
    for al in (.1, .2, .3, .5):
        for be in (.05, .1, .2):
            for ph in (.8, .9, .98):
                l, b = y[:12].mean(), 0.0; sse = 0
                for v in y[12:]:
                    p = l + ph * b; sse += (v - p) ** 2; ln = al * v + (1 - al) * p; b = be * (ln - l) + (1 - be) * ph * b; l = ln
                if best is None or sse < best[0]: best = (sse, al, be, ph, l, b)
    _, al, be, ph, l, b = best
    return np.maximum(np.array([l + sum(ph ** i for i in range(1, k + 1)) * b for k in range(1, h + 1)]), 0)
dm = json.load(open(ROOT / "data/app/forecast_monthly.json")); H = 50   # Nov 2026 .. Dec 2030
mult = {s: {g: dm["scenarios"][s][g]["stock_end"]["2030"] / max(dm["stock_2026_10"][g], 1) for g in dm["stock_2026_10"]} for s in dm["scenarios"]}
CL = ["2W", "3W", "Car", "Bus", "Goods"]; SD = ROOT / "data/raw/vahan/states"; rows = []
for r in csv.DictReader(open(ROOT / "data/raw/vahan/state_ev_by_class.csv")):
    now = {g: float(r[g]) for g in CL}; real = (SD / f"{r['state']}.csv"); path = "B: Delhi growth multiple (ASSUMED A-STATE-1)"; end = {}
    if real.exists():
        hist = {g: [] for g in CL}
        for x in csv.DictReader(open(real)):
            for g in CL: hist[g].append(float(x[g]))
        path = "A: state's own monthly history (damped Holt)"
        for s in ("low", "base", "high"):
            end[s] = {}
            for g in CL:
                y = np.array(hist[g]); b = holt(y, H) if len(y) >= 24 else np.full(H, y[-6:].mean())
                f = {"low": np.maximum(0, b - 0.5 * np.abs(b - y[-12:].mean())), "base": b, "high": b * 1.25}[s]; end[s][g] = now[g] + f.sum()
    else:
        for s in ("low", "base", "high"): end[s] = {g: now[g] * mult[s][g] for g in CL}
    row = {"state": r["state"], "path": path, "stock_now": {g: round(now[g]) for g in CL}, "scenarios": {}}
    for s in end:
        e = end[s]; row["scenarios"][s] = {"stock_2030": {g: round(e[g]) for g in CL}, "total_2030": round(sum(e.values())),
            "public_plugs_2030": public(e["2W"] + e["3W"], e["Car"]), "depot_plugs_2030": plugs_needed(e["Bus"], BUS) + plugs_needed(e["Goods"], GOODS)}
    row["public_plugs_now"] = public(now["2W"] + now["3W"], now["Car"]); rows.append(row)
rows.sort(key=lambda x: -x["scenarios"]["base"]["total_2030"])
out = {"multiples_from_delhi": {s: {g: round(v, 2) for g, v in m.items()} for s, m in mult.items()}, "states": rows,
       "n_states_with_own_history": sum(1 for x in rows if x["path"].startswith("A")),
       "note": "States on path B use Delhi's growth multiple per class (A-STATE-1): INDICATIVE only; Delhi car multiple includes Delhi-specific EV policy, so other states are probably OVERSTATED. Download state-wise monthly VAHAN reports into data/raw/vahan/states/<State>.csv to switch a state to path A."}
json.dump(out, open(ROOT / "data/app/forecast_states.json", "w"), indent=1)
print(out["multiples_from_delhi"]["base"], "states", len(rows), "own history", out["n_states_with_own_history"]); [print(x["state"], x["scenarios"]["base"]["total_2030"], x["scenarios"]["base"]["public_plugs_2030"]) for x in rows[:5]]
