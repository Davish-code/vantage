"""Usage: python scripts/registry_changelog.py OLD.csv NEW.csv [label]
Compares two registry snapshots and appends one line to data/interim/changelog.jsonl (and writes data/app/changelog.json = last entry).
Example: python scripts/registry_changelog.py data/interim/snapshots/registry_2026-11-29.csv data/interim/registry_v1_classified.csv "NDMC sites added" """
import csv, json, sys, pathlib, datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.registry.changelog import diff
old = list(csv.DictReader(open(sys.argv[1], encoding="utf-8"))); new = list(csv.DictReader(open(sys.argv[2], encoding="utf-8")))
label = sys.argv[3] if len(sys.argv) > 3 else "rebuild"
d = diff(old, new); d["label"] = label; d["date"] = datetime.date.today().isoformat(); d["old_file"] = sys.argv[1]; d["new_file"] = sys.argv[2]
with open(ROOT / "data/interim/changelog.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps(d) + "\n")
json.dump(d, open(ROOT / "data/app/changelog.json", "w"), indent=1)
print(label, d["summary"])
for a in d["added"][:8]: print("  + added", a["station"], a["name"], a["cls"], a["points"])
for c in d["changed"][:5]: print("  ~ changed", c["station"], c["changes"])
