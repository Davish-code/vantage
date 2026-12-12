"""Usage: python scripts/build_national.py      (after run_states.py)   Writes data/app/national.json
NATIONAL LAYER (Round 1: national registry, district/state CAI, completeness).
Plain-language steps:
 1. Read the OpenChargeMap export for India (data/raw/national/ocm_india.json, ~1,900 stations).
 2. Put every station into its STATE and DISTRICT by point-in-polygon (DataMeet outlines; pure Python reader, no GIS install).
 3. Per state: stations, charge points, fast points, compared with the state's EVs (VAHAN) and the plugs the queue model says are needed.
 4. COMPLETENESS LEDGER: OpenChargeMap is volunteer data. We know one benchmark: Delhi officially ~1,919 stations vs what OCM holds.
    So every state ratio is a LOWER BOUND on supply, never a claim of 'no chargers'.
Writes: states table, 640-district station counts, station dots for the map."""
import json, re, sys, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.national.shp import read_dbf, read_polygons, locate
N = ROOT / "data/raw/national"
ocm = json.load(open(N / "ocm_india.json"))
sn = [r["ST_NM"] for r in read_dbf(N / "Admin2.dbf")]; ss = read_polygons(N / "Admin2.shp")
dn = read_dbf(N / "2011_Dist.dbf"); ds = read_polygons(N / "2011_Dist.shp")
def norm(s): return re.sub(r"[^a-z]", "", s.lower().replace("&", "and").replace("islands", "island").replace("the ", ""))
ALIAS = {"jammuandkashmir": "jammuandkashmir", "dadraandnagarhavelianddamananddiu": "dadraandnagarhavelianddamananddiu"}
sidx = {norm(n): i for i, n in enumerate(sn)}
for p in ocm:
    i = locate(p["lon"], p["lat"], ss); p["state"] = sn[i] if i >= 0 else None
    if i >= 0:
        j = locate(p["lon"], p["lat"], [s if (d["ST_NM"] and True) else None for s, d in zip(ds, dn)]) if False else -1
# district lookup only inside the state's districts (fast): index districts by bbox first
dist_by_state = collections.defaultdict(list)
for k, d in enumerate(dn): dist_by_state[norm(d["ST_NM"])].append(k)
for p in ocm:
    p["district"] = None
    if p["state"]:
        cand = dist_by_state.get(norm(p["state"]), []) or range(len(dn))
        for k in cand:
            if locate(p["lon"], p["lat"], [ds[k]]) == 0: p["district"] = dn[k]["DISTRICT"]; break
states = {s["state"]: s for s in json.load(open(ROOT / "data/app/states.json"))["states"]}
byk = {norm(k): k for k in states}
agg = collections.defaultdict(lambda: {"stations": 0, "points": 0, "fast_points": 0, "fast_stations": 0})
unplaced = 0
for p in ocm:
    if not p["state"]: unplaced += 1; continue
    a = agg[p["state"]]; a["stations"] += 1; a["points"] += p["points"]; a["fast_stations"] += int(p["fast"]); a["fast_points"] += p["points"] if p["fast"] else 0
rows = []; unmatched = []
for s_name, a in agg.items():
    vk = byk.get(norm(s_name))
    if vk is None: unmatched.append(s_name)
    v = states.get(vk) if vk else None
    r = {"state": s_name, **a}
    if v:
        r.update({"evs": v["Total"], "plugs_needed_today": v["public_plugs_needed"], "evs_per_ocm_point": round(v["Total"] / max(a["points"], 1), 1),
                  "ocm_points_vs_needed": round(a["points"] / max(v["public_plugs_needed"], 1), 2)})
    rows.append(r)
for vk, v in states.items():   # states with EVs but no OCM station at all
    if norm(vk) not in {norm(r["state"]) for r in rows}:
        rows.append({"state": vk, "stations": 0, "points": 0, "fast_points": 0, "fast_stations": 0, "evs": v["Total"], "plugs_needed_today": v["public_plugs_needed"], "evs_per_ocm_point": None, "ocm_points_vs_needed": 0.0})
rows.sort(key=lambda r: -(r.get("evs") or 0))
# ---- PM E-DRIVE national allocation by state (Round 1 section 3.4): 22,100 fast 4W / 1,800 e-bus / 48,400 e-2W/3W ----
import math, csv
from vantage.params import GROUPS, PEAK_SHARE, WMAX_MIN, CS2
from vantage.adequacy.queue_model import station_ok
from vantage.heavy.heavy import BUS, plugs_needed
def pooled(erl, s):
    c = max(1, int(math.ceil(erl)))
    while not station_ok(c, erl, s, WMAX_MIN, CS2): c += 1
    return c
