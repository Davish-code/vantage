"""Enhanced 2-step floating catchment area (E2SFCA) access score.

For each map cell: how many charge points are within reach, per 1,000 EVs
that compete for those points. Distance bands: 1.0 / 0.68 / 0.22 weights.
"""
import math
import numpy as np


def band_weight(d_km, radius_km):
    f = d_km / radius_km
    return np.where(f <= 1/3, 1.0, np.where(f <= 2/3, 0.68, np.where(f <= 1, 0.22, 0.0)))


def to_km(lat, lon, lat0=28.6):
    return lon * 111.32 * math.cos(math.radians(lat0)), lat * 110.57


def access(cell_xy, cell_demand, stn_xy, stn_cap, radius_km):
    """Return points per 1,000 EVs for every cell."""
    D = np.sqrt((cell_xy[:, 0:1] - stn_xy[None, :, 0]) ** 2 +
                (cell_xy[:, 1:2] - stn_xy[None, :, 1]) ** 2)
    W = band_weight(D, radius_km)
    catch = (W * cell_demand[:, None]).sum(0)            # step 1: demand around each station
    Rj = np.where(catch > 0, stn_cap / np.maximum(catch, 1e-9), 0.0)
    return (W * Rj[None, :]).sum(1) * 1000.0             # step 2: supply seen by each cell
