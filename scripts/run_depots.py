"""Usage: python scripts/run_depots.py   (after run_requirement.py and run_trust.py)   Writes data/app/depots.json
DEPOT SPLIT BY DISTRICT. Plain-language: buses and goods vehicles charge at depots. We do not have depot addresses, so we share the city-wide
depot plugs across the 13 districts by population (assumption H-DIST-1) and show a base-2030 view. A real depot list (DTC / DIMTS / logistics hubs) replaces this when available."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
rq = json.load(open(ROOT / "data/app/requirement.json")); tr = json.load(open(ROOT / "data/app/trust.json"))["districts"]
tot = sum(d["pop"] for d in tr.values()); rows = []
now = rq["today_2026_10"]["depot_plugs"]; y30 = rq["scenarios"]["base"]["2030"]["depot_plugs"]; lo30 = rq["scenarios"]["low"]["2030"]["depot_plugs"]; hi30 = rq["scenarios"]["high"]["2030"]["depot_plugs"]
for n, d in tr.items():
    w = d["pop"] / tot; rows.append({"district": n, "pop_share_pct": round(100 * w, 1), "depot_plugs_now": round(now * w), "depot_plugs_2030_base": round(y30 * w), "range_2030": [round(lo30 * w), round(hi30 * w)]})
out = {"rows": rows, "total_now": now, "total_2030_base": y30, "kind": "ASSUMED split by population (H-DIST-1); no depot addresses held. Per-vehicle energy is also assumed (H-BUS-1, H-GDS-1, +-50%).",
       "data_needed": "DTC/DIMTS depot list and logistics hubs would replace the split."}
json.dump(out, open(ROOT / "data/app/depots.json", "w"), indent=1); print(now, y30, rows[0])
