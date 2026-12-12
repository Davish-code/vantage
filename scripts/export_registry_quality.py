"""Usage: python scripts/export_registry_quality.py   -> data/app/registry_quality.json, data/app/kw_ledger.json
Registry facts for the app: source ledger, how complete each field is, kW ledger, last change-log entry."""
import csv, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.registry.ledger import kw_ledger
st = list(csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv", encoding="utf-8")))
led = json.load(open(ROOT / "data/interim/ledger_v0.json"))
def cov(f): return round(100 * sum(1 for r in st if r.get(f) not in ("", None)) / len(st), 1)
fields = {"name": cov("name"), "operator": cov("operator"), "points (plug count)": cov("points"), "max power (kW)": cov("power_kw_max"), "connector types": cov("connectors"),
          "first seen (record created)": cov("first_seen"), "last seen (last check or update)": cov("last_seen")}
L = kw_ledger(st); json.dump(L, open(ROOT / "data/app/kw_ledger.json", "w"), indent=1)
chg = None
p = ROOT / "data/app/changelog.json"
if p.exists(): c = json.load(open(p)); chg = {"label": c["label"], "date": c["date"], **c["summary"], "added_examples": c["added"][:10]}
firsts = sorted(r["first_seen"][:4] for r in st if r.get("first_seen"))
out = {"registry_stations": len(st), "raw_records_before_merge": led["raw_records"], "raw_by_source": led["raw_by_source"], "merged_away": led["merged_away"],
       "multi_source_stations": led["multi_source"], "field_completeness_pct": fields, "kw_ledger": L, "last_change": chg,
       "first_seen_by_year": {y: firsts.count(y) for y in sorted(set(firsts))},
       "first_seen_warning": "most OpenChargeMap records were created in one 2024 bulk upload, so creation dates do NOT show when chargers were installed; they cannot back-test the adequacy index."}
json.dump(out, open(ROOT / "data/app/registry_quality.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("registry_stations", "raw_records_before_merge", "raw_by_source", "field_completeness_pct", "first_seen_by_year", "last_change")}, indent=1)[:1800])
