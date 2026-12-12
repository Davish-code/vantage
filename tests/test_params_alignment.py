import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from vantage.adequacy.queue_model import mean_wait_min
from vantage.adequacy.cai import a_star
from vantage.optimize.siting import max_plugs_for_transformer, solve_siting, amax
from vantage.grid.headroom import sample_headroom_kw
from vantage.params import tmax_reach_km, PEAK_SHARE, GROUPS

def test_report_worked_example_queue():                 # R1 section 3.5: 5 plugs 16.6 min (fails), 6 plugs 4.3 min
    assert abs(mean_wait_min(5, 4, 30) - 16.6) < 0.1 and abs(mean_wait_min(6, 4, 30) - 4.3) < 0.1

def test_allen_cunneen_scales_wait():
    assert abs(mean_wait_min(6, 4, 30, 0.5) - 0.75 * mean_wait_min(6, 4, 30)) < 1e-9

def test_a_star_near_report_value():                    # R1: about 1.3 plugs per Erlang for 4W fast
    assert 1.2 < a_star(30, 15, 4) < 1.35

def test_report_grid_example_and_cf_range():            # R1: 150 kW / 60 kW plugs -> 3 plugs; CF-inf 0.5..0.8 changes it
    assert max_plugs_for_transformer(150, 60) == 3
    assert [max_plugs_for_transformer(150, 60, c) for c in (0.5, 0.6, 0.8)] == [4, 3, 2]      # the CF-inf range moves the limit from 4 to 2 plugs
    assert list(max_plugs_for_transformer(np.array([20, 150, 300]), 60)) == [0, 3, 7]

def test_synthetic_headroom_truncated_normal():
    s = sample_headroom_kw(20000)
    assert s.min() >= 20 and 145 < s.mean() < 165 and 40 < s.std() < 55      # truncation at 20 kW lifts the mean a little
    assert np.array_equal(sample_headroom_kw(50), sample_headroom_kw(50))      # fixed seed
    assert abs(sample_headroom_kw(50, stress=0.5).mean() - 0.5 * sample_headroom_kw(50).mean()) < 1e-9

def test_travel_time_reach_and_pi():
    assert abs(tmax_reach_km() - 3.0769) < 1e-3 and PEAK_SHARE == 0.10 and GROUPS["light"]["reach"] == 3.08

def test_per_site_plug_limit_respected_by_solver():
    e = np.array([10.0, 10.0]); W = np.array([[1.0, 0.0], [0.0, 1.0]]); tab = [amax(k, 30) for k in range(0, 6)]
    pl, _ = solve_siting(e, np.zeros((2, 0)), np.zeros(0), W, tab, budget=10, time_limit=10, kmax_site=[2, 5])
    assert pl[0] <= 2 and pl[1] <= 5
