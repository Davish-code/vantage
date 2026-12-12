"""Usage: python scripts/run_forecast.py
STEP 2 of VANTAGE-ESTIMATE: EV growth to FY2029-30, then charge points needed (city level).
Needs data/raw/vahan/delhi_fy_registrations_active.csv. Writes outputs/forecast_delhi_summary.json and .png
ALL demand parameters are ASSUMPTIONS (same as run_queue.py) and are shown in the summary.
"""
import csv, json, sys, math, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.forecast.ev_growth import MODELS, backtest, linear, damped, persist
from vantage.adequacy.queue_model import station_ok, mean_wait_min

STOCK_NOW = 476964.0                      # VAHAN active EVs, Delhi (stock; treated as of end FY2025-26)
SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}
OFFICIAL_POINTS = 2452                    # Delhi EV portal, charging points (benchmark)
from vantage.params import GROUPS as _G, CS2
GROUPS = {"light": dict(sessions=_G["light"]["sessions"], session_min=30), "car": dict(sessions=_G["car"]["sessions"], session_min=30)}
from vantage.params import WMAX_MIN
from vantage.params import PEAK_SHARE
MAX_WAIT, STATION_PLUGS = WMAX_MIN, 4
HORIZON = 4                               # FY2026-27 .. FY2029-30

rows = list(csv.DictReader(open(ROOT / "data/raw/vahan/delhi_fy_registrations_active.csv")))
fy = [r["fy"] for r in rows]; y = np.array([float(r["registrations"]) for r in rows])
k = STOCK_NOW / y.sum()    # yearly files add up to more than the stock, so flows are scaled by k
bt = backtest(y)
scen = {"low (damped growth)": damped(y, HORIZON), "central (linear trend)": linear(y, HORIZON),
        "high (last year's growth persists)": persist(y, HORIZON)}
stock_2030 = {n: STOCK_NOW + k * f.sum() for n, f in scen.items()}

def pooled_plugs(erl, s):
    c = max(1, int(math.ceil(erl)))
    while not station_ok(c, erl, s, MAX_WAIT, CS2):
        c += 1
    return c

def station_plugs(erl, s):
    lo, hi = 0.0, float(STATION_PLUGS)     # largest load one 4-plug station can carry with wait <= target
    for _ in range(60):
        mid = (lo + hi) / 2
        if station_ok(STATION_PLUGS, mid, s, MAX_WAIT, CS2): lo = mid
        else: hi = mid
    return int(math.ceil(erl / lo)) * STATION_PLUGS

def need(ev_total, sm=1.0):
    base = sum(SPLIT.values()); out = {"pooled": 0, "stations": 0}
    ev = {"light": ev_total * (SPLIT["2W"] + SPLIT["3W"]) / base, "car": ev_total * SPLIT["4W"] / base}
    for g, p in GROUPS.items():
        erl = ev[g] * p["sessions"] * sm * PEAK_SHARE * p["session_min"] / 60.0
        out["pooled"] += pooled_plugs(erl, p["session_min"]); out["stations"] += station_plugs(erl, p["session_min"])
    return out

req = {"today": {}, "2030": {}}
for sm in (0.5, 1.0, 2.0):
    req["today"][f"sessions_x{sm}"] = need(STOCK_NOW, sm)
    req["2030"][f"sessions_x{sm}"] = {n: need(s, sm) for n, s in stock_2030.items()}

summary = {
  "data": {"fy": fy, "registrations_as_downloaded": y.tolist(), "scale_k": round(k, 4),
           "note": "yearly files sum to 831,265 but active stock is 476,964; flows scaled by k. FY2025-26 is a COMPLETE year."},
  "backtest_one_step_ahead_MAPE_pct": bt,
  "forecast_registrations_per_year_as_downloaded": {n: [round(v) for v in f] for n, f in scen.items()},
  "stock_end_FY2029_30": {n: round(v) for n, v in stock_2030.items()},
  "charge_points_needed": req,
  "official_delhi_points_today": OFFICIAL_POINTS,
  "assumptions": {"sessions_per_ev_per_day": {g: p["sessions"] for g, p in GROUPS.items()}, "session_min": {g: p["session_min"] for g, p in GROUPS.items()},
                  "peak_hour_share": PEAK_SHARE, "max_avg_wait_min": MAX_WAIT, "plugs_per_station_design": STATION_PLUGS,
                  "type_split_held_at_today": SPLIT, "scrappage_ignored": True},
  "reading_guide": "pooled = lower bound (all plugs shared city-wide); stations = every 4-plug station sized alone (no sharing). Truth lies between."}
out = ROOT / "outputs"; out.mkdir(exist_ok=True)
json.dump(summary, open(out / "forecast_delhi_summary.json", "w"), indent=2); print(json.dumps(summary, indent=2))
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 5.2), dpi=130)
    xs = list(range(len(fy))); xf = list(range(len(fy), len(fy) + HORIZON)); lab = fy + [f"{2026+i}-{27+i}" for i in range(HORIZON)]
    ax[0].plot(xs, y / 1000, "ko-", label="downloaded registrations")
    for n, f in scen.items(): ax[0].plot([xs[-1]] + xf, [y[-1] / 1000] + list(f / 1000), "o--", label=n)
    ax[0].set_xticks(xs + xf); ax[0].set_xticklabels(lab, rotation=45); ax[0].set_ylabel("EV registrations per year (thousand)")
    ax[0].set_title("Yearly registrations, Delhi (VAHAN, active)"); ax[0].legend(fontsize=8)
    for n, f in scen.items():
        st = STOCK_NOW + k * np.cumsum(f); ax[1].plot([0] + list(range(1, HORIZON + 1)), [STOCK_NOW / 1000] + list(st / 1000), "o-", label=n)
    ax[1].set_xticks(range(HORIZON + 1)); ax[1].set_xticklabels(["Mar 2026"] + [f"Mar {2027+i}" for i in range(HORIZON)])
    ax[1].set_ylabel("EVs on the road (thousand)"); ax[1].set_title("EV stock forecast (INDICATIVE)"); ax[1].legend(fontsize=8)
    plt.tight_layout(); plt.savefig(out / "forecast_delhi.png"); print("plot saved")
except ImportError:
    print("matplotlib missing")
