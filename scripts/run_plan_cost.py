"""Usage: python scripts/run_plan_cost.py   (after run_optimize.py / run_scenarios.py)
Turns each recommended plan into hardware type + rough cost (with trenching) and reports solver times.
Hardware: light group = slow AC 7.4 kW plugs; car group = DC fast 60 kW plugs (from params).
ALL RUPEE FIGURES ARE ASSUMPTIONS (C-COST-*), shown with a +-40% range. Writes data/app/plan.json"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.params import GROUPS
from vantage.params import PLUG_INR, TRENCH_INR, PLUG_RANGE_INR, COST_SOURCE   # C-COST-1/2 (see params.py)
RANGE = 0.4
sites = json.load(open(ROOT / "data/app/sites.json")); sc = json.load(open(ROOT / "data/app/scenarios.json"))
import re
secs = [float(x) for x in re.findall(r'"seconds": ([\d.]+)', open(ROOT / "outputs/optimize_delhi_summary.json").read())]
out = {"assumptions": {"C-COST-1 per plug INR": PLUG_INR, "C-COST-2 trenching per site INR": TRENCH_INR, "range": RANGE, "plug_range_INR": PLUG_RANGE_INR, "kind": COST_SOURCE}, "plans": {},
       "solver": {"runs": len(secs), "max_seconds": round(max(secs), 1), "median_seconds": round(sorted(secs)[len(secs) // 2], 1), "target_seconds": 60, "within_target": max(secs) <= 60}}
for key, lst in sites.items():
    g = key.split("_")[0]; plugs = sum(s[2] for s in lst); tr = sum(TRENCH_INR.get(s[3], TRENCH_INR["grid"]) for s in lst); hw = plugs * PLUG_INR[g]
    tot = hw + tr; out["plans"][key] = {"group": g, "hardware": "DC fast %g kW" % GROUPS[g]["plug_kw"] if g == "car" else "Slow AC %g kW" % GROUPS[g]["plug_kw"],
        "sites": len(lst), "plugs": plugs, "hardware_cr": round(hw / 1e7, 2), "trenching_cr": round(tr / 1e7, 2), "total_cr": round(tot / 1e7, 2),
        "total_cr_range": [round(tot * (1 - RANGE) / 1e7, 2), round(tot * (1 + RANGE) / 1e7, 2)], "trenching_share_pct": round(100 * tr / tot, 1)}
json.dump(out, open(ROOT / "data/app/plan.json", "w"), indent=1); print(out["solver"]); [print(k, v["plugs"], v["total_cr"], v["trenching_share_pct"]) for k, v in out["plans"].items()]
