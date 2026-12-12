"""Usage: python scripts/run_forecast_ml.py      (optional: pip install xgboost)   Writes data/app/forecast_ml.json
MACHINE-LEARNING FORECAST BASELINE (Round 1 named XGBoost / logistic S-curve). Same monthly Delhi VAHAN data, same 12-month back-test
(train to 2025-10, predict 2025-11..2026-10), same error measure (WAPE) as run_forecast_monthly.py, so it sits beside damped Holt and logistic.
Model: XGBoost if installed, otherwise scikit-learn GradientBoosting. Features: last 12 monthly values and month-of-year; predicts one month ahead,
then feeds its own predictions back in for 12 steps. HONEST NOTE: ~46 months of history is tiny for a tree model; it is a baseline, not the headline."""
import csv, io, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; RAW = ROOT / "data/raw/vahan/"
G = {"2W": ["M-Cycle/Scooter", "Moped", "Motorised Cycle (CC 25cc)", "Motor Cycle/Scooter-Used For Hire", "M-Cycle/Scooter-With Side Car"],
     "3W": ["Three Wheeler (Goods)", "Three Wheeler (Passenger)", "Three Wheeler (Personal)", "e-Rickshaw with Cart (G)", "e-Rickshaw(P)"],
     "Car": ["Motor Car", "Motor Cab", "Luxury Cab", "Maxi Cab"], "Bus": ["Bus", "Omni Bus", "Omni Bus (Private Use)", "Educational Institution Bus", "School Bus"],
     "Goods": ["Goods Carrier", "Articulated Vehicle"]}
months, rows = [], {}
for f in ["m-19-21.csv", "m-22-24.csv", "m-25-26.csv"]:
    t = open(RAW / f, encoding="utf-8-sig").read(); t = t[t.index("Vehicle Class,"):]
    r = list(csv.reader(io.StringIO(t))); months += r[0][1:-1]
    for x in r[1:]:
        if x: rows.setdefault(x[0], []).extend(int(v) for v in x[1:-1])
LAST = months.index("2026-Oct") + 1; months = months[:LAST]
S = {g: np.sum([rows[k] for k in ks if k in rows], axis=0).astype(float)[:LAST] for g, ks in G.items()}
try:
    import xgboost as xgb; ENGINE = "xgboost"
    mk = lambda: xgb.XGBRegressor(n_estimators=150, max_depth=3, learning_rate=0.08, subsample=0.9, objective="reg:squarederror")
except ImportError:
    from sklearn.ensemble import GradientBoostingRegressor as GB; ENGINE = "scikit-learn GradientBoosting (xgboost not installed)"
    mk = lambda: GB(n_estimators=150, max_depth=3, learning_rate=0.08, subsample=0.9, random_state=0)
LAG = 12
def feats(hist, month_idx): return np.concatenate([hist[-LAG:], [month_idx % 12]])
def fit_predict(y, h, start_idx):
    X = np.array([feats(y[:i], i) for i in range(LAG, len(y))]); t = y[LAG:]
    m = mk(); m.fit(X, t); hist = list(y); out = []
    for k in range(h):
        p = max(float(m.predict(feats(np.array(hist), start_idx + k)[None, :])[0]), 0.0); out.append(p); hist.append(p)
    return np.array(out)
wape = lambda a, p: float(np.abs(a - p).sum() / max(a.sum(), 1))
tr = len(months) - 12
res = {}
for g, y in S.items():
    p = fit_predict(y[:tr], 12, tr); res[g] = {"wape": round(wape(y[tr:], p), 3), "stock_err_12m": round(float((p.sum() - y[tr:].sum()) / max(y[tr:].sum(), 1)), 3)}
cmp = {}
try:
    fm = json.load(open(ROOT / "data/app/forecast_monthly.json"))["backtest"]
    for g in S: cmp[g] = {"damped_holt_wape": round(fm[g]["M2 holt-damped"]["wape"], 3), "logistic_wape": round(fm[g]["M3 logistic"]["wape"], 3), "ml_wape": res[g]["wape"]}
except Exception: pass
out = {"engine": ENGINE, "backtest_ml": res, "compare": cmp, "note": "Baseline only. Tree models cannot extrapolate beyond the range seen in training, and Delhi has under 4 years of monthly history; damped Holt remains the headline model unless this table shows otherwise."}
json.dump(out, open(ROOT / "data/app/forecast_ml.json", "w"), indent=1); print(ENGINE); [print(g, c) for g, c in cmp.items()] if cmp else print(res)
