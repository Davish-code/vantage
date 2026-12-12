import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from vantage.adequacy.cai import a_star, cai, underserved_share
from vantage.params import WMAX_MIN

def test_a_star_is_plugs_per_erlang():
    a = a_star(30)
    assert 1.0 < a < 2.0                     # a 4-plug site needs a bit more than 1 plug per Erlang for a 15-min wait

def test_cai_one_means_exactly_at_the_queue_target():
    # one station right on top of one cell, load = exactly what 4 plugs can carry at the wait limit
    from vantage.optimize.siting import amax
    load = amax(4, 30, WMAX_MIN)
    c = cai(np.array([[0.0, 0.0]]), np.array([load]), np.array([[0.0, 0.0]]), np.array([4.0]), 3.0, 30)
    assert abs(c[0] - 1.0) < 1e-6

def test_no_station_means_zero_and_underserved():
    c = cai(np.array([[0.0, 0.0], [1.0, 0.0]]), np.array([5.0, 5.0]), np.zeros((0, 2)), np.zeros(0), 3.0, 30)
    assert (c == 0).all() and underserved_share(c, np.array([5.0, 5.0])) == 1.0
