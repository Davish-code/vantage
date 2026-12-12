"""Charging Adequacy Index (CAI), as defined in the Round 1 report (section 3.3).

E2SFCA with demand measured in ERLANGS (how many plugs are busy at peak) and supply in PLUGS:
  R_j = plugs_j / (sum over cells near j of Erlangs_k * w)        (plugs per Erlang at station j)
  A_i = sum over stations near cell i of R_j * w                  (plugs per Erlang that cell i can reach)
  CAI_i = A_i / A*                                                (A* = plugs per Erlang that keeps the average wait <= Wmax)
CAI >= 1: adequate. CAI < 1: underserved. CAI = 0: nothing in reach.
"""
import numpy as np
from vantage.adequacy.e2sfca import band_weight
from vantage.optimize.siting import amax
from vantage.params import WMAX_MIN, TYPICAL_PLUGS, CS2


def a_star(session_min, wmax=WMAX_MIN, plugs=TYPICAL_PLUGS, cs2=CS2):
    """Plugs needed per Erlang of load so that a site of `plugs` plugs keeps its average wait <= wmax."""
    return plugs / amax(plugs, session_min, wmax, cs2)


def cai(cell_xy, cell_erlang, stn_xy, stn_plugs, radius_km, session_min, wmax=WMAX_MIN, cs2=CS2):
    """CAI for every cell. cell_erlang and stn_plugs are plain arrays (same order as the xy arrays)."""
    if len(stn_xy) == 0:
        return np.zeros(len(cell_xy))
    D = np.sqrt((cell_xy[:, None, 0] - stn_xy[None, :, 0]) ** 2 + (cell_xy[:, None, 1] - stn_xy[None, :, 1]) ** 2)
    W = band_weight(D, radius_km)
    catch = (W * cell_erlang[:, None]).sum(0)
    R = np.where(catch > 0, stn_plugs / np.maximum(catch, 1e-12), 0.0)
    return (W * R[None, :]).sum(1) / a_star(session_min, wmax, TYPICAL_PLUGS, cs2)


def underserved_share(cai_values, cell_erlang):
    """Share of demand (Erlangs) sitting in cells with CAI < 1."""
    return float(cell_erlang[cai_values < 1].sum() / cell_erlang.sum())
