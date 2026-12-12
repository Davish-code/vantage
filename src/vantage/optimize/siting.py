"""Where to add new charge points: queue-aware, grid-aware, capacitated covering (MILP).

Plain-language: pick sites and plug counts (within a budget) so that as many EVs as possible
are served by a station that is (a) near them, (b) not overloaded (Erlang C wait <= target),
(c) small enough for its transformer (coincidence factor 0.6 + 0.4/x).
"""
import math
import numpy as np
from scipy.optimize import milp, linprog, LinearConstraint, Bounds
from scipy.sparse import coo_matrix, csr_matrix, vstack
from vantage.adequacy.queue_model import station_ok
from vantage.params import WMAX_MIN, CS2, CF_INF


def amax(c, session_min, max_wait=WMAX_MIN, cs2=CS2):
    """Largest offered load (Erlangs) that c plugs can carry with average wait <= max_wait."""
    if c <= 0:
        return 0.0
    lo, hi = 0.0, float(c)
    for _ in range(45):
        mid = (lo + hi) / 2
        if station_ok(int(c), mid, session_min, max_wait, cs2): lo = mid
        else: hi = mid
    return lo


def amax_frac(c, session_min, max_wait=WMAX_MIN, cs2=CS2):
    """Same for a non-integer plug count (linear between whole plugs)."""
    f = int(math.floor(c)); r = c - f
    a0 = amax(f, session_min, max_wait, cs2)
    return a0 if r < 1e-9 else a0 + r * (amax(f + 1, session_min, max_wait, cs2) - a0)


def max_plugs_for_transformer(t_kw, plug_kw, cf_inf=CF_INF):
    """Largest x with x * plug_kw * (cf_inf + (1 - cf_inf) / x) <= t_kw   (150 kW, 60 kW plugs, cf_inf 0.6 -> 3).
    t_kw may be a single number or an array (one transformer headroom per site); then an integer array comes back."""
    x = np.floor((np.asarray(t_kw, float) / plug_kw - (1.0 - cf_inf)) / cf_inf)
    x = np.maximum(x, 0).astype(int)
    return int(x) if x.ndim == 0 else x


def evaluate(e, W, cap):
    """Best possible served load (distance-weighted) if each station j can carry cap[j] Erlangs.
    e: load per cell (n); W: cells x stations weights; cap: per station. Returns share of load served."""
    n, m = W.shape
    ii, jj = np.nonzero(W > 0)
    if len(ii) == 0 or e.sum() <= 0:
        return 0.0
    w = W[ii, jj]; nv = len(ii)
    A_cell = coo_matrix((np.ones(nv), (ii, np.arange(nv))), shape=(n, nv))
    A_st = coo_matrix((np.ones(nv), (jj, np.arange(nv))), shape=(m, nv))
    res = linprog(-w, A_ub=vstack([A_cell, A_st]).tocsr(), b_ub=np.concatenate([e, cap]), bounds=(0, None), method="highs")
    return float(-res.fun / e.sum())


def solve_siting(e, W_ex, cap_ex, W_cand, amax_tab, budget, time_limit=45, gap=0.01, kmax_site=None, plug_cost=None, site_cost=None):
    """MILP. amax_tab[k] = load k plugs can carry (k = 0..K). kmax_site (optional, one integer per candidate) = most plugs the
    site's transformer allows; plug levels above it are removed before solving. Returns (plugs per candidate, solver info).
    COST MODE (Round 1: trenching inside the option cost K(j,c)): give plug_cost (money per plug) and site_cost (money per site, one
    value per candidate: cable + civil work). Then `budget` is in money, and opening site j with k plugs costs k*plug_cost + site_cost[j]."""
    n = len(e); me = W_ex.shape[1]; mc = W_cand.shape[1]; K = len(amax_tab) - 1
    W = np.hstack([W_ex, W_cand]); ii, jj = np.nonzero(W > 0); nv = len(ii); w = W[ii, jj]
    nz = mc * K; ntot = nv + nz
    rows_cell = coo_matrix((np.ones(nv), (ii, np.arange(nv))), shape=(n, ntot))
    # station rows: existing (fixed capacity) and candidates (capacity = sum_k amax(k) z_jk)
    srows = coo_matrix((np.ones(nv), (jj, np.arange(nv))), shape=(me + mc, ntot)).tolil()
    for j in range(mc):
        for k in range(1, K + 1):
            srows[me + j, nv + j * K + (k - 1)] = -amax_tab[k]
    one = coo_matrix(([1.0] * nz, ([j for j in range(mc) for _ in range(K)], [nv + t for t in range(nz)])), shape=(mc, ntot))
    if plug_cost is None:
        bcoef = [float(k) for _ in range(mc) for k in range(1, K + 1)]
    else:
        sc = np.zeros(mc) if site_cost is None else np.asarray(site_cost, float)
        bcoef = [k * float(plug_cost) + float(sc[j]) for j in range(mc) for k in range(1, K + 1)]
    bud = coo_matrix((bcoef, ([0] * nz, [nv + t for t in range(nz)])), shape=(1, ntot))
    A = vstack([rows_cell, srows.tocsr(), one, bud]).tocsr()
    ub = np.concatenate([e, cap_ex, np.zeros(mc), np.ones(mc), [budget]])
    c = np.concatenate([-w, np.zeros(nz)])
    integrality = np.concatenate([np.zeros(nv), np.ones(nz)])
    zub = np.ones(nz)
    if kmax_site is not None:
        ks = np.asarray(kmax_site, int); zub = (np.arange(1, K + 1)[None, :] <= ks[:, None]).astype(float).ravel()
    bounds = Bounds(np.zeros(ntot), np.concatenate([np.full(nv, np.inf), zub]))
    res = milp(c, constraints=LinearConstraint(A, -np.inf, ub), integrality=integrality, bounds=bounds,
               options={"time_limit": time_limit, "mip_rel_gap": gap})
    if res.x is None:
        return np.zeros(mc, int), {"status": res.message, "served_share": 0.0}
    z = res.x[nv:].reshape(mc, K); plugs = (z.round() * np.arange(1, K + 1)).sum(1).astype(int)
    return plugs, {"status": res.message, "served_share": float(-res.fun / e.sum())}


