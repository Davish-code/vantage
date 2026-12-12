"""Usage: python scripts/run_queue.py
Queue-aware adequacy for Delhi (observed EVs) using the Erlang C model.
Needs the same inputs as run_adequacy.py. Writes to outputs/:
  queue_delhi_summary.json, queue_delhi_stations.csv, queue_delhi_map.png
All demand parameters below are ASSUMPTIONS (shown in the summary) and are
tested at x0.5 / x1 / x2 so you can see how much the result depends on them.
"""
import csv, json, sys, math, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.demand_blend import demand_share
from vantage.params import GROUPS as _PG, PEAK_SHARE, CS2
from vantage.registry.zones import load_zones, assign_zone
from vantage.adequacy.e2sfca import band_weight, to_km
from vantage.adequacy.queue_model import mean_wait_min, station_ok
from vantage.params import WMAX_MIN

EV_TOTAL = 476964.0
SPLIT = {"2W": 211189, "3W": 190397, "4W": 66726}
UNKNOWN_WEIGHT = 0.5
GROUPS = {   # sessions per EV per day at PUBLIC chargers, session length, reach, max average wait
    "light": dict(sessions=_PG["light"]["sessions"], session_min=30, reach_km=_PG["light"]["reach"], max_wait=WMAX_MIN),   # 2W+3W: slow AC / swap
    "car":   dict(sessions=_PG["car"]["sessions"], session_min=30, reach_km=_PG["car"]["reach"], max_wait=WMAX_MIN),   # fast DC
}

FULLER = 1919 / 151        # what-if: the registry holds all official Delhi stations (cap x12.7)

zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
cells = []
for r in csv.DictReader(open(ROOT / "data/raw/pop_ncr_1km.csv")):
    lat, lon = float(r["lat"]), float(r["lon"])
    if assign_zone(lat, lon, zones)[0] == "Delhi":
        cells.append((lat, lon, float(r["pop"])))
cells = np.array(cells); share = demand_share(cells[:, 0], cells[:, 1], cells[:, 2])
cxy = np.array([to_km(a, b) for a, b, _ in cells])
st = [r for r in csv.DictReader(open(ROOT / "data/interim/registry_v0.csv")) if r["zone"] == "Delhi"]
sxy = np.array([to_km(float(r["lat"]), float(r["lon"])) for r in st])
pts = np.array([float(r["points"]) for r in st]); cls = [r["cls"] for r in st]
cap = {"light": np.array([p if c in ("swap", "ac_slow") else p * UNKNOWN_WEIGHT if c == "unknown" else 0 for p, c in zip(pts, cls)]),
       "car":   np.array([p if c == "dc_fast" else p * UNKNOWN_WEIGHT if c == "unknown" else 0 for p, c in zip(pts, cls)])}
base = sum(SPLIT.values())
ev = {"light": EV_TOTAL * (SPLIT["2W"] + SPLIT["3W"]) / base, "car": EV_TOTAL * SPLIT["4W"] / base}
D = np.sqrt((cxy[:, 0:1] - sxy[None, :, 0]) ** 2 + (cxy[:, 1:2] - sxy[None, :, 1]) ** 2)

def run(group, sess_mult=1.0, cap_mult=1.0):
    g = GROUPS[group]; W = band_weight(D, g["reach_km"]); capj = cap[group] * cap_mult
    wt = W * capj[None, :]                               # cars choose nearby stations with more plugs
    tot = wt.sum(1)
    dem = ev[group] * demand_share(cells[:, 0], cells[:, 1], cells[:, 2], group=group)                              # EVs per cell
    reach = tot > 0
    alloc = np.where(reach[:, None], wt / np.maximum(tot[:, None], 1e-12), 0.0)
    sess_day = dem[:, None] * alloc * g["sessions"] * sess_mult
    lam = sess_day.sum(0) * PEAK_SHARE                   # arrivals in the busiest hour, per station
    a = lam * g["session_min"] / 60.0                    # offered load in Erlangs
    c = np.maximum(1, np.rint(capj)).astype(int); has = capj > 0
    ok = np.array([station_ok(int(ci), ai, g["session_min"], g["max_wait"], CS2) if h else False
                   for ci, ai, h in zip(c, a, has)])
    wq = np.array([mean_wait_min(int(ci), ai, g["session_min"], CS2) if h else np.nan for ci, ai, h in zip(c, a, has)])
    ev_ok = float((dem[:, None] * alloc * ok[None, :]).sum() / dem.sum())   # EV share served by an adequate station
    return dict(a=a, c=c, ok=ok, wq=wq, has=has, ev_in_reach=float(dem[reach].sum() / dem.sum()), ev_ok=ev_ok)

