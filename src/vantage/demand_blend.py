"""Where the EVs charge: people, places, roads, density and fleets.
Plain-language: EVs are registered where people live, but they charge where people go. Each cell's share of the city's charging demand is built in steps:
  1. residents and places:      blend = (1 - w) x residents + w x places          w = POI_WEIGHT (A-POI-1, 0.30, range 0-0.5)
  2. traffic pull (roads):      share = (1 - delta) x blend + delta x road traffic  delta = DELTA_T (A-W-3, 0.10, range 0-0.2); big roads count more
  3. density g(u):              dense, flat-living areas cannot charge at home, so phi rises with density: share x g, then renormalised so the city total is unchanged.
                                g = 1 - a + 2a x min(1, density / U_HI), a = G_A (A-G-1, 0.40, range 0-0.6), U_HI = 15,000 people per km2
  4. fleet flag (per class):    a fraction f of vehicles are fleets (cabs, delivery 2W/3W) registered at their HQ; they operate where places and roads are,
                                so that fraction is placed by places+roads only. FLEET = A-FLEET-1 (cars 0.15, 2W/3W 0.10, range 0-0.3)
  1b. night lights (VIIRS):    when data/raw/viirs/viirs_ncr_1km.csv exists, 'places' becomes commercial pull = (1 - lam) x places + lam x night-light share
                                lam = VIIRS_W (A-VIIRS-1, 0.30, range 0-0.5). Night lights are a proxy for economic activity (Round 1: commercial term C).
Totals are always conserved (shares sum to 1). Missing places/road files switch their step off, so nothing breaks."""
import json, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]
POI_FILE = ROOT / "data/raw/pois/poi_points.json"
ROAD_FILE = ROOT / "data/raw/pois/road_points.json"
VIIRS_FILE = ROOT / "data/raw/viirs/viirs_ncr_1km.csv"
VIIRS_W = 0.30
POI_WEIGHT, DELTA_T, G_A, U_HI = 0.30, 0.10, 0.40, 15000.0
FLEET = {"light": 0.10, "car": 0.15}
KIND_W = {"office": 1.0, "mall": 1.0, "hospital": 1.0, "college": 1.0, "transit": 1.0, "hotel": 0.5}   # A-POI-2
_cache = {}

def _bin(file, lat, lon, weights):
    """Weighted count of points per cell (each point goes to the nearest cell centre within 1.2 km, else ignored)."""
    from scipy.spatial import cKDTree
    k = np.cos(np.radians(28.6)); tree = cKDTree(np.column_stack([lat * 111.2, lon * 111.2 * k]))
    d = json.load(open(file, encoding="utf-8"))["points"]
    if not d: return None
    p = np.array([[q[0] * 111.2, q[1] * 111.2 * k] for q in d]); w = np.array([weights(q) for q in d], float)
    dist, idx = tree.query(p); ok = dist <= 1.2
    return np.bincount(idx[ok], weights=w[ok], minlength=len(lat))

def _viirs(lat, lon):
    """Night-light radiance for each cell (matched by position to the converted 1 km table); None if the file is missing or does not match."""
    if not VIIRS_FILE.exists(): return None
    from scipy.spatial import cKDTree
    T = np.genfromtxt(VIIRS_FILE, delimiter=",", names=True); tree = cKDTree(np.column_stack([T["lat"], T["lon"]]))
    d, i = tree.query(np.column_stack([lat, lon])); r = np.where(d < 0.006, T["radiance"][i], 0.0)
    return r if r.sum() > 0 else None

def _norm(c):
    return None if c is None or c.sum() <= 0 else c / c.sum()

def demand_share(lat, lon, pop, weight=None, group=None, delta=None, density=True, fleet=None):
    """Share of the area's demand in each cell (sums to 1)."""
    lat, lon, pop = np.asarray(lat, float), np.asarray(lon, float), np.asarray(pop, float)
    w = POI_WEIGHT if weight is None else weight; dl = DELTA_T if delta is None else delta
    f = (FLEET.get(group, 0.0) if group else 0.0) if fleet is None else fleet
    key = (len(lat), float(lat[0]), float(lon[0]), float(pop.sum()), w, dl, density, f, VIIRS_W)
    if key in _cache: return _cache[key]
    base = pop / pop.sum()
    poi = _norm(_bin(POI_FILE, lat, lon, lambda q: KIND_W.get(q[2], 0.0))) if (w > 0 or f > 0) and POI_FILE.exists() else None
    vi = _norm(_viirs(lat, lon)) if VIIRS_W > 0 else None
    if vi is not None: poi = vi if poi is None else (1 - VIIRS_W) * poi + VIIRS_W * vi          # step 1b: commercial pull
    road = _norm(_bin(ROAD_FILE, lat, lon, lambda q: q[2])) if (dl > 0 or f > 0) and ROAD_FILE.exists() else None
    s = base if poi is None or w <= 0 else (1 - w) * base + w * poi                       # step 1
    if road is not None and dl > 0: s = (1 - dl) * s + dl * road                          # step 2
    if density and G_A > 0:                                                                # step 3
        g = 1 - G_A + 2 * G_A * np.minimum(1.0, pop / U_HI); s = s * g; s = s / s.sum()
    if f > 0 and (poi is not None or road is not None):                                    # step 4
        act = [x for x in (poi, road) if x is not None]; a = sum(act) / len(act)
        s = (1 - f) * s + f * a
    _cache[key] = s
    return s