def need(n, g): return pooled(n * GROUPS[g]["sessions"] * PEAK_SHARE * GROUPS[g]["s"] / 60.0, GROUPS[g]["s"]) if n > 0 else 0
BUDGET = {"e-4W fast": 22100, "e-bus": 1800, "e-2W/3W": 48400}
vah = {r["state"]: r for r in csv.DictReader(open(ROOT / "data/raw/vahan/state_ev_by_class.csv"))}
need_c = {"e-4W fast": {}, "e-bus": {}, "e-2W/3W": {}}
for st, r in vah.items():
    need_c["e-4W fast"][st] = need(float(r["Car"]), "car"); need_c["e-2W/3W"][st] = need(float(r["2W"]) + float(r["3W"]), "light"); need_c["e-bus"][st] = plugs_needed(float(r["Bus"]), BUS)
ocm_fast = {norm(r["state"]): r["fast_points"] for r in rows}; ocm_slow = {norm(r["state"]): r["points"] - r["fast_points"] for r in rows}
def split(total, w):
    tot = sum(w.values()); raw = {k: total * v / tot for k, v in w.items()} if tot else {k: 0 for k in w}
    base = {k: int(v) for k, v in raw.items()}; left = total - sum(base.values())
    for k in sorted(raw, key=lambda k: raw[k] - base[k], reverse=True)[:left]: base[k] += 1
    return base
alloc = {"rule": "Rule A (main): each class budget is shared across states in proportion to the plugs the queue model says that state needs for that class. Rule B (check): same, but states first lose the OpenChargeMap fast points (for 4W) or slow points (for 2W/3W) already known there (a lower bound on supply, so B is a sensitivity, not a recommendation).",
         "budgets": BUDGET, "rows": []}
A = {c: split(BUDGET[c], need_c[c]) for c in BUDGET}
B = {}
for c in BUDGET:
    gap = {st: max(need_c[c][st] - ({"e-4W fast": ocm_fast, "e-2W/3W": ocm_slow, "e-bus": {}}[c].get(norm(st), 0)), 0) for st in need_c[c]}; B[c] = split(BUDGET[c], gap)
for st in vah:
    alloc["rows"].append({"state": st, **{f"A {c}": A[c][st] for c in BUDGET}, **{f"B {c}": B[c][st] for c in BUDGET}, **{f"need {c}": need_c[c][st] for c in BUDGET}})
alloc["rows"].sort(key=lambda r: -(r["A e-2W/3W"] + r["A e-4W fast"]))
dc = collections.Counter((p["state"], p["district"]) for p in ocm if p["district"])
districts = sorted([{"state": s, "district": d, "stations": n} for (s, d), n in dc.items()], key=lambda r: -r["stations"])
delhi = agg.get("Delhi", {}).get("stations", 0)
out = {"source": "OpenChargeMap export (openchargemap.org, open data) + DataMeet state/district outlines (Census 2011)",
       "totals": {"stations": len(ocm), "placed_in_a_state": len(ocm) - unplaced, "points": sum(p["points"] for p in ocm), "districts_with_a_station": len(districts), "districts_total": len(dn), "states_total": len(sn)},
       "completeness_ledger": {"benchmark": "Delhi: official ~1,919 stations", "ocm_delhi_stations": delhi, "ocm_share_of_official_delhi_pct": round(100 * delhi / 1919, 1),
            "reading": "OpenChargeMap holds only a fraction of the official count even in Delhi, so every state figure here is a LOWER BOUND on supply. A low number means 'not in this open dataset', not 'no chargers'. Official state lists (BEE/PM E-DRIVE portal) would replace this layer; the code path is the same."},
       "allocation": alloc, "states": rows, "top_districts": districts[:40], "unmatched_state_names": unmatched,
       "dots": [[p["lat"], p["lon"], int(p["fast"])] for p in ocm]}
json.dump(out, open(ROOT / "data/app/national.json", "w"), separators=(",", ":"))
print(out["totals"], out["completeness_ledger"]["ocm_share_of_official_delhi_pct"], "unmatched:", unmatched)
for r in rows[:12]: print(r)
