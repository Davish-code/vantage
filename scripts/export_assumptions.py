"""Usage: python scripts/export_assumptions.py   -> data/app/assumptions.json
Every assumption with value, range, source and deviation from the Round 1 report, plus derived numbers (A*, reach, grid limits)
and a plausibility check of the demand priors against CEA's measured Delhi public-charging electricity (June 2026)."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.params import *
from vantage.adequacy.cai import a_star
from vantage.optimize.siting import max_plugs_for_transformer
EV_TOTAL = 476964.0; SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}; base = sum(SPLIT.values())
light = EV_TOTAL * (SPLIT["2W"] + SPLIT["3W"]) / base; car = EV_TOTAL * SPLIT["4W"] / base
KWH_L, KWH_C = 3.7, 25.0                      # ASSUMED energy per public session (2W/3W, car)
cea = 6.78e3 / 30                             # MWh/day, CEA EVCSPCI_13008 June 2026, Delhi light-duty public charging (6.78 MU)
def mwh(phi_l, phi_c): return light * phi_l * KWH_L / 1000 + car * phi_c * KWH_C / 1000
read = {"central (report-equivalent load)": mwh(GROUPS["light"]["sessions"], GROUPS["car"]["sessions"]),
        "report phi read literally (25% of 2W/3W charge 3.7 kWh daily)": mwh(PHI["light"], PHI["car"]),
        "first prototype (0.02 / 0.08 sessions)": mwh(0.02, 0.08)}
out = {"registry": REGISTRY,
 "derived": {"reach_km_from_Tmax": round(tmax_reach_km(), 2), "A_star_car_30min_4plugs": round(a_star(30, WMAX_MIN, 4), 2), "A_star_light_30min_4plugs": round(a_star(30, WMAX_MIN, 4), 2),
             "A_star_plain_MMc": round(a_star(30, WMAX_MIN, 4, 1.0), 2), "report_A_star": "about 1.3 (4W fast)",
             "max_plugs_150kW_60kW_by_CFinf": {str(c): max_plugs_for_transformer(150, 60, c) for c in (0.5, 0.6, 0.8)},
             "worked_example": "R1 section 3.5: 5 plugs 16.6 min, 6 plugs 4.3 min (reproduced by tests)"},
 "cea_check": {"cea_light_duty_public_mwh_per_day": round(cea), "assumed_kwh_per_session": {"2W/3W": KWH_L, "car": KWH_C},
               "readings": {k: {"mwh_per_day": round(v), "vs_cea_pct": round(100 * (v / cea - 1))} for k, v in read.items()},
               "note": "Plausibility check only: kWh per session is assumed, and CEA says some utilities did not report. The report's phi read literally would imply about 2.4x the measured electricity."},
 "deviations": [
   {"id": "DEV-1", "what": "Cars use a 5 km reach (about 12 min at 24 km/h); 2W/3W use the report's 3.08 km", "why": "car drivers accept a longer trip to a fast charger", "tested": "short-reach case in the sensitivity table (car 3.08 km)"},
   {"id": "DEV-2", "what": "2W/3W load is modelled as 0.0417 sessions of 30 min per EV per day", "why": "same Erlang load as the report's 25% x 5-min swap, but our supply counts slow AC as well as swap", "tested": "charging-use x0.5 to x1.5 cases"},
   {"id": "DEV-3", "what": "Cs2 = 0.5 (assumed) in the Allen-Cunneen factor", "why": "report gives the formula but no value", "tested": "Cs2 0.25 and 1.0 cases"},
   {"id": "DEV-4", "what": "Transformer headroom is SYNTHETIC for every candidate site", "why": "no DISCOM headroom data is public (same as the report)", "tested": "flat 150 kW and 0.5x stress cases"}],
 "headroom": {"mu": HEADROOM["mu"], "sigma": HEADROOM["sigma"], "minimum": HEADROOM["minimum"], "seed": HEADROOM["seed"], "stress": HEADROOM["stress"], "is_synthetic": True, "assumption_id": "A-GRID-1"}}
json.dump(out, open(ROOT / "data/app/assumptions.json", "w"), indent=1)
print(json.dumps({"derived": out["derived"], "cea": out["cea_check"]["readings"]}, indent=1))
