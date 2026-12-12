"""s27 tools: NH-16 converter, official-list loader (dry run), tight-grid live optimizer."""
import csv, json, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
def run(*a): return subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, cwd=ROOT)

def test_nh16_converter_joins_pieces_and_skips_parallel(tmp_path):
    line = [(22.57 - i * 0.05, 88.36 - i * 0.04) for i in range(200)]           # Kolkata end -> south-west
    feat = lambda c: {"type": "Feature", "properties": {}, "geometry": {"type": "LineString", "coordinates": [[lo, la] for la, lo in c]}}
    par = [(la + 0.0003, lo + 0.0003) for la, lo in line[60:120]]
    fs = [feat(line[120:][::-1]), feat(line[:61]), feat(par), feat(line[60:121])]   # shuffled, one reversed, one parallel
    g = tmp_path / "x.geojson"; g.write_text(json.dumps({"type": "FeatureCollection", "features": fs}))
    out = tmp_path / "line.json"; r = run("scripts/convert_nh16_geojson.py", g, "--out", out)
    d = json.loads(out.read_text()); assert d["pieces_used"] == 3 and d["pieces_total"] == 4, r.stdout
    assert abs(d["start"][0] - 22.57) < 1e-3 and d["length_km"] > 800

def test_official_list_dry_run_counts_and_writes_nothing(tmp_path):
    f = tmp_path / "l.csv"
    with open(f, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["Name", "Latitude", "Longitude", "Type", "Power_kW"])
        w.writerows([["a", 28.6139, 77.2090, "AC", 7.4], ["b", 19.07, 72.87, "DC", 60], ["c", "", "", "AC", 3.3]])
    reg = ROOT / "data/interim/registry_v1_classified.csv"; before = reg.read_bytes()
    r = run("scripts/add_official_list.py", f, "--dry-run")
    assert "3 rows read" in r.stdout and "1 outside" in r.stdout and "1 bad" in r.stdout and "dry run" in r.stdout, r.stdout + r.stderr
    assert reg.read_bytes() == before

def test_live_optimizer_tight_grid_label_and_sanity():
    sys.path.insert(0, str(ROOT / "src")); from vantage.optimize.live import optimize
    a = optimize("car", 30, stress=1.0); b = optimize("car", 30, stress=0.5)
    assert b["headroom"].startswith("tight") and a["headroom"].startswith("central")
    assert b["served_after"] >= b["served_now"] and b["served_after"] <= a["served_after"] + 0.01
