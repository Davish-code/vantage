import sys, pathlib; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"src"))
# pyrefly: ignore[missing-import]
from vantage.adequacy.erlang import mean_wait_min, max_plugs_for_transformer, grid_load_kw 

def test_worked_example_queue():
    # 4 Erlangs, 30 min sessions: 5 plugs fail (~16.6 min), 6 plugs pass (~4.3 min)
    assert abs(mean_wait_min(5,4,30)-16.6)<0.2
    assert abs(mean_wait_min(6,4,30)-4.3)<0.2

def test_worked_example_transformer():
    assert round(grid_load_kw(3,60))==132 and round(grid_load_kw(4,60))==168
    assert max_plugs_for_transformer(150,60)==3
