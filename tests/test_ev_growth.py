import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
# pyrefly: ignore[missing-import]
from vantage.forecast.ev_growth import linear, naive, damped, persist, backtest

def test_linear_recovers_a_straight_line():
    y = np.array([10., 20., 30., 40.])
    assert np.allclose(linear(y, 2), [50., 60.])

def test_scenario_order():
    y = np.array([100., 150., 200., 240.])
    assert damped(y, 3)[-1] < linear(y, 3)[-1] * 1.2     # damped is not wild
    assert damped(y, 3)[-1] < persist(y, 3)[-1]          # persist is the rapid case

def test_backtest_is_perfect_on_flat_series():
    y = np.array([50., 50., 50., 50., 50.])
    assert backtest(y)["naive"]["mape_pct"] == 0.0
