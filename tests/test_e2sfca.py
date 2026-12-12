import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
# pyrefly: ignore[missing-import]
from vantage.adequacy.e2sfca import access

def test_isolated_cell_gets_zero():
    cells = np.array([[0.0, 0.0], [50.0, 0.0]]); dem = np.array([100.0, 100.0])
    st = np.array([[0.1, 0.0]]); cap = np.array([4.0])
    a = access(cells, dem, st, cap, 3.0)
    assert a[1] == 0 and a[0] > 0

def test_more_demand_means_less_access():
    cells = np.array([[0.0, 0.0]]); st = np.array([[0.1, 0.0]]); cap = np.array([4.0])
    assert access(cells, np.array([100.0]), st, cap, 3.0)[0] > access(cells, np.array([1000.0]), st, cap, 3.0)[0]
