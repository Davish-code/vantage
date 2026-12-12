"""Usage: python scripts/build_census.py      (needs: pip install openpyxl xlrd;  files in data/raw/census/)   Writes data/app/census.json
CENSUS 2011 LAYER (Round 1 data layer: Census). Files used:
  DDW_PCA0000_2011_Indiastatedist.xlsx  - Primary Census Abstract: households, population, workers for India / every state / every district (Total, Rural, Urban)
  DDW-HL0101-0000.xls                   - Houselisting table H-1: census houses by use (residence, shop/office, school, hotel ...), by state
What it gives the model and the jury:
  1. CROSS-CHECK of our population grid: WorldPop 2020 by state vs Census 2011 (growth ratio should be about 1.10-1.20; wildly different = a problem).
  2. Household size and urban share per state; work participation and share of 'other workers' (office/service jobs) as a proxy for work-place charging.
  3. Shop/office census houses per 1,000 residents per state: how commercial a state is (destination-charging proxy).
  4. Delhi's 9 Census districts (2011) with population and households.
Census 2011 is OLD (13+ years) and says nothing about vehicles or apartments: it is context and validation, not a demand driver."""
import json, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; C = ROOT / "data/raw/census"
try: import openpyxl, xlrd
except ImportError: sys.exit("pip install openpyxl xlrd   (then run again)")
if not (C / "DDW_PCA0000_2011_Indiastatedist.xlsx").exists(): print("Census files not found in data/raw/census (step skipped)."); sys.exit(0)
norm = lambda s: re.sub(r"[^a-z]", "", str(s).lower().replace("&", "and").replace("islands", "island").replace("nct of ", "").replace("the ", ""))
ws = openpyxl.load_workbook(C / "DDW_PCA0000_2011_Indiastatedist.xlsx", read_only=True).worksheets[0]; rows = list(ws.iter_rows(values_only=True)); H = {h: i for i, h in enumerate(rows[0])}
g = lambda r, k: float(r[H[k]] or 0)
S, D, INDIA = {}, [], None
for r in rows[1:]:
    if r[H["Level"]] == "India" and r[H["TRU"]] == "Total": INDIA = g(r, "TOT_P")
    if r[H["Level"]] == "STATE":
        d = S.setdefault(r[H["Name"]], {}); d[r[H["TRU"]]] = {k: g(r, k) for k in ("No_HH", "TOT_P", "TOT_WORK_P", "MAIN_OT_P")}
    elif r[H["Level"]] == "DISTRICT" and r[H["State"]] == "07" and r[H["TRU"]] == "Total":
        D.append({"district": r[H["Name"]], "population_2011": int(g(r, "TOT_P")), "households_2011": int(g(r, "No_HH"))})
shop = {}
sh = xlrd.open_workbook(C / "DDW-HL0101-0000.xls").sheet_by_index(0)
for i in range(sh.nrows):
    v = sh.row_values(i)
    if v[0] == "HL0101" and str(v[5]).startswith("STATE") and v[6] == "Total": shop[norm(str(v[5]).replace("STATE -", ""))] = float(v[12] or 0)
pop20 = {}
try: pop20 = {norm(x["state"]): x["population"] for x in json.load(open(ROOT / "data/app/national_pop.json"))["states"]}
except Exception: pass
MERGE = {"andhrapradesh": ["andhrapradesh", "telangana"], "jammuandkashmir": ["jammuandkashmir", "ladakh"], "daman": ["dadraandnagarhavelianddamananddiu"]}   # 2011 boundaries differ from today's
out_rows = []
for name, d in S.items():
    t = d.get("Total");  u = d.get("Urban", {"TOT_P": 0})
    if not t: continue
    k = norm(name); keys = MERGE.get(k, [k]); w = sum(pop20.get(x, 0) for x in keys) or None
    out_rows.append({"state": name.title().replace("Nct Of ", ""), "population_2011": int(t["TOT_P"]), "households_2011": int(t["No_HH"]), "persons_per_household": round(t["TOT_P"] / max(t["No_HH"], 1), 2),
                     "urban_share_pct": round(100 * u["TOT_P"] / max(t["TOT_P"], 1), 1), "work_participation_pct": round(100 * t["TOT_WORK_P"] / max(t["TOT_P"], 1), 1),
                     "other_workers_share_pct": round(100 * t["MAIN_OT_P"] / max(t["TOT_WORK_P"], 1), 1), "shop_office_houses_per_1000": round(1000 * shop.get(k, 0) / t["TOT_P"], 1) if shop.get(k) else None,
                     "worldpop_2020": w, "growth_2011_to_2020": round(w / t["TOT_P"], 2) if w else None})
dd = [r for r in out_rows if norm(r["state"]) in ("dadraandnagarhaveli", "damananddiu")]
if len(dd) == 2:
    out_rows = [r for r in out_rows if r not in dd]; P = sum(r["population_2011"] for r in dd); Hh = sum(r["households_2011"] for r in dd); w = pop20.get("dadraandnagarhavelianddamananddiu")
    out_rows.append({"state": "Dadra And Nagar Haveli And Daman And Diu", "population_2011": P, "households_2011": Hh, "persons_per_household": round(P / max(Hh, 1), 2), "urban_share_pct": None, "work_participation_pct": None,
                     "other_workers_share_pct": None, "shop_office_houses_per_1000": None, "worldpop_2020": w, "growth_2011_to_2020": round(w / P, 2) if w else None})
out_rows.sort(key=lambda r: -r["population_2011"])
res = {"source": "Census of India 2011 (Primary Census Abstract; Houselisting H-1) vs WorldPop 2020", "states": [r for r in out_rows if r["state"].upper() != "INDIA"], "delhi_districts_2011": D,
       "note": "2011 boundaries: Telangana is inside Andhra Pradesh and Ladakh inside Jammu & Kashmir, so those are merged on the WorldPop side. Census says nothing about vehicles or apartments.", "india_2011": int(INDIA) if INDIA else None}
json.dump(res, open(ROOT / "data/app/census.json", "w"), indent=1); print(len(res["states"]), "states;", len(D), "Delhi districts;", "India 2011:", res["india_2011"])
for r in res["states"][:6]: print(r)
print(D[:3])
