import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from vantage.optimize.siting import baseline_mop_grid, baseline_queue_aware_greedy, amax

def test_mop_grid_fills_only_empty_squares_and_respects_budget():
    cell_xy = np.array([[0.5, 0.5], [3.5, 0.5], [6.5, 0.5]]); e = np.array([1.0, 5.0, 2.0])
    stn = np.array([[0.6, 0.6]])                                   # square (0,0) already has a station
    cand = np.array([[0.6, 0.6], [5.0, 2.0], [8.0, 2.0]])
    p = baseline_mop_grid(e, cell_xy, stn, cand, budget=3, K=8, plugs_per_site=2)
    assert p[0] == 0 and p[1] == 2 and p[2] == 1 and p.sum() == 3  # most-demand empty square first, budget respected

def test_queue_aware_greedy_respects_grid_limit_and_budget():
    from vantage.adequacy.e2sfca import band_weight
    e = np.array([6.0, 0.1]); W_ex = np.zeros((2, 0)); W_c = band_weight(np.array([[0.2, 9.0], [9.0, 0.2]]), 3.0)
    tab = [amax(k, 30) for k in range(0, 4)]
    x = baseline_queue_aware_greedy(e, W_ex, np.zeros(0), W_c, tab, budget=10)
    assert x.max() <= 3 and x.sum() <= 10 and x[0] == 3            # grid limit K=3; busiest cell's site filled first
