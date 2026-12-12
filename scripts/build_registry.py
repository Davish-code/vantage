"""Usage: python scripts/build_registry.py [raw_dir] [out_dir]
Reads data/raw/chargers/*osm*.geojson and *ocm*.json, writes data/interim/registry_v0.csv and ledger_v0.json."""
import csv, json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.ingest.chargers import load_all
from vantage.registry.resolve import resolve, ledger
from vantage.registry.zones import load_zones, assign_zone

raw = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw" / "chargers"
out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data" / "interim"
out.mkdir(parents=True, exist_ok=True)
rows = load_all(raw)
st = resolve(rows)
bf = raw / 'ncr_boundaries.geojson'
if bf.exists():
    Z = load_zones(bf)
    for s_ in st:
        s_['zone'], s_['zone_role'] = assign_zone(s_['lat'], s_['lon'], Z)
with open(out / "registry_v0.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(st[0].keys())); w.writeheader(); w.writerows(st)
L = ledger(rows, st)
json.dump(L, open(out / "ledger_v0.json", "w"), indent=2)
if 'zone' in st[0]:
    from collections import Counter
    L['by_zone'] = dict(Counter(s_['zone'] for s_ in st))
    L['points_by_zone'] = {z: sum(s_['points'] for s_ in st if s_['zone'] == z) for z in L['by_zone']}
json.dump(L, open(out / 'ledger_v0.json', 'w'), indent=2)
print(json.dumps(L, indent=2))
