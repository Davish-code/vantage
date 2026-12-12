"""Usage: python scripts/make_pair_sheet.py
Builds the 200-pair labelling task: data/labelling/ has
  pair_sheet_<name>.xlsx  one sheet per teammate (20 shared pairs + 45 own pairs), with a dropdown in the label column
  pair_key.csv            the matcher's hidden answer + distance band + weight (do NOT share with labellers)
  README_labelling.txt    plain instructions
Pairs 1-20 are given to everybody so we can measure how much labellers agree with each other (Cohen's kappa)."""
import csv, pathlib, sys, json
from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Font, PatternFill, Alignment
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.ingest.chargers import load_all
from vantage.registry.pairs import candidate_pairs, stratified_sample, matcher_says_same, BANDS
NAMES = ["Sneha", "Akshay", "Palash", "Dipanjan"]
rows = load_all(ROOT / "data/raw/chargers"); pairs = candidate_pairs(rows); chosen = stratified_sample(pairs, 200)
out = ROOT / "data/labelling"; out.mkdir(parents=True, exist_ok=True)
def link(r): return f"https://www.google.com/maps/search/?api=1&query={r['lat']:.6f},{r['lon']:.6f}"
recs = []
for k, ((i, j, d), band, w) in enumerate(chosen, 1):
    a, b = rows[i], rows[j]
    recs.append(dict(pair_id=f"P{k:03d}", shared="yes" if k <= 20 else "", band=band, weight=round(w, 3), distance_m=round(d, 1), matcher_same=matcher_says_same(d), a=a, b=b))
with open(out / "pair_key.csv", "w", newline="", encoding="utf-8") as f:
    w_ = csv.writer(f); w_.writerow(["pair_id", "shared", "band", "weight", "distance_m", "matcher_says_same"])
    for r in recs: w_.writerow([r["pair_id"], r["shared"], r["band"], r["weight"], r["distance_m"], r["matcher_same"]])
HEAD = ["pair_id", "label (same / different / unsure)", "notes",
        "A: source", "A: name", "A: operator", "A: plugs", "A: lat,lon", "A: map link", "B: source", "B: name", "B: operator", "B: plugs", "B: lat,lon", "B: map link"]
def row(r):
    a, b = r["a"], r["b"]; pl = lambda x: "" if x["points"] is None else int(x["points"])
    return [r["pair_id"], "", "", a["source"], a["name"], a["operator"], pl(a), f"{a['lat']:.6f},{a['lon']:.6f}", link(a),
            b["source"], b["name"], b["operator"], pl(b), f"{b['lat']:.6f},{b['lon']:.6f}", link(b)]
shared = [r for r in recs if r["shared"]]; rest = [r for r in recs if not r["shared"]]
README = """HOW TO LABEL (about 45-60 minutes)
Each row is TWO records from our charger lists that are close to each other. Question: are they the SAME physical charging station?
1. Click the two map links (A and B). Use satellite view / street view if you need it.
2. In column B write one of:  same  /  different  /  unsure   (use the dropdown)
   same       = one charging location (same parking lot, same building, same pump), even if listed twice with different names.
   different  = two separate locations (e.g. two different malls or two stations on opposite sides of a road).
   unsure     = you cannot tell from the maps. It is fine to use this often; never guess.
3. Notes are optional (e.g. 'both inside DLF Mall').
(The distance between the two records is not shown on purpose, so it cannot bias your answer.)
Rules: do NOT look at the other teammates' sheets; do NOT use anything but maps and the information in the row. Save as .xlsx and send it back.
Pairs P001-P020 are given to everyone on purpose (we measure how much people agree)."""
(out / "README_labelling.txt").write_text(README, encoding="utf-8")
for n, name in enumerate(NAMES):
    wb = Workbook(); ws = wb.active; ws.title = "pairs"; ws.append(HEAD)
    for r in shared + rest[n::len(NAMES)]: ws.append(row(r))
    for c in ws[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F4E79"); c.alignment = Alignment(wrap_text=True, vertical="top")
    dv = DataValidation(type="list", formula1='"same,different,unsure"', allow_blank=True); ws.add_data_validation(dv); dv.add(f"B2:B{ws.max_row}")
    ws.freeze_panes = "C2"
    for col, wd in zip("ABCDEFGHIJKLMNO", (8, 16, 24, 8, 26, 22, 7, 20, 30, 8, 26, 22, 7, 20, 30)): ws.column_dimensions[col].width = wd
    ws2 = wb.create_sheet("instructions"); [ws2.append([l]) for l in README.splitlines()]; ws2.column_dimensions["A"].width = 130
    wb.save(out / f"pair_sheet_{name}.xlsx")
print({"pairs_total_available": len(pairs), "chosen": len(recs), "by_band": {b: sum(1 for r in recs if r["band"] == b) for b, _, _ in BANDS}, "per_sheet": len(shared) + len(rest[0::4])})
