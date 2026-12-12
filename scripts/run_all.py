"""Usage:  python scripts/run_all.py --list          show the steps
          python scripts/run_all.py                  run every step in order (about 40 minutes; stops at the first failure)
          python scripts/run_all.py --skip-slow      skip the 3 slow optimiser steps (they keep their last saved results)
          python scripts/run_all.py --from run_cai   start at a step
Rebuilds every result the app shows, from the raw files, in the right order.
(registry_changelog is manual because it compares two snapshots; see its own usage line.)"""
import subprocess, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
STEPS = [("build_registry", 0), ("add_ndmc", 0), ("classify_unknown", 0), ("eval_matcher", 0), ("export_registry_quality", 0),
         ("export_districts", 0), ("convert_viirs", 0), ("convert_worldcover", 0), ("run_adequacy", 0), ("run_adequacy_ncr", 0), ("run_queue", 0), ("run_forecast", 0), ("run_forecast_monthly", 0), ("run_forecast_ml", 0), ("run_forecast_states", 0),
         ("run_heavy", 0), ("run_requirement", 0), ("run_optimize", 1), ("run_scenarios", 1), ("run_baselines", 1), ("run_allocation", 0), ("run_cai", 0),
         ("run_holdout", 0), ("run_trust", 0), ("run_depots", 0), ("run_sensitivity", 1), ("run_curve", 1), ("run_home", 0), ("run_poi", 0), ("run_fleet", 0), ("run_corridor", 0), ("run_plan_cost", 0), ("run_cost_aware", 1), ("run_network_mode", 1), ("run_states", 0), ("build_national", 0), ("convert_worldpop", 0), ("build_national_pop", 0), ("build_census", 0), ("run_corridor_nh16", 0),
         ("export_assumptions", 0), ("export_app_data", 0)]
a = sys.argv[1:]
if "--list" in a:
    for n, slow in STEPS: print(("[slow] " if slow else "       ") + n)
    sys.exit(0)
start = a[a.index("--from") + 1] if "--from" in a else STEPS[0][0]
go = False; t0 = time.time()
for n, slow in STEPS:
    if n == start: go = True
    if not go or (slow and "--skip-slow" in a): continue
    t = time.time(); print(f"\n=== {n} ===", flush=True)
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / f"{n}.py")], cwd=ROOT)
    if r.returncode: print(f"\nSTOPPED: {n} failed (exit {r.returncode}). Fix it, then run:  python scripts/run_all.py --from {n}"); sys.exit(r.returncode)
    print(f"--- {n} done in {time.time() - t:.0f}s", flush=True)
print(f"\nAll done in {(time.time() - t0) / 60:.1f} min. Optional next: python scripts/load_postgis.py")