summary = {"assumptions": {"sessions_per_ev_per_day": {k: v["sessions"] for k, v in GROUPS.items()},
           "session_min": {k: v["session_min"] for k, v in GROUPS.items()}, "peak_hour_share": PEAK_SHARE,
           "max_avg_wait_min": 10, "note": "ASSUMPTIONS, not measurements. Registry covers ~8% of official Delhi stations."},
           "results": {}}
for label, cm in (("registry_as_is", 1.0), ("what_if_registry_complete", FULLER)):
    summary["results"][label] = {}
    for g in GROUPS:
        row = {}
        for sm in (0.5, 1.0, 2.0):
            r = run(g, sm, cm); has = r["has"]
            row[f"sessions_x{sm}"] = {
                "pct_EVs_with_any_charger_in_reach": round(100 * r["ev_in_reach"], 1),
                "pct_EVs_served_by_adequate_station": round(100 * r["ev_ok"], 1),
                "stations_considered": int(has.sum()),
                "stations_adequate": int(r["ok"].sum()),
                "stations_overloaded": int(((r["a"] >= r["c"]) & has).sum())}
        summary["results"][label][g] = row
json.dump(summary, open(ROOT / "outputs" / "queue_delhi_summary.json", "w") if (ROOT / "outputs").exists() else open("queue_delhi_summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2))

out = ROOT / "outputs"; out.mkdir(exist_ok=True)
rl, rc = run("light"), run("car")
with open(out / "queue_delhi_stations.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["station_id", "lat", "lon", "cls", "points", "light_load_erlang", "light_wait_min", "car_load_erlang", "car_wait_min"])
    for j, s in enumerate(st):
        fx = lambda v: "" if (v is None or (isinstance(v, float) and math.isnan(v))) else ("inf" if v == math.inf else round(float(v), 2))
        w.writerow([s["station_id"], s["lat"], s["lon"], s["cls"], s["points"], fx(rl["a"][j]), fx(rl["wq"][j]), fx(rc["a"][j]), fx(rc["wq"][j])])
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 6), dpi=130)
    for a_, rr, name in zip(ax, (rl, rc), ("Slow AC + swap (2W, 3W)", "Fast DC (cars)")):
        a_.scatter(cells[:, 1], cells[:, 0], c="#eeeeee", s=24, marker="s")
        util = np.where(rr["has"], rr["a"] / np.maximum(rr["c"], 1), np.nan)
        x = [float(s["lon"]) for s in st]; y = [float(s["lat"]) for s in st]
        sc = a_.scatter(x, y, c=np.minimum(util, 2.0), cmap="RdYlGn_r", s=35, vmin=0, vmax=2.0, edgecolors="k", linewidths=.3)
        a_.set_title(name); a_.set_xticks([]); a_.set_yticks([])
        plt.colorbar(sc, ax=a_, fraction=.046).set_label("load per plug (1.0 = full; >1 = queue grows without limit)")
    fig.suptitle("VANTAGE queue model, Delhi: station load at the busiest hour (assumption-based, INDICATIVE)")
    plt.tight_layout(); plt.savefig(out / "queue_delhi_map.png"); print("map saved")
except ImportError:
    print("matplotlib missing")
