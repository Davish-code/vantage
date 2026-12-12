"""Usage (on YOUR laptop, needs internet):  python scripts/fetch_pois.py
Downloads places that attract EV charging demand in Delhi-NCR from OpenStreetMap (ODbL) through the Overpass API:
offices, malls and markets, hospitals, universities, metro/rail/bus stations, airport terminals.
Saves one small file per category in data/raw/pois/. Takes about 5-10 minutes. Safe to run again (it remembers every finished piece, so if the server is busy just run it again later).
Then zip the folder data/raw/pois and send it back."""
import json, pathlib, sys, time, urllib.request, urllib.parse
ROOT = pathlib.Path(__file__).resolve().parents[1]; OUT = ROOT / "data/raw/pois"; OUT.mkdir(parents=True, exist_ok=True)
MIRRORS = ["https://overpass.kumi.systems/api/interpreter", "https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
S, W, N, E = 28.20, 76.70, 29.05, 77.75          # Delhi-NCR box
TILES = [(S + i * (N - S) / 3, W + j * (E - W) / 3, S + (i + 1) * (N - S) / 3, W + (j + 1) * (E - W) / 3) for i in range(3) for j in range(3)]
CATS = {"office": ['nwr["office"]', 'nwr["building"="office"]'],
        "mall_market": ['nwr["shop"="mall"]', 'nwr["amenity"="marketplace"]'],
        "hospital": ['nwr["amenity"="hospital"]'],
        "education": ['nwr["amenity"~"^(university|college)$"]'],
        "transit": ['nwr["station"="subway"]', 'nwr["railway"="station"]', 'nwr["amenity"="bus_station"]', 'nwr["aeroway"="terminal"]']}
def ask(q):
    for attempt in range(8):
        url = MIRRORS[attempt % len(MIRRORS)]
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "vantage-techfest/1.0"})
            return json.load(urllib.request.urlopen(req, timeout=180))
        except Exception as e:
            print("  retry", attempt + 1, type(e).__name__, str(e)[:60]); time.sleep(15 + 10 * attempt)
    sys.exit("Overpass did not answer. Try again in a few minutes.")
for cat, sels in CATS.items():
    f = OUT / f"{cat}.json"
    if f.exists(): print("skip", cat); continue
    seen, els = set(), []
    for ti, (s, w, n, e) in enumerate(TILES):
        tf = OUT / f"_tile_{cat}_{ti}.json"
        if tf.exists(): d = json.load(open(tf)); print(" ", cat, "tile", ti + 1, "of", len(TILES), "(already done)")
        else:
            d = {"elements": []}
            for x in sels:                      # one small request per selector and tile
                part = ask(f"[out:json][timeout:120];{x}({s},{w},{n},{e});out center tags;"); d["elements"] += part.get("elements", []); time.sleep(4)
            json.dump(d, open(tf, "w")); print(" ", cat, "tile", ti + 1, "of", len(TILES), "done")
        for el in d.get("elements", []):
            if (el["type"], el["id"]) not in seen:
                seen.add((el["type"], el["id"]))
                c = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
                if c.get("lat") is not None: els.append({"id": el["id"], "type": el["type"], "lat": c["lat"], "lon": c["lon"], "tags": {k: v for k, v in el.get("tags", {}).items() if k in ("name", "office", "shop", "amenity", "station", "railway", "building", "operator", "aeroway")}})
    json.dump({"source": "OpenStreetMap contributors, ODbL", "category": cat, "fetched": time.strftime("%Y-%m-%d"), "elements": els}, open(f, "w"))
    print(cat, len(els), "places")
print("done. Zip data/raw/pois and send it.")
