"""Usage: python scripts/build_national_pop.py     (after convert_worldpop.py)   Writes data/app/national_pop.json
NATIONAL DEMAND SIDE (Round 1: national grid with population; EV density per state/district).
Adds up the WorldPop 1 km squares into states and districts (blocks of about 5 km are placed by their people-weighted centre, so a few squares next to a
border may land in the neighbour: state totals are accurate to a fraction of a percent, district totals to a few percent).
Gives per state: population (WorldPop 2020), EVs per 100,000 people (VAHAN), public plugs needed per 100,000 people (queue model, from run_states)."""
import csv, json, sys, pathlib, collections, re
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.national.shp import read_dbf, read_polygons, locate
src = ROOT / "data/raw/worldpop/pop_india_1km.csv"
if not src.exists(): print("pop_india_1km.csv not found: run convert_worldpop.py first (step skipped)."); sys.exit(0)
A = np.genfromtxt(src, delimiter=",", skip_header=1)
lon, lat, pop = A[:, 0], A[:, 1], A[:, 2]; B = 0.05
key = np.floor(lon / B).astype(np.int64) * 100000 + np.floor(lat / B).astype(np.int64); order = np.argsort(key, kind="stable"); key, lon, lat, pop = key[order], lon[order], lat[order], pop[order]
u, start = np.unique(key, return_index=True); P = np.add.reduceat(pop, start); LO = np.add.reduceat(lon * pop, start) / P; LA = np.add.reduceat(lat * pop, start) / P
print("India population in file:", f"{pop.sum():,.0f}", "| blocks:", len(P))
N = ROOT / "data/raw/national"
sn = [r["ST_NM"] for r in read_dbf(N / "Admin2.dbf")]; ss = read_polygons(N / "Admin2.shp"); dn = read_dbf(N / "2011_Dist.dbf"); ds = read_polygons(N / "2011_Dist.shp")
norm = lambda s: re.sub(r"[^a-z]", "", s.lower().replace("&", "and").replace("islands", "island").replace("the ", ""))
dist_by_state = collections.defaultdict(list)
for k, d in enumerate(dn): dist_by_state[norm(d["ST_NM"])].append(k)
st_pop = collections.Counter(); di_pop = collections.Counter(); lost = 0.0
for p, lo, la in zip(P, LO, LA):
    i = locate(lo, la, ss)
    if i < 0: lost += p; continue
    s = sn[i]; st_pop[s] += p
    for k in dist_by_state.get(norm(s), range(len(dn))):
        if locate(lo, la, [ds[k]]) == 0: di_pop[(s, dn[k]["DISTRICT"])] += p; break
states = {}
try: states = {norm(s["state"]): s for s in json.load(open(ROOT / "data/app/states.json"))["states"]}
except Exception: pass
rows = []
for s, p in st_pop.items():
    v = states.get(norm(s)); r = {"state": s, "population": round(p)}
    if v: r.update({"evs": v["Total"], "evs_per_100k": round(100000 * v["Total"] / p, 1), "public_plugs_needed_per_100k": round(100000 * v["public_plugs_needed"] / p, 2)})
    rows.append(r)
rows.sort(key=lambda r: -r["population"])
out = {"source": "WorldPop India 2020 1 km (constrained-to-UN not applied); outlines DataMeet Census 2011", "india_population_in_file": round(float(pop.sum())), "outside_any_state_pct": round(100 * lost / float(pop.sum()), 2),
       "states": rows, "districts": [{"state": s, "district": d, "population": round(p)} for (s, d), p in di_pop.most_common(60)], "n_districts_with_population": len(di_pop)}
json.dump(out, open(ROOT / "data/app/national_pop.json", "w"), indent=1)
print(out["outside_any_state_pct"], "% outside any state outline"); [print(r) for r in rows[:8]]
