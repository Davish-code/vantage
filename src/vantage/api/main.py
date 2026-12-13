"""VANTAGE-DECIDE API. Run from the project folder:  uvicorn vantage.api.main:app --app-dir src --port 8000
It only READS the files made by scripts/export_app_data.py (data/app/*.json) and serves the web page in web/.
"""
import json, os, pathlib
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = pathlib.Path(__file__).resolve().parents[3]
DATA, WEB = ROOT / "data" / "app", ROOT / "web"
app = FastAPI(title="VANTAGE", description="EV charging adequacy, forecast and siting for Delhi-NCR. INDICATIVE.")
LAYERS = {"cells", "stations", "sites", "scenarios", "summary", "cai", "allocation", "baselines", "forecast_monthly", "heavy", "districts", "assumptions", "sensitivity", "registry_quality", "matcher_eval", "changelog", "kw_ledger", "requirement", "holdout", "trust", "plan", "costaware", "national", "viirs_check", "landcover_check", "census", "national_pop", "forecast_ml", "forecast_states", "crosscheck_ortools", "hex_national", "network_mode", "corridor_nh16", "corridor", "curve", "states", "home", "fleet", "depots", "hex", "poi", "circuity", "state_shapes", "hex_national_geo"}

# Optional PostGIS backend: set VANTAGE_USE_DB=1 after scripts/load_postgis.py. ANY database problem falls back to the JSON files.
DB_URL = os.environ.get("VANTAGE_DB_URL", "postgresql://vantage:vantage123@localhost:5432/vantage")
def db_query(sql, args=()):
    if os.environ.get("VANTAGE_USE_DB") != "1": return None
    try:
        import psycopg
        with psycopg.connect(DB_URL, connect_timeout=3) as con, con.cursor() as cur:
            cur.execute(sql, args); return cur.fetchall()
    except Exception:
        return None

@app.get("/api/health")
def health():
    ok = db_query("SELECT count(*) FROM vantage.station")
    return {"status": "ok", "backend": "postgis" if ok else "json files", "stations_in_db": ok[0][0] if ok else None, "files": sorted(p.stem for p in DATA.glob("*.json"))}

@app.get("/api/near")
def near(lat: float, lon: float, km: float = 3.0, cls: str = ""):
    """Stations within km of a point (PostGIS ST_DWithin on a geography, so distance is real metres)."""
    rows = db_query("""SELECT id, name, cls, points, round((ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography)/1000)::numeric,2)
                       FROM vantage.station WHERE ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography, %s) AND (%s = '' OR cls = %s) ORDER BY 5""",
                    (lon, lat, lon, lat, km * 1000, cls, cls))
    if rows is None: raise HTTPException(503, "PostGIS not active: run scripts/load_postgis.py and set VANTAGE_USE_DB=1")
    return [{"id": r[0], "name": r[1], "cls": r[2], "points": r[3], "km": float(r[4])} for r in rows]

@app.get("/api/where")
def where(lat: float, lon: float):
    """Which Delhi district is this point in, and how trustworthy / under-served is the 1 km cell next to it?"""
    d = db_query("SELECT name FROM vantage.district WHERE ST_Contains(geom, ST_SetSRID(ST_MakePoint(%s,%s),4326))", (lon, lat))
    c = db_query("""SELECT idx, pop, grade, cai_light_wi, cai_car_wi FROM vantage.cell ORDER BY geom <-> ST_SetSRID(ST_MakePoint(%s,%s),4326) LIMIT 1""", (lon, lat))
    if c is None: raise HTTPException(503, "PostGIS not active: run scripts/load_postgis.py and set VANTAGE_USE_DB=1")
    g = {2: "decision-grade", 1: "indicative", 0: "low confidence"}
    return {"district": d[0][0] if d else None, "cell": {"idx": c[0][0], "pop": c[0][1], "trust": g.get(c[0][2]), "cai_light": c[0][3], "cai_car": c[0][4]}}

@app.get("/api/layers/{name}")
def layer(name: str):
    if name not in LAYERS: raise HTTPException(404, f"unknown layer {name}; use one of {sorted(LAYERS)}")
    row = db_query("SELECT doc::text FROM vantage.layer_json WHERE name = %s", (name,))
    if row:
        from fastapi.responses import Response
        return Response(row[0][0], media_type="application/json")
    f = DATA / f"{name}.json"
    if not f.exists(): raise HTTPException(503, "run scripts/export_app_data.py first")
    return FileResponse(f, media_type="application/json")

@app.get("/api/optimize")
def optimize_live(group: str = "light", plugs: int = 300, crore: float = 0.0, network: int = 0, grid: float = 1.0):
    """Run the siting optimizer now (Round 1: live, under 60 s). group = light|car. Budget in plugs, or in crore rupees if crore > 0."""
    if group not in ("light", "car"): raise HTTPException(400, "group must be light or car")
    if not (1 <= plugs <= 1000) or not (0 <= crore <= 40): raise HTTPException(400, "plugs 1-1000, crore 0-40")
    try:
        from vantage.optimize.live import optimize
        return optimize(group, plugs, crore or None, network=bool(network), stress=min(max(grid, 0.25), 1.5))
    except FileNotFoundError as e:
        raise HTTPException(503, f"data file missing: {e.filename}")

@app.get("/")
def home(): return FileResponse(WEB / "index.html")

app.mount("/static", StaticFiles(directory=WEB), name="static")
