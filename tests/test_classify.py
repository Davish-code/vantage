import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
# pyrefly: ignore[missing-import]
from vantage.registry.classify import clean, text_of, make_model

def test_clean_text():
    assert clean("Statiq (IN)") == "statiq"
    assert text_of({"operator": "Tata Power", "name": ""}) == "tata power"

def test_model_learns_an_obvious_pattern():
    X = [("yuma swap", 3.0)] * 6 + [("tata power", 2.0)] * 6 + [("eesl", 1.0)] * 6
    y = ["swap"] * 6 + ["dc_fast"] * 6 + ["ac_slow"] * 6
    m = make_model().fit(X, y)
    assert m.predict([("yuma swap", 3.0)])[0] == "swap"
    assert m.predict([("tata power", 2.0)])[0] == "dc_fast"