def baseline_demand_proportional(e, W_cand, budget, K):
    """B2: fill the candidates that have the most demand around them, K plugs each."""
    score = (W_cand * e[:, None]).sum(0); plugs = np.zeros(W_cand.shape[1], int); left = budget; Kj = np.broadcast_to(K, plugs.shape)
    for j in np.argsort(-score):
        if left <= 0: break
        p = min(int(Kj[j]), left)
        if p <= 0: continue
        plugs[j] = p; left -= p
    return plugs


def baseline_uncovered_greedy(e, W_ex, W_cand, budget, K):
    """B3: repeatedly take the candidate that reaches the most demand not yet within reach of any station."""
    covered = (W_ex > 0).any(1); plugs = np.zeros(W_cand.shape[1], int); left = budget; Kj = np.broadcast_to(K, plugs.shape)
    while left > 0:
        gain = ((W_cand > 0) * (e * ~covered)[:, None]).sum(0); gain[plugs > 0] = -1; gain[Kj <= 0] = -1
        j = int(np.argmax(gain))
        if gain[j] <= 0:
            break
        p = min(int(Kj[j]), left); plugs[j] = p; left -= p; covered |= (W_cand[:, j] > 0)
    return plugs


def baseline_mop_grid(e, cell_xy, stn_xy, cand_xy, budget, K, tile_km=3.0, plugs_per_site=2):
    """B1 (Ministry of Power guideline idea): at least one charging station in every 3 km x 3 km square.
    Squares with no known station get ONE new site (plugs_per_site plugs, at the candidate nearest the square's
    centre), most-demand squares first, until the budget runs out."""
    x0, y0 = cell_xy.min(0)
    tile = lambda xy: (np.floor((xy[:, 0] - x0) / tile_km).astype(int), np.floor((xy[:, 1] - y0) / tile_km).astype(int))
    cx, cy = tile(cell_xy); has = set(zip(*tile(stn_xy))) if len(stn_xy) else set()
    tiles = {}
    for i, k in enumerate(zip(cx, cy)):
        tiles.setdefault(k, []).append(i)
    plugs = np.zeros(len(cand_xy), int); left = budget; Kj = np.broadcast_to(K, plugs.shape)
    for k in sorted((k for k in tiles if k not in has), key=lambda k: -e[tiles[k]].sum()):
        if left <= 0: break
        centre = np.array([x0 + (k[0] + .5) * tile_km, y0 + (k[1] + .5) * tile_km])
        d = ((cand_xy - centre) ** 2).sum(1); d[plugs > 0] = np.inf; d[Kj <= 0] = np.inf
        j = int(np.argmin(d))
        if not np.isfinite(d[j]): break
        p = min(int(Kj[j]), plugs_per_site, left); plugs[j] = p; left -= p
    return plugs


def baseline_queue_aware_greedy(e, W_ex, cap_ex, W_cand, amax_tab, budget, kmax_site=None):
    """B4: strongest simple baseline. Adds ONE plug at a time where the extra served demand is largest, using the same
    queue-based capacity table and the same grid limit (K = len(amax_tab)-1) as the optimizer, but no global planning.
    Served-demand proxy: coverage ratio s_i = sum_j W_ij * capacity_j / (demand in reach of j), capped at 1."""
    K = len(amax_tab) - 1; n, mc = W_cand.shape
    Kj = np.full(mc, K) if kmax_site is None else np.minimum(np.asarray(kmax_site, int), K)
    catch_ex = (W_ex * e[:, None]).sum(0); R_ex = np.where(catch_ex > 0, cap_ex / np.maximum(catch_ex, 1e-12), 0.0)
    s = (W_ex * R_ex[None, :]).sum(1)
    catch = np.maximum((W_cand * e[:, None]).sum(0), 1e-12); x = np.zeros(mc, int); tab = np.asarray(amax_tab, float)
    for _ in range(budget):
        dcap = np.where(x < Kj, tab[np.minimum(x + 1, K)] - tab[x], 0.0); dR = dcap / catch
        gain = (e[:, None] * (np.minimum(1.0, s[:, None] + W_cand * dR[None, :]) - np.minimum(1.0, s)[:, None])).sum(0)
        gain[x >= Kj] = -1; j = int(np.argmax(gain))
        if gain[j] <= 1e-12: break
        s = s + W_cand[:, j] * dR[j]; x[j] += 1
    return x
