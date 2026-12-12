"""One place for the design numbers shared by every module (so reports, code and app agree).
Every number says where it comes from: R1 = Round 1 report, CEA = CEA report check, ASSUMED = our assumption (shown over a range)."""
WMAX_MIN = 15.0        # longest acceptable AVERAGE queue wait at a charging site, minutes (R1 section 3.3)
TYPICAL_PLUGS = 4      # typical site size used to turn the queue target into A* (plugs per Erlang)
PEAK_SHARE = 0.10      # pi: share of a day's charging that falls in the peak hour (R1 section 3.2; was 0.12 in the first prototype)
E2SFCA_BANDS = (1.0, 0.68, 0.22)
CS2 = 0.5              # squared coefficient of variation of charging time; Allen-Cunneen factor (1+Cs2)/2 = 0.75 (R1 3.3; Cs2 ASSUMED, range 0.25-1.0)
CF_INF = 0.6           # coincidence factor for many plugs, CF(x) = CF_INF + (1-CF_INF)/x (R1 3.5; range 0.5-0.8)
TMAX_MIN, SPEED_KMH, CIRCUITY = 10.0, 24.0, 1.3     # R1 section 6: 10 min travel, 24 km/h, road circuity 1.3 (kept as committed; MEASURED on the OSM road network: median 1.259, p10-p90 1.15-1.48, so reach would be 3.17 km: a 3% change)
HEADROOM = dict(mu=150.0, sigma=50.0, minimum=20.0, seed=7, stress=0.5)   # R1 'Gates and synthetic protocol': truncated normal, plus 0.5x stress case
PHI = {"light": 0.25, "car": 0.10, "fleet": 0.60}   # R1 priors: share of vehicles that charge publicly on a day (design priors, +-50%)
SWAP_SESSION_MIN = 5.0                              # R1: swap sessions 5 min; fast DC 30 min


def tmax_reach_km(tmax=TMAX_MIN, speed=SPEED_KMH, circuity=CIRCUITY):
    """Straight-line reach that fits inside the travel-time limit: 10 min x 24 km/h / 1.3 = 3.08 km."""
    return tmax / 60.0 * speed / circuity


# Per vehicle group. 'sessions' = public charging sessions per EV per day in the model's own session length.
# Light: the R1 prior (25% charge per day, 5-min swap) carries the same offered load in Erlangs as 0.25*5/30 sessions of 30 min.
GROUPS = {
    "light": dict(sessions=PHI["light"] * SWAP_SESSION_MIN / 30.0, s=30, reach=round(tmax_reach_km(), 2), plug_kw=7.4, budgets=[100, 300, 600], kmax=8),
    "car":   dict(sessions=PHI["car"], s=30, reach=5.0, plug_kw=60.0, budgets=[30, 90, 180], kmax=None),
}

