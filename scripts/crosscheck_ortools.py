"""Usage: python scripts/crosscheck_ortools.py [light|car] [plugs]     (optional: pip install ortools)
SECOND SOLVER CHECK (Round 1 named OR-Tools). Builds the SAME capacitated covering MILP as src/vantage/optimize/siting.py but with Google OR-Tools
(SCIP) and compares the answer with our SciPy/HiGHS solver. If the two agree, the result does not depend on which solver we used.
Writes data/app/crosscheck_ortools.json. Skips politely if ortools is not installed."""
import json, sys, time, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
try: from ortools.linear_solver import pywraplp
except ImportError: sys.exit("ortools is not installed: pip install ortools   (this check is optional)")
from vantage.optimize.live import context
from vantage.optimize.siting import solve_siting, evaluate
group = sys.argv[1] if len(sys.argv) > 1 else "light"; B = int(sys.argv[2]) if len(sys.argv) > 2 else 100
g = context()["groups"][group]; e, W_ex, W_c, tab, kcap, K, cap_ex = g["e"], g["W_ex"], g["W_c"], g["tab"], g["kcap"], g["K"], g["cap_ex"]
score = lambda pl: evaluate(e, np.hstack([W_ex, W_c]), np.concatenate([cap_ex, [tab[min(int(x), K)] for x in pl]]))
t0 = time.time(); pl_h, _ = solve_siting(e, W_ex, cap_ex, W_c, tab, B, kmax_site=kcap); t_h = time.time() - t0
W = np.hstack([W_ex, W_c]); me = W_ex.shape[1]; mc = W_c.shape[1]; ii, jj = np.nonzero(W > 0)
S = pywraplp.Solver.CreateSolver("SCIP"); S.SetTimeLimit(60000); S.SetSolverSpecificParametersAsString("limits/gap = 0.01")
x = [S.NumVar(0, S.infinity(), "") for _ in range(len(ii))]
by_cell = {}; by_st = {}
for v, (i, j) in enumerate(zip(ii, jj)): by_cell.setdefault(i, []).append(v); by_st.setdefault(j, []).append(v)
for i, vs in by_cell.items(): S.Add(sum(x[v] for v in vs) <= float(e[i]))
z = {}
for j, vs in by_st.items():
    if j < me: S.Add(sum(x[v] for v in vs) <= float(cap_ex[j]))
    else:
        jc = j - me; ks = [k for k in range(1, K + 1) if k <= int(kcap[jc])]
        for k in ks: z[jc, k] = S.BoolVar("")
        S.Add(sum(x[v] for v in vs) <= sum(float(tab[k]) * z[jc, k] for k in ks)); S.Add(sum(z[jc, k] for k in ks) <= 1)
S.Add(sum(k * zz for (jc, k), zz in z.items()) <= B)
S.Maximize(sum(float(W[i, j]) * x[v] for v, (i, j) in enumerate(zip(ii, jj))))
t0 = time.time(); st = S.Solve(); t_o = time.time() - t0
pl_o = np.zeros(mc, int)
for (jc, k), zz in z.items():
    if zz.solution_value() > 0.5: pl_o[jc] = k
out = {"group": group, "plugs_budget": B, "highs": {"served_share": round(score(pl_h), 4), "plugs": int(pl_h.sum()), "seconds": round(t_h, 1)},
       "ortools_scip": {"served_share": round(score(pl_o), 4), "plugs": int(pl_o.sum()), "seconds": round(t_o, 1), "status": int(st)},
       "difference_points": round(100 * abs(score(pl_h) - score(pl_o)), 2), "reading": "Both are judged by the same evaluator. A difference of about 1 point or less means the choice of solver does not matter."}
json.dump(out, open(ROOT / "data/app/crosscheck_ortools.json", "w"), indent=1); print(json.dumps(out, indent=1))
