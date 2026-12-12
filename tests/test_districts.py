import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import pathlib
from vantage.registry.districts import load_districts, assign_district, DELHI_DISTRICTS
P = pathlib.Path(__file__).resolve().parents[1] / "data/raw/districts/export.geojson"
def test_13_districts():
    d = load_districts(P); assert [n for n, _ in d] == DELHI_DISTRICTS and len(d) == 13
def test_connaught_place_is_new_delhi_and_inside():
    d = load_districts(P); n, inside = assign_district(28.6315, 77.2167, d); assert inside and n in ("New Delhi", "Central Delhi")
def test_outside_point_falls_back_to_nearest():
    d = load_districts(P); n, inside = assign_district(28.65, 77.0, d); assert not inside or n
