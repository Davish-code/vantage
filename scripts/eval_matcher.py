"""Usage: python scripts/eval_matcher.py [filled_dir]     (default data/labelling/filled)
Put the four teammates' filled .xlsx sheets (pair_sheet_*.xlsx) in data/labelling/filled/ and run this.
Writes outputs/matcher_eval.json and data/app/matcher_eval.json:
  precision / recall / F1 of the 50 m rule (weighted to the real mix of distance bands), a sweep over thresholds,
  how often people said 'unsure', and agreement between labellers on the 20 shared pairs (Cohen's kappa)."""
import csv, json, pathlib, sys, collections
from openpyxl import load_workbook
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.registry.evaluate import prf, threshold_sweep, cohen_kappa
from vantage.registry.resolve import DIST_M
fd = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/labelling/filled"
key = {r["pair_id"]: r for r in csv.DictReader(open(ROOT / "data/labelling/pair_key.csv"))}
labels = collections.defaultdict(dict)                     # pair -> labeller -> label
for f in sorted(fd.glob("pair_sheet_*.xlsx")):
    who = f.stem.replace("pair_sheet_", "")
    for r in load_workbook(f, read_only=True)["pairs"].iter_rows(min_row=2, values_only=True):
        if r and len(r) > 1 and r[0] and r[1]:
            lab = str(r[1]).strip().lower()
            if lab in ("same", "different", "unsure"): labels[r[0]][who] = lab
if not labels: sys.exit(f"No filled sheets found in {fd}")
final = {}
for pid, d in labels.items():
    votes = collections.Counter(v for v in d.values() if v != "unsure")
    if votes: final[pid] = votes.most_common(1)[0][0] if len(votes) == 1 or votes.most_common(2)[0][1] > votes.most_common(2)[1][1] else "unsure"
    else: final[pid] = "unsure"
items = [(final[p], float(key[p]["distance_m"]), float(key[p]["weight"])) for p in final if final[p] in ("same", "different")]
whos = sorted({w for d in labels.values() for w in d}); kap = {}
shared = [p for p in key if key[p]["shared"] == "yes" and p in labels]
for i, a in enumerate(whos):
    for b in whos[i + 1:]:
        k, n = cohen_kappa([labels[p].get(a) for p in shared], [labels[p].get(b) for p in shared]); kap[f"{a}-{b}"] = {"kappa": None if k != k else round(k, 2), "pairs": n}
out = {"labelled_pairs": len(final), "usable_pairs": len(items), "unsure_pct": round(100 * sum(v == "unsure" for v in final.values()) / len(final), 1),
       "matcher_rule": f"same if closer than {DIST_M:.0f} m", "at_50m": prf(items, lambda d: d < DIST_M), "threshold_sweep": threshold_sweep(items),
       "labeller_agreement_on_shared_pairs": kap, "labellers": whos,
       "note": "Pairs were sampled in distance bands and weighted back to the true mix. Unsure pairs are left out, so results describe the pairs people could judge."}
json.dump(out, open(ROOT / "outputs/matcher_eval.json", "w"), indent=1); json.dump(out, open(ROOT / "data/app/matcher_eval.json", "w"), indent=1)
print(json.dumps(out, indent=1))
