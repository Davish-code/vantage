import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from vantage.registry.resolve import resolve

def rec(src, lat, lon, **k):
    d = dict(source=src, source_id="x", name="", operator="", lat=lat, lon=lon, state="", points=None, max_kw=None, swap=False, status="", last_checked="", licence="")
    d.update(k); return d

def test_merge_within_50m_and_no_double_count():
    rows = [rec("osm", 28.6000, 77.2000, points=2), rec("ocm", 28.60020, 77.2000, points=3)]  # ~22 m
    st = resolve(rows)
    assert len(st) == 1 and st[0]["points"] == 3 and st[0]["sources"] == "ocm+osm"

def test_far_apart_stay_separate():
    assert len(resolve([rec("osm", 28.6, 77.2), rec("osm", 28.61, 77.2)])) == 2

def test_zone_assignment():
    from vantage.registry.zones import _inside
    sq = [[[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]]]
    assert _inside(1, 1, sq) and not _inside(3, 1, sq)


def test_name_conflict_helper():
    from vantage.registry.resolve import name_conflict
    assert name_conflict({"one name"}) is False
    assert name_conflict({"tata power ev hub", "completely different place"}) is True      # clearly different under both rules
