"""Usage: python scripts/add_official_list.py path\\to\\list.csv [--dry-run]
PLUG-AND-PLAY loader for ANY station list (Switch Delhi / BEE EV Yatra / an operator / DTL). Needs only a CSV with a latitude and longitude column.
Header names are recognised loosely: lat|latitude, lon|lng|long|longitude, name|station|station_name, operator|network|owner,
power_kw|kw|capacity_kw, points|chargers|guns|connectors|no_of_chargers, type|current|charger_type (AC/DC).
Rules: a row within 30 m of a registry station is NOT added again (it is only counted as 'matched'); rows outside Delhi-NCR are skipped;
class = dc_fast if type contains DC or power >= 20 kW, else ac_slow. New rows get sources='official_list'. Safe to re-run (old official_list rows are replaced).
IMPORTANT (honest limit): the model scales the 229-row registry up to the official total of ~1,919 (SCALE in live.py / run_*.py). After a REAL
full list is merged that scale factor must be revisited; tell Claude when the file arrives and it is re-derived from the merged count."""
import csv, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from vantage.registry.zones import load_zones, assign_zone
ROOT = pathlib.Path(__file__).resolve().parents[1]
if len(sys.argv) < 2: sys.exit(__doc__)
dry = "--dry-run" in sys.argv; src = pathlib.Path(sys.argv[1])
ALIAS = dict(lat=("lat", "latitude"), lon=("lon", "lng", "long", "longitude"), name=("name", "station", "station_name", "location"), operator=("operator", "network", "owner", "cpo"),
             kw=("power_kw", "kw", "capacity_kw", "power"), pts=("points", "chargers", "guns", "connectors", "no_of_chargers", "count"), typ=("type", "current", "charger_type", "charger type"))
rows = list(csv.DictReader(open(src, encoding="utf-8-sig"))); hdr = {h.strip().lower(): h for h in rows[0]} if rows else {}
col = {k: next((hdr[a] for a in v if a in hdr), None) for k, v in ALIAS.items()}
if not col["lat"] or not col["lon"]: sys.exit(f"Could not find latitude/longitude columns. Headers seen: {list(hdr)}")
zones = load_zones(ROOT / "data/raw/chargers/ncr_boundaries.geojson")
def km(a, b, c, d): return 111.195 * math.hypot(a - c, (b - d) * math.cos(math.radians((a + c) / 2)))
reg = list(csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv", encoding="utf-8"))); cols = list(reg[0].keys())
base = [r for r in reg if r["sources"] != "official_list"]
new, matched, outside, bad = [], 0, 0, 0
for i, r in enumerate(rows, 1):
    try: la, lo = float(r[col["lat"]]), float(r[col["lon"]])
    except Exception: bad += 1; continue
    z = assign_zone(la, lo, zones)
    if z[0] == "outside": outside += 1; continue
    if any(km(la, lo, float(b["lat"]), float(b["lon"])) < 0.03 for b in base + [dict(lat=n["lat"], lon=n["lon"]) for n in new]): matched += 1; continue
    kw = 0.0
    try: kw = float((r.get(col["kw"]) or "0").split()[0]) if col["kw"] else 0.0
    except Exception: pass
    typ = (r.get(col["typ"]) or "").upper() if col["typ"] else ""; dc = "DC" in typ or kw >= 20
    try: pts = max(1, int(float(r[col["pts"]]))) if col["pts"] and r.get(col["pts"]) else 1
    except Exception: pts = 1
    new.append(dict(station_id=f"OFC{i:05d}", lat=str(la), lon=str(lo), name=(r.get(col["name"]) or "").strip().lower() if col["name"] else "", operator=(r.get(col["operator"]) or "").strip().lower() if col["operator"] else "",
        cls="dc_fast" if dc else "ac_slow", points=str(pts), n_records="1", sources="official_list", state="Delhi" if z[0] == "Delhi" else "", verification_score="0.9", last_checked="2026-12",
        name_conflict="False", is_synthetic="False", status="listed", zone=z[0], zone_role=z[1], p_dc_fast="", p_ac_slow="", p_swap="", cls_basis="observed",
        share_car="1.0" if dc else "0.0", share_light="0.0" if dc else "1.0", power_kw_max=str(kw or ""), connectors="", last_seen="", first_seen=""))
print(f"{len(rows)} rows read | {len(new)} NEW stations ({sum(1 for n in new if n['cls']=='dc_fast')} fast, {sum(1 for n in new if n['cls']=='ac_slow')} slow) | {matched} already in registry (within 30 m) | {outside} outside Delhi-NCR | {bad} bad coordinates")
if dry: print("dry run: nothing written"); sys.exit()
for f in ("registry_v0.csv", "registry_v1_classified.csv"):
    p = ROOT / "data/interim" / f; old = [r for r in csv.DictReader(open(p, encoding="utf-8")) if r["sources"] != "official_list"]
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore", restval=""); w.writeheader(); w.writerows(old + new)
print("registry updated. Now rerun:  python scripts/run_all.py --from run_adequacy   (and tell Claude about the scale factor)")
