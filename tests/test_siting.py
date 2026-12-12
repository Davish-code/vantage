import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from vantage.optimize.siting import amax, max_plugs_for_transformer, evaluate, solve_siting
from vantage.params import WMAX_MIN, CS2

def test_grid_limit_matches_report():
    assert max_plugs_for_transformer(150, 60) == 3      # 3 x 60 kW -> 132 kW <= 150 ; 4 -> 168 kW

def test_amax_grows_with_plugs():
    a = [amax(c, 30) for c in range(0, 7)]
    assert a[0] == 0 and all(a[i] < a[i + 1] for i in range(6))
    from vantage.adequacy.queue_model import mean_wait_min
    assert abs(mean_wait_min(6, amax(6, 30), 30, CS2) - WMAX_MIN) < 0.1   # amax sits right at the wait limit

def test_milp_puts_plugs_where_demand_is():
    e = np.array([5.0, 0.0]); W_ex = np.zeros((2, 0)); W_cand = np.array([[1.0, 0.0], [0.0, 1.0]])
    tab = [amax(k, 30) for k in range(0, 5)]
    plugs, info = solve_siting(e, W_ex, np.zeros(0), W_cand, tab, budget=4, time_limit=10)
    assert plugs[0] > 0 and plugs[1] == 0


def test_cost_mode_avoids_expensive_site():
    # two equal demand spots; site 0 has a huge trenching cost, budget only affords the cheap one
    e = np.array([3.0, 3.0]); W_ex = np.zeros((2, 0)); W_cand = np.array([[1.0, 0.0], [0.0, 1.0]])
    tab = [amax(k, 30) for k in range(0, 5)]
    plugs, info = solve_siting(e, W_ex, np.zeros(0), W_cand, tab, budget=1_000_000, time_limit=10,
                               plug_cost=100_000, site_cost=[900_000, 100_000])
    assert plugs[0] == 0 and plugs[1] > 0
