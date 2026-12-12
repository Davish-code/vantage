"""Class v3: heavy-duty EVs (buses, goods carriers) charge at depots, mostly overnight.
Plain-language: a bus needs a fixed amount of energy per day. If the depot has a charging window of
W hours, the depot needs enough plug power to deliver that energy inside the window.
All per-vehicle numbers are ASSUMPTIONS (ids H-*) with a +-50% range; the CEA Delhi figure is only a plausibility check."""
from dataclasses import dataclass

@dataclass(frozen=True)
class HeavyClass:
    name: str
    kwh_per_day: float      # energy a vehicle uses per day
    plug_kw: float          # typical depot plug power
    window_h: float         # hours available to charge (overnight for buses)
    assumption_id: str

BUS   = HeavyClass("Bus",   200.0, 60.0,  8.0, "H-BUS-1")   # ~160 km/day x ~1.25 kWh/km
GOODS = HeavyClass("Goods",  60.0, 30.0, 12.0, "H-GDS-1")   # e-LCV / small truck, partly daytime
EFF = 0.90                                                  # charger efficiency (H-EFF-1)

def daily_energy_mwh(n, c, scale=1.0):
    return n * c.kwh_per_day * scale / 1000.0

def peak_mw(n, c, scale=1.0):
    """Average power needed inside the window, in MW (no staggering credit: conservative)."""
    return n * c.kwh_per_day * scale / (c.window_h * EFF) / 1000.0

def plugs_needed(n, c, scale=1.0):
    """Plugs so that every vehicle gets its daily energy inside the window."""
    import math
    return math.ceil(n * c.kwh_per_day * scale / (c.plug_kw * c.window_h * EFF))
