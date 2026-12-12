import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from vantage.optimize.candidates import load_candidates

def _file(elements):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8"); json.dump({"elements": elements}, f); f.close(); return f.name

def test_keeps_best_kind_and_drops_private():
    els = [{"lat": 28.6, "lon": 77.2, "tags": {"amenity": "parking"}},
           {"lat": 28.6001, "lon": 77.2001, "tags": {"railway": "station", "station": "subway", "name": "X"}},
           {"lat": 28.7, "lon": 77.2, "tags": {"amenity": "parking", "access": "private"}},
           {"center": {"lat": 28.5, "lon": 77.1}, "tags": {"amenity": "fuel"}},
           {"lat": 10.0, "lon": 10.0, "tags": {"amenity": "fuel"}}]
    out = load_candidates(_file(els), lambda la, lo: 28 < la < 29)
    kinds = sorted(c["kind"] for c in out)
    assert kinds == ["fuel", "metro"]          # parking next to metro merged; private dropped; far site excluded
