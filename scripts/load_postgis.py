"""Usage: python scripts/load_postgis.py        (Docker + PostGIS must be running)
Loads VANTAGE into PostGIS so the API can answer real spatial questions from the database.
  schema vantage:  station (point), cell (1 km point + trust grade), district (polygon), layer_json (every other layer as JSON)
Connection: env VANTAGE_DB_URL or POSTGRES_* variables in .env.
Needs:  pip install "psycopg[binary]"   Safe to re-run: it rebuilds the schema each time."""
import json, os, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; APP = ROOT / "data/app"
sys.path.insert(0, str(ROOT / "src"))
import psycopg
from vantage.config import db_url
URL = db_url()
SPATIAL = {"stations", "cells", "districts"}
J = lambda n: json.load(open(APP / f"{n}.json", encoding="utf-8"))
with psycopg.connect(URL, autocommit=False) as con, con.cursor() as cur:
    cur.execute("CREATE EXTENSION IF NOT EXISTS postgis"); cur.execute("DROP SCHEMA IF EXISTS vantage CASCADE"); cur.execute("CREATE SCHEMA vantage")
    cur.execute("""CREATE TABLE vantage.station(id text PRIMARY KEY, name text, operator text, cls text, points real, zone text, sources text, geom geometry(Point,4326));
                   CREATE TABLE vantage.cell(idx int PRIMARY KEY, zone text, pop real, grade smallint, cai_light_wi real, cai_car_wi real, geom geometry(Point,4326));
                   CREATE TABLE vantage.district(name text PRIMARY KEY, geom geometry(Polygon,4326));
                   CREATE TABLE vantage.layer_json(name text PRIMARY KEY, doc jsonb NOT NULL);
                   CREATE INDEX ON vantage.station USING gist(geom); CREATE INDEX ON vantage.cell USING gist(geom); CREATE INDEX ON vantage.district USING gist(geom);""")
    for s in J("stations"):
        cur.execute("INSERT INTO vantage.station VALUES (%s,%s,%s,%s,%s,%s,%s,ST_SetSRID(ST_MakePoint(%s,%s),4326))",
                    (s["id"], s["name"], s["operator"], s["cls"], s["points"], s["zone"], s["sources"], s["lon"], s["lat"]))
    c = J("cells"); cai = J("cai")["cells"]; tr = J("trust")["grade"]; zn = c["zones"]
    for i in range(len(c["lat"])):
        cur.execute("INSERT INTO vantage.cell VALUES (%s,%s,%s,%s,%s,%s,ST_SetSRID(ST_MakePoint(%s,%s),4326))",
                    (i, zn[c["zone"][i]], c["pop"][i], tr[i], cai["light_wi"][i], cai["car_wi"][i], c["lon"][i], c["lat"][i]))
    for d in J("districts")["districts"]:
        ring = [(q[1], q[0]) for q in d["ring"]]            # file stores [lat, lon]; PostGIS wants lon lat
        if ring[0] != ring[-1]: ring.append(ring[0])
        wkt = "POLYGON((" + ",".join(f"{x} {y}" for x, y in ring) + "))"
        cur.execute("INSERT INTO vantage.district VALUES (%s,ST_GeomFromText(%s,4326))", (d["name"], wkt))
    for f in sorted(APP.glob("*.json")):
        cur.execute("INSERT INTO vantage.layer_json VALUES (%s,%s::jsonb)", (f.stem, f.read_text(encoding="utf-8")))
    con.commit()
    for t in ("station", "cell", "district", "layer_json"):
        cur.execute(f"SELECT count(*) FROM vantage.{t}"); print(t, cur.fetchone()[0])
print("PostGIS loaded. Start the API with:  set VANTAGE_USE_DB=1   (PowerShell:  $env:VANTAGE_USE_DB=1)")
