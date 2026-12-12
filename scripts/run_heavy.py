"""Usage: python scripts/run_heavy.py   (needs data/app/forecast_monthly.json)
Heavy-duty (bus, goods) depot charging need for Delhi: calibration vs CEA June 2026, and need to 2030 per scenario with +-50% range.
Writes data/app/heavy.json"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.heavy.heavy import BUS, GOODS, EFF, daily_energy_mwh, peak_mw, plugs_needed
F = json.load(open(ROOT / "data/app/forecast_monthly.json"))
CEA_HEAVY_MU_JUNE2026 = 38.60          # CEA EVCSPCI_13008, Delhi, heavy-duty public charging, million units (MWh x1000)
mi = F["months_history"].index("2026-Jun")
stock_jun = {g: sum(F["history"][g][:mi + 1]) for g in ("Bus", "Goods")}
cls = {"Bus": BUS, "Goods": GOODS}
model_mwh_day = sum(daily_energy_mwh(stock_jun[g], cls[g]) for g in cls)
cea_mwh_day = CEA_HEAVY_MU_JUNE2026 * 1000 / 30
calib = {"stock_june_2026": stock_jun, "model_mwh_per_day": round(model_mwh_day), "cea_mwh_per_day": round(cea_mwh_day),
         "ratio_model_over_cea": round(model_mwh_day / cea_mwh_day, 2),
         "bus_only_share_of_cea": round(daily_energy_mwh(stock_jun["Bus"], BUS) / cea_mwh_day, 2),
         "note": "Plausibility check, not a calibration: per-vehicle energies are assumptions (H-BUS-1, H-GDS-1). CEA may include utilities that did not report."}
need = {}
for sc in ("low", "base", "high"):
    need[sc] = {}
    for Y in ("2027", "2028", "2029", "2030"):
        n = {g: F["scenarios"][sc][g]["stock_end"][Y] for g in cls}
        row = {"vehicles": n}
        for lab, k in (("low50", 0.5), ("central", 1.0), ("high150", 1.5)):
            row[lab] = {"mwh_per_day": round(sum(daily_energy_mwh(n[g], cls[g], k) for g in cls)),
                        "peak_mw": round(sum(peak_mw(n[g], cls[g], k) for g in cls)),
                        "plugs": sum(plugs_needed(n[g], cls[g], k) for g in cls)}
        need[sc][Y] = row
out = {"assumptions": {"Bus": vars(BUS), "Goods": vars(GOODS), "charger_efficiency": EFF, "H-EFF-1": "charger efficiency 0.90",
       "range": "per-vehicle energy x0.5 / x1.0 / x1.5", "peak": "average power over the window, no staggering credit (conservative)"},
       "calibration": calib, "need": need,
       "data_gap": "Depot locations are not in our data, so heavy-duty is sized for Delhi as a whole, not placed on the map. Needs DTC/DEVI depot list or OSM depot tags."}
json.dump(out, open(ROOT / "data/app/heavy.json", "w"), indent=1)
print(json.dumps(calib, indent=1)); print("base 2030", need["base"]["2030"]["central"], need["base"]["2030"]["vehicles"])
