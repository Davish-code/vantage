"""Usage: python scripts/run_network_mode.py     (needs data/raw/pois/road_graph.npz, written by scripts/process_osm_xml.py)
ROAD-NETWORK MODE (Round 1: road travel time from the OSM network). Re-runs the headline question with REAL road distances
(shortest drivable path, Dijkstra) instead of straight line x 1.3, keeping the same time budget (10 min x 24 km/h = 4.0 km on the road for
light vehicles, 6.5 km for cars). Writes data/app/network_mode.json: served today and after the VANTAGE plan in both modes, so
the effect of the straight-line shortcut is on the table. Skips politely if the road graph file does not exist."""
import json, sys, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
if not (ROOT / "data/raw/pois/road_graph.npz").exists():
    print("road_graph.npz not found: run  python scripts/process_osm_xml.py data/raw/osm/NewDelhi.osm.gz  first (this step is skipped)."); sys.exit(0)
from vantage.optimize.live import optimize
out = {"note": "Same demand, same sites, same judge. Only the distance changes: straight line x 1.3 (committed) vs shortest road path (measured on OpenStreetMap).", "runs": []}
for g, B in (("light", 300), ("car", 90)):
    row = {"group": g, "plugs": B}
    for net, key in ((False, "straight_line"), (True, "road_network")):
        t = time.time(); r = optimize(g, B, network=net)
        row[key] = {"served_now": r["served_now"], "served_after": r["served_after"], "best_simple_rule": max(r["rule_demand_proportional"], r["rule_uncovered_greedy"]), "sites_used": r["sites_used"], "seconds": r["seconds"]}
        print(g, key, row[key], flush=True)
    out["runs"].append(row)
json.dump(out, open(ROOT / "data/app/network_mode.json", "w"), indent=1); print("wrote data/app/network_mode.json")
