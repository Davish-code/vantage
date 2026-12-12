"""Small, honest EV-growth models for short series (6 yearly points).

Plain-language: look at how many EVs were registered each year and continue
the pattern. With so little data we use SIMPLE models and test them by
'backtesting' (pretend it is an earlier year, predict, compare with reality).
"""
import numpy as np


def naive(y, h):
    """Next years = last year."""
    return np.full(h, float(y[-1]))


def linear(y, h):
    """Straight-line trend through all years."""
    t = np.arange(len(y)); p = np.polyfit(t, y, 1)
    return np.maximum(np.polyval(p, np.arange(len(y), len(y) + h)), 0.0)


def damped(y, h, decay=0.7):
    """Growth continues but the growth rate shrinks by 30 percent each year."""
    g = y[-1] / y[-2] - 1.0; v = float(y[-1]); out = []
    for _ in range(h):
        g *= decay; v *= 1.0 + g; out.append(v)
    return np.array(out)


def persist(y, h):
    """Last year's growth rate stays the same (rapid-growth case)."""
    g = y[-1] / y[-2]; v = float(y[-1]); out = []
    for _ in range(h):
        v *= g; out.append(v)
    return np.array(out)


def exponential(y, h):
    """Fixed percent growth fitted to all years (shown for comparison)."""
    t = np.arange(len(y)); p = np.polyfit(t, np.log(y), 1)
    return np.exp(np.polyval(p, np.arange(len(y), len(y) + h)))


MODELS = {"naive": naive, "linear": linear, "damped": damped, "persist": persist, "exponential": exponential}


def backtest(y, min_train=3):
    """Rolling-origin test: train on first n years, predict year n+1. Returns MAPE (%) per model."""
    y = np.asarray(y, float); res = {}
    for name, m in MODELS.items():
        errs = []
        for n in range(min_train, len(y)):
            pred = m(y[:n], 1)[0]
            errs.append(abs(pred - y[n]) / y[n] * 100.0)
        res[name] = {"mape_pct": round(float(np.mean(errs)), 1), "per_fold_pct": [round(float(e), 1) for e in errs]}
    return res
