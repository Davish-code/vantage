"""Usage: python scripts/classify_unknown.py
Reads data/interim/registry_v0.csv, writes data/interim/registry_v1_classified.csv and
outputs/classifier_report.json.

Columns added: p_dc_fast, p_ac_slow, p_swap, cls_basis (observed | predicted | no_info),
share_car, share_light (how much of a station's points count for cars / for 2W+3W).
Rules (kept deliberately cautious):
 - observed types are never changed;
- an unknown station with no operator and no name has NO information -> stays 50/50, basis no_info;
 - an unknown with text gets probabilities; basis 'predicted' only if the top probability >= 0.70.
"""
import csv, json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vantage.registry.classify import CLASSES, make_model, evaluate, text_of, rule_class, known_vocab, has_known_word

rows = list(csv.DictReader(open(ROOT / "data/interim/registry_v0.csv")))
lab = [r for r in rows if r["cls"] in CLASSES]
X = [(text_of(r), float(r["points"] or 1)) for r in lab]; y = [r["cls"] for r in lab]
report = {"evaluation": evaluate(X, y)}
model = make_model().fit(X, y)
order = list(model.classes_)
vocab = known_vocab([a for a, _ in X])
n_rule = 0

n_pred = n_noinfo = 0
for r in rows:
    r.update(p_dc_fast="", p_ac_slow="", p_swap="")
    if r["cls"] in CLASSES:
        r["cls_basis"] = "observed"
        r["share_car"] = 1.0 if r["cls"] == "dc_fast" else 0.0
        r["share_light"] = 1.0 - r["share_car"]
        continue
    txt = text_of(r)
    if not txt:
        r["cls_basis"] = "no_info"; r["share_car"] = 0.5; r["share_light"] = 0.5; n_noinfo += 1
        continue
    rc = rule_class(txt)
    if rc:
        r["cls_basis"] = "rule"; n_rule += 1
        for c in CLASSES: r["p_" + c] = 0.9 if c == rc else 0.05
        r["share_car"] = 0.9 if rc == "dc_fast" else 0.1; r["share_light"] = round(1.0 - r["share_car"], 2)
        continue
    if not has_known_word(txt, vocab):          # words never seen in training: the model would only echo its prior
        r["cls_basis"] = "no_info"; r["share_car"] = 0.5; r["share_light"] = 0.5; n_noinfo += 1
        continue
    pr = dict(zip(order, model.predict_proba([(txt, float(r["points"] or 1))])[0]))
    for c in CLASSES: r["p_" + c] = round(float(pr[c]), 3)
    r["share_car"] = round(float(pr["dc_fast"]), 3); r["share_light"] = round(1.0 - float(pr["dc_fast"]), 3)
    r["cls_basis"] = "predicted" if max(pr.values()) >= 0.70 else "uncertain"
    n_pred += r["cls_basis"] == "predicted"
report["unknown_stations"] = {"total": sum(r["cls"] == "unknown" for r in rows), "no_operator_or_name": n_noinfo,
                              "with_text": sum(r["cls"] == "unknown" for r in rows) - n_noinfo, "confident_predictions": int(n_pred)}
report["warning"] = ("Labelled stations are mostly OpenChargeMap records (power known); unknowns are mostly OSM records with no tags. "
                     "The two groups differ, so treat predictions as soft probabilities, not facts.")
(ROOT / "outputs").mkdir(exist_ok=True)
json.dump(report, open(ROOT / "outputs/classifier_report.json", "w"), indent=2); print(json.dumps(report, indent=2))
with open(ROOT / "data/interim/registry_v1_classified.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("wrote data/interim/registry_v1_classified.csv")
