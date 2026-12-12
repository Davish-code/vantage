import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from vantage.registry.pairs import candidate_pairs, stratified_sample, band_of, matcher_says_same
from vantage.registry.evaluate import prf, threshold_sweep, cohen_kappa

def rows3():
    return [dict(lat=28.6000, lon=77.2000), dict(lat=28.60020, lon=77.2000), dict(lat=28.6013, lon=77.2000), dict(lat=28.7, lon=77.3)]

def test_candidate_pairs_and_bands():
    p = candidate_pairs(rows3()); ds = sorted(round(d) for _, _, d in p)
    assert len(p) == 3 and ds[0] < 50 and band_of(ds[0]) == "0-50 m" and band_of(120) == "100-150 m"

def test_sample_weights_restore_population():
    rows = [dict(lat=28.6 + 0.0002 * k, lon=77.2) for k in range(60)]
    p = candidate_pairs(rows); s = stratified_sample(p, total=30)
    assert len(s) == 30 and abs(sum(w for _, _, w in s) - len(p)) < 1.0 * len(set(b for _, b, _ in s)) + 1e-6

def test_perfect_matcher_scores_one():
    items = [("same", 10, 1), ("same", 20, 1), ("different", 70, 1), ("different", 200, 1)]
    r = prf(items, matcher_says_same); assert r["precision"] == 1.0 and r["recall"] == 1.0

def test_threshold_sweep_trades_precision_for_recall():
    items = [("same", 10, 1), ("same", 70, 1), ("different", 90, 1), ("different", 200, 1)]
    sw = threshold_sweep(items, (30, 100)); assert sw["30"]["recall"] < sw["100"]["recall"] and sw["30"]["precision"] > sw["100"]["precision"]

def test_kappa():
    k, n = cohen_kappa(["same", "different", "same", "different"], ["same", "different", "same", "different"]); assert k == 1.0 and n == 4
    k, _ = cohen_kappa(["same", "same", "different", "different"], ["same", "different", "same", "different"]); assert k == 0.0
