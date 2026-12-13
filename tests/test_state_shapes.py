"""State outline file for the national map: right states, simple enough for the browser."""
import json, pathlib, pytest
APP = pathlib.Path(__file__).resolve().parents[1] / "data/app"

def test_state_shapes_cover_every_national_state():
    f = APP / "state_shapes.json"
    if not f.exists(): pytest.skip("run python scripts/build_state_shapes.py first")
    shapes = json.load(open(f)); nat = json.load(open(APP / "national.json"))["states"]
    names = {s["state"] for s in shapes["states"]}
    assert {s["state"] for s in nat} <= names
    assert all(s["rings"] and all(len(r) >= 4 for r in s["rings"]) for s in shapes["states"])
    assert f.stat().st_size < 500_000                    # small enough to ship to the browser
    lon = [p[0] for s in shapes["states"] for r in s["rings"] for p in r]; lat = [p[1] for s in shapes["states"] for r in s["rings"] for p in r]
    assert 66 < min(lon) and max(lon) < 98 and 6 < min(lat) and max(lat) < 38   # inside India's box
