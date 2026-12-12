import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from vantage.heavy.heavy import BUS, GOODS, daily_energy_mwh, peak_mw, plugs_needed
def test_energy_linear():
    assert daily_energy_mwh(1000, BUS) == 200.0
    assert daily_energy_mwh(1000, BUS, 0.5) == 100.0
def test_plugs_cover_energy():
    n = 100; p = plugs_needed(n, BUS)
    assert p * BUS.plug_kw * BUS.window_h * 0.9 >= n * BUS.kwh_per_day
    assert (p - 1) * BUS.plug_kw * BUS.window_h * 0.9 < n * BUS.kwh_per_day
def test_peak_mw_matches_plug_power():
    assert abs(peak_mw(1000, BUS) - 1000*200/(8*0.9)/1000) < 1e-9
def test_goods_needs_fewer_kw_per_vehicle():
    assert peak_mw(100, GOODS) < peak_mw(100, BUS)
