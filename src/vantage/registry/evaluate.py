"""Score the registry matcher against hand labels (weighted back to the real mix of pairs)."""
import math

def counts(items, predict):
    """items: [(label 'same'|'different', distance_m, weight)]. Returns weighted tp, fp, fn, tn."""
    tp = fp = fn = tn = 0.0
    for lab, d, w in items:
        p = predict(d)
        if lab == "same" and p: tp += w
        elif lab == "different" and p: fp += w
        elif lab == "same" and not p: fn += w
        else: tn += w
    return tp, fp, fn, tn

def prf(items, predict):
    tp, fp, fn, tn = counts(items, predict)
    pr = tp / (tp + fp) if tp + fp else float("nan"); rc = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * pr * rc / (pr + rc) if pr + rc and not math.isnan(pr + rc) else float("nan")
    return dict(precision=round(pr, 3), recall=round(rc, 3), f1=round(f1, 3), tp=round(tp, 1), fp=round(fp, 1), fn=round(fn, 1))

def threshold_sweep(items, thresholds=(25, 30, 40, 50, 60, 80, 100, 150)):
    return {str(t): prf(items, lambda d, t=t: d < t) for t in thresholds}

def cohen_kappa(a, b):
    """Agreement between two labellers on the same pairs (labels 'same'/'different'), corrected for chance."""
    pairs = [(x, y) for x, y in zip(a, b) if x in ("same", "different") and y in ("same", "different")]
    if not pairs: return float("nan"), 0
    n = len(pairs); po = sum(x == y for x, y in pairs) / n
    pa = sum(x == "same" for x, _ in pairs) / n; pb = sum(y == "same" for _, y in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (1.0 if pe == 1 else (po - pe) / (1 - pe)), n
