"""Usage: python scripts/run_fleet.py     Writes data/app/fleet.json
FLEET FLAG. Plain-language: some chargers belong to taxi/bus fleets and are not open to the public. They should not count as public capacity.
Rule (name/operator keywords, a HEURISTIC, shown to the user): depot, bus, DTC, DIMTS, BluSmart, Zypp, Evera, Snap-E, Uber, Ola, cab, taxi, fleet.
We list the flagged stations and report how much public capacity would change if they were removed."""
import csv, json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
PAT = re.compile(r"depot|\bbus\b|dtc|dimts|blu\s?smart|zypp|evera|snap-?e|\buber\b|\bola\b|fleet|\bcab\b|taxi", re.I)
reg = list(csv.DictReader(open(ROOT / "data/interim/registry_v1_classified.csv")))
fl = [r for r in reg if PAT.search((r["name"] or "") + " " + (r["operator"] or ""))]
tot = sum(float(r["points"]) for r in reg)
out = {"rule": PAT.pattern, "kind": "HEURISTIC on names and operators; most records have no name or operator, so this under-detects",
       "records": len(reg), "records_without_name_or_operator": sum(1 for r in reg if not (r["name"] or "").strip("() unnamed") and not r["operator"]),
       "flagged": [{"id": r["station_id"], "name": r["name"], "operator": r["operator"], "points": float(r["points"]), "zone": r["zone"]} for r in fl],
       "flagged_points": sum(float(r["points"]) for r in fl), "all_points": tot,
       "pct_points_removed": round(100 * sum(float(r["points"]) for r in fl) / tot, 2),
       "reading": "Flagged stations are kept in the registry but should be excluded from public capacity when confirmed. With the data we hold this is a very small effect; real fleet depot data would be needed to size it."}
json.dump(out, open(ROOT / "data/app/fleet.json", "w"), indent=1); print(len(fl), "flagged;", out["pct_points_removed"], "% of points")
