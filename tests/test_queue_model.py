import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
# pyrefly: ignore[missing-import]
from vantage.adequacy.queue_model import erlang_c, mean_wait_min, station_ok

def test_worked_example_from_report():
    # 4 Erlangs (8 cars/hour x 30 min): 5 plugs -> about 16.6 min, 6 plugs -> about 4.3 min
    assert abs(mean_wait_min(5, 4.0, 30) - 16.6) < 0.3
    assert abs(mean_wait_min(6, 4.0, 30) - 4.3) < 0.3

def test_overload_and_limits():
    assert mean_wait_min(4, 4.0, 30) == math.inf
    assert erlang_c(3, 0.0) == 0.0
    assert 0 < erlang_c(3, 2.0) < 1
    assert station_ok(6, 4.0, 30, 10) and not station_ok(5, 4.0, 30, 10)
