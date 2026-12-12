import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from vantage.network.roadnet import RoadNet

def _grid(n=6, step=0.009):                     # 6x6 junctions, ~1 km apart
    lat = np.repeat(28.5 + step * np.arange(n), n); lon = np.tile(77.1 + step * np.arange(n), n)
    idx = lambda i, j: i * n + j; src, dst = [], []
    for i in range(n):
        for j in range(n):
            if j + 1 < n: src.append(idx(i, j)); dst.append(idx(i, j + 1))
            if i + 1 < n: src.append(idx(i, j)); dst.append(idx(i + 1, j))
    return RoadNet(lat, lon, np.array(src), np.array(dst), np.full(len(src), 1.0))

def test_road_distance_is_manhattan_like():
    g = _grid(); d = g.distance_matrix((np.array([28.5]), np.array([77.1])), (np.array([28.5 + 0.009 * 3]), np.array([77.1 + 0.009 * 4])), limit_km=20)
    assert abs(d[0, 0] - 7.0) < 0.1               # 3 up + 4 across on the grid, not 5 km straight
