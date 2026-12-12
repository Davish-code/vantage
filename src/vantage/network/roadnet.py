"""ROAD-NETWORK TRAVEL DISTANCE (Round 1: road travel time from the OSM network instead of straight-line x 1.3).
Plain-language: we turn the drivable roads of Delhi into a graph (junctions = points, road pieces = lines with a length),
attach every home cell and every charger to its nearest junction, and ask Dijkstra for the shortest road distance.
Pure scipy/numpy (no OSMnx needed). Graph file is written by scripts/process_osm_xml.py -> data/raw/pois/road_graph.npz"""
import math, pathlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

KM_LAT = 110.57
def _xy(lat, lon, lat0=28.6): return np.column_stack([np.asarray(lon) * 111.32 * math.cos(math.radians(lat0)), np.asarray(lat) * KM_LAT])

class RoadNet:
    def __init__(self, lat, lon, src, dst, length_km):
        self.xy = _xy(lat, lon); n = len(lat)
        self.G = coo_matrix((np.concatenate([length_km, length_km]), (np.concatenate([src, dst]), np.concatenate([dst, src]))), shape=(n, n)).tocsr()
        self.tree = cKDTree(self.xy)
    @classmethod
    def load(cls, path):
        z = np.load(path); return cls(z["lat"], z["lon"], z["src"], z["dst"], z["len_km"])
    def snap(self, lat, lon):
        """nearest junction index and the straight off-road walk to it (km)"""
        d, i = self.tree.query(_xy(lat, lon)); return i, d
    def distance_matrix(self, from_latlon, to_latlon, limit_km=8.0, chunk=64):
        """Road km from every 'from' point (cells) to every 'to' point (chargers). Beyond limit_km -> inf. Off-road walks are added."""
        fi, fd = self.snap(*from_latlon); ti, td = self.snap(*to_latlon)
        out = np.full((len(fi), len(ti)), np.inf)
        for a in range(0, len(ti), chunk):
            d = dijkstra(self.G, directed=False, indices=ti[a:a + chunk], limit=limit_km)     # (chunk, n_nodes)
            out[:, a:a + chunk] = d[:, fi].T
        return out + fd[:, None] + td[None, :]
