"""Usage: python scripts/add_ndmc.py
Adds the NDMC stations (official PDF 'Details of AC and DC Charging Stations ... NDMC Area') to the registry.
PDF rule: 1 AC station = 3 points of 3.3 kW (slow); 1 DC station = 1 point of 15 kW (fast).
Each site becomes two registry rows (an AC row and a DC row) at the same spot. Sites whose lat/lon are blank in
data/raw/chargers/ndmc_stations.csv are skipped until someone fills them in. Safe to re-run (old NDMC rows are replaced)."""
import csv, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
src = list(csv.DictReader(open(ROOT / "data/raw/chargers/ndmc_stations.csv", encoding="utf-8")))
def rows(site):
    n = site["name"].lower(); lat, lon = site["lat"], site["lon"]; out = []
    for kind, pts, cls, car, lt, kw in (("ac", 3 * int(site["ac_stations"]), "ac_slow", 0.0, 1.0, 3.3), ("dc", int(site["dc_stations"]), "dc_fast", 1.0, 0.0, 15.0)):
        if pts: out.append(dict(station_id=f"NDMC{int(site['site_no']):02d}{kind.upper()}", lat=lat, lon=lon, name=f"ndmc {n} ({kind})", operator="ndmc",
            cls=cls, points=str(pts), n_records="1", sources="ndmc_pdf", state="Delhi", verification_score="0.9", last_checked="2026-11", name_conflict="False", is_synthetic="False",
            status="listed", zone="Delhi", zone_role="core", p_dc_fast="", p_ac_slow="", p_swap="", cls_basis="observed", share_car=str(car), share_light=str(lt),
            power_kw_max=str(kw), connectors="ndmc pdf: AC 3.3 kW points" if kind == "ac" else "ndmc pdf: DC 15 kW points", last_seen="", first_seen=""))
    return out
new = [r for s in src if s["lat"] and s["lon"] for r in rows(s)]
for f in ("registry_v0.csv", "registry_v1_classified.csv"):
    p = ROOT / "data/interim" / f; old = list(csv.DictReader(open(p, encoding="utf-8"))); cols = list(old[0].keys())
    keep = [r for r in old if not r["station_id"].startswith("NDMC")]
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore", restval=""); w.writeheader(); w.writerows(keep + new)
print(f"{len(new)} registry rows added from {len(set(r['station_id'][:6] for r in new))} located sites; {sum(1 for s in src if not s['lat'])} sites still need coordinates")
print("points added: AC", sum(int(r['points']) for r in new if r['cls']=='ac_slow'), "DC", sum(int(r['points']) for r in new if r['cls']=='dc_fast'))
