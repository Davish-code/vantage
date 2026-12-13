"""Usage: python scripts/selfcheck.py [--api http://127.0.0.1:8000]
One command that answers: 'is everything in place and sane before the demo?'
Plain-language: it opens every result file the web page uses, checks the key numbers are in a believable range, and (if the app is running)
asks the app for each layer. It prints PASS / WARN / FAIL per line. FAIL = fix before the demo. WARN = optional file missing (page still works)."""
import json, pathlib, re, sys, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]; APP = ROOT / "data/app"
api = sys.argv[sys.argv.index("--api") + 1] if "--api" in sys.argv else "http://127.0.0.1:8000"
res = []
def note(level, msg): res.append(level); print(f"{level:5s} {msg}")

# 1. every layer the API can serve
src = (ROOT / "src/vantage/api/main.py").read_text(encoding="utf-8")
layers = sorted(set(re.findall(r'"([a-z_0-9]+)"', re.search(r"LAYERS = \{(.*?)\}", src, re.S).group(1))))
OPTIONAL = {"hex", "hex_national", "poi", "crosscheck_ortools", "forecast_ml", "viirs_check", "landcover_check", "national_pop", "census", "network_mode", "circuity", "state_shapes", "hex_national_geo"}
data = {}
for name in layers:
    f = APP / f"{name}.json"
    if not f.exists(): note("WARN" if name in OPTIONAL else "FAIL", f"layer file missing: data/app/{name}.json" + ("  (optional step)" if name in OPTIONAL else "  -> run python scripts/run_all.py")); continue
    try: data[name] = json.load(open(f, encoding="utf-8"))
    except Exception as e: note("FAIL", f"{name}.json is not valid JSON: {e}")
note("PASS", f"{len(data)} of {len(layers)} layer files loaded")

# 2. believable ranges (catch a broken rerun before the jury does)
def chk(label, val, lo, hi):
    if val is None: note("FAIL", f"{label}: not found"); return
    note("PASS" if lo <= val <= hi else "FAIL", f"{label} = {val}  (expected {lo} to {hi})")
try:
    sc = data["forecast_monthly"]["scenarios"]
    t = {k: sum(c["stock_end"]["2030"] for c in v.values()) for k, v in sc.items()}
    chk("Delhi EVs end-2030, base", t["base"], 1_000_000, 2_000_000)
    note("PASS" if t["low"] < t["base"] < t["high"] else "FAIL", f"scenario order low < base < high: {t['low']:,} < {t['base']:,} < {t['high']:,}")
except Exception as e: note("FAIL", f"forecast scenarios unreadable: {e}")
try:
    s = data["summary"]; chk("stations in registry", s.get("n_stations"), 150, 5000)
except Exception: note("FAIL", "summary.json unreadable")
try:
    a = data["costaware"]; g = a["groups"]; note("PASS", "cost-aware plan present (" + ", ".join(g) + ")")
except Exception: note("WARN", "costaware.json not readable")
try:
    n = data["national"]; note("PASS", "national layer present")
except Exception: note("WARN", "national layer missing")
sens = data.get("sensitivity", {}).get("cases", [])
ids = {c["id"] for c in sens}
note("PASS" if {"base", "hr_stress"} <= ids else "WARN", "sensitivity has the tight-grid case (hr_stress)" if {"base", "hr_stress"} <= ids else "sensitivity lacks base / hr_stress")
for c in sens:
    for g, v in c["groups"].items():
        for k in ("served_now", "vantage"):
            if not 0 <= v[k] <= 1: note("FAIL", f"sensitivity {c['id']}/{g}/{k} outside 0..1: {v[k]}")
note("PASS", "sensitivity shares all within 0..1")

# 3. is the app alive, and does it read the JSON or the database?
try:
    h = json.load(urllib.request.urlopen(api + "/api/health", timeout=4)); note("PASS", f"API alive, backend = {h}")
    bad = []
    for name in layers:
        try: urllib.request.urlopen(f"{api}/api/layers/{name}", timeout=15).read(1)
        except Exception as e:
            if name not in OPTIONAL: bad.append(name)
    note("PASS" if not bad else "FAIL", "every required layer answers 200" if not bad else f"layers failing through the API: {bad}  (if the database is on, run python scripts/load_postgis.py)")
except Exception:
    note("WARN", f"API not reachable at {api} (start it with: uvicorn vantage.api.main:app --app-dir src --port 8000)")
print(f"\nSUMMARY: {res.count('PASS')} pass, {res.count('WARN')} warn, {res.count('FAIL')} fail")
sys.exit(1 if "FAIL" in res else 0)
