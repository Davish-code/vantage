import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from vantage.national.shp import locate

def test_point_in_polygon_even_odd():
    sq = np.array([[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]], float); hole = np.array([[1, 1], [1, 2], [2, 2], [2, 1], [1, 1]], float)
    shp = [{"bbox": (0, 0, 4, 4), "rings": [sq, hole]}]
    assert locate(3, 3, shp) == 0      # inside
    assert locate(1.5, 1.5, shp) == -1  # in the hole
    assert locate(5, 5, shp) == -1      # outside