# Registry of assumptions for the app / report (value, range, where it comes from, deviation from R1)
REGISTRY = [
    dict(id="P-PI",   name="Peak-hour share of daily charging (pi)", value=PEAK_SHARE, low=0.08, high=0.12, source="R1 3.2", deviation="none (first prototype used 0.12)"),
    dict(id="P-PHI-L", name="Share of 2W/3W charging in public per day (phi)", value=PHI["light"], low=0.125, high=0.375, source="R1 3.2 prior", deviation="model uses the same load in Erlangs: 0.25 x 5 min swap = 0.0417 x 30 min"),
    dict(id="P-PHI-C", name="Share of cars charging in public per day (phi)", value=PHI["car"], low=0.05, high=0.15, source="R1 3.2 prior", deviation="none (first prototype used 0.08)"),
    dict(id="P-S-C",  name="Car fast-DC session length (min)", value=30, low=15, high=45, source="R1 section 6 (30 min)", deviation="none (first prototype used 40)"),
    dict(id="P-S-L",  name="2W/3W session length in model (min)", value=30, low=15, high=45, source="ASSUMED (slow AC); swap is 5 min in R1", deviation="documented equivalence above"),
    dict(id="P-W",    name="Longest average queue wait (min)", value=WMAX_MIN, low=10, high=20, source="R1 3.3", deviation="none"),
    dict(id="P-CS2",  name="Charging-time variability Cs2 (Allen-Cunneen)", value=CS2, low=0.25, high=1.0, source="R1 3.3 formula; value ASSUMED", deviation="first prototype used plain M/M/c (Cs2 = 1)"),
    dict(id="P-CF",   name="Coincidence factor for many plugs (CF-inf)", value=CF_INF, low=0.5, high=0.8, source="R1 3.5 (range 0.5-0.8 planned)", deviation="none"),
    dict(id="P-GRID", name="Transformer headroom per site (kW)", value=HEADROOM["mu"], low=75, high=225, source="R1: SYNTHETIC truncated normal mu 150, sigma 50, min 20; plus 0.5x stress", deviation="first prototype used a flat 150 kW for every site"),
    dict(id="P-T",    name="Travel-time limit (min) at 24 km/h, circuity 1.3", value=TMAX_MIN, low=7, high=15, source="R1 section 6", deviation="reach 3.08 km used for 2W/3W; cars keep 5 km (DEV-1, tested at 3.08 in the sensitivity table). Circuity 1.3 CHECKED against the real OSM road network (527k nodes): median 1.259, p10-p90 1.15-1.48, so the 3.08 km reach is slightly cautious (3.17 km measured)"),
    dict(id="P-POI", name="Weight of places (offices, malls, hospitals, colleges, hotels, transit) in where EVs charge, w", value=0.30, low=0.0, high=0.5, source="assumed", deviation="share = (1-w) residents + w places; hotels count half; w = 0 if the places file is missing"),
    dict(id="P-ROAD", name="Weight of road traffic pull in demand, delta", value=0.10, low=0.0, high=0.2, source="assumed", deviation="road length x class weight (motorway 4 ... minor 0.3), binned to 500 m; delta = 0 if the road file is missing"),
    dict(id="P-G", name="Density effect on public charging, g(u) = 1 - a + 2a x min(1, density/15000)", value=0.40, low=0.0, high=0.6, source="assumed", deviation="dense flat-living areas charge more in public (no home charger); renormalised so the city total is unchanged"),
    dict(id="P-FLEET", name="Fleet share of vehicles (placed by places+roads, not by residence): cars 0.15, 2W/3W 0.10", value=0.15, low=0.0, high=0.3, source="assumed", deviation="fleet flag from the report: fleets register at HQ, operate elsewhere"),
    dict(id="P-VIIRS", name="Night-light share of the commercial pull (lam): places = 0.7 x OSM places + 0.3 x VIIRS night lights", value=0.30, low=0.0, high=0.5, source="assumed", deviation="Round 1 named night lights for the commercial term C; weight is an assumption, switches off if the VIIRS table is missing"),
]


# ---- COSTS (C-COST-1/2): ONE place for all rupee figures -------------------------------------------------------------------------------
# MEASURED anchors: BSES Rajdhani (BRPL) "Consumer Information Booklet 2023" + EV Connection FAQ: Delhi discom-empanelled vendor prices, CAPEX model,
# incl. installation with 5 m wiring and 3-year AMC, before subsidy:
#   LEVAC 3.3 kW (1 point)   Rs 7,500 - 16,000   (4 vendors; booklet average Rs 9,314)
#   AC001 10 kW (3 points)   Rs 45,825 - 62,107  (7 vendors; booklet average Rs 55,811 -> Rs 18,600 per 3.3 kW point)
#   DC001 15 kW (1 gun)      Rs 2,32,184 - 3,25,000 (4 vendors; booklet average Rs 2,67,690 -> Rs 17,846 per kW)
#   DISCOM connection: SLD charge Rs 3,540 (3 kW) / 6,490 (10 kW) / 9,440 (15 kW) incl. GST; deposit Rs 3,000 prepaid (refundable); EV tariff Rs 4.50/kWh LT, Rs 4.00 HT, no fixed charge.
# Light plug  = AC001 average per point (a 3.3 kW private-grade point; our model plug is 7.4 kW and public, so this is an OPTIMISTIC lower anchor).
# Car plug    = 60 kW x Rs 17,846/kW = Rs 10.7 lakh (EXTRAPOLATED from the 15 kW price; no 60 kW quote yet).
# Site cost (cable + civil beyond the 5 m included) is NOT in the booklet: still ASSUMED (C-COST-2).
PLUG_INR = {"light": 18_600, "car": 1_070_000}
PLUG_RANGE_INR = {"light": (9_314, 60_000), "car": (800_000, 1_300_000)}
TRENCH_INR = {"metro": 300_000, "parking": 300_000, "fuel": 200_000, "mall": 400_000, "grid": 800_000}
COST_SOURCE = "Hardware: BRPL Consumer Information Booklet 2023 (measured; light = optimistic, car = extrapolated from 15 kW). Site/trenching: ASSUMED."
