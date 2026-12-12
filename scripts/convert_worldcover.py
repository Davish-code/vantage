"""Usage: python scripts/convert_worldcover.py [path\\to\\ESA_WorldCover_10m_2021_v200_N27E075_Map.tif]
LAND COVER (ESA WorldCover, 10 m) -> fractions per 1 km square of Delhi-NCR: data/raw/worldcover/landcover_ncr_1km.csv
(lon,lat,builtup,tree,crop,water). Needs the MAP file (not InputQuality) of the tile that contains Delhi-NCR: N27E075 (latitude 27-30, longitude 75-78).
Classes used: 50 built-up, 10 tree cover, 40 cropland, 80 water. No upload needed; run on your laptop."""
import csv, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.rasterio_lite import read_window, bin_to_cells
if len(sys.argv) > 1: src = pathlib.Path(sys.argv[1])
else: src = next(iter(sorted((ROOT / "data/raw/worldcover").glob("*N27E075_Map.tif"))), None)
if src is None:
    print("Need ESA_WorldCover_10m_2021_v200_N27E075_Map.tif in data/raw/worldcover (the tile containing Delhi is N27E075; N27E078 is further east). Step skipped."); sys.exit(0)
P = np.genfromtxt(ROOT / "data/raw/pop_ncr_1km.csv", delimiter=",", names=True); lon, lat = P["lon"], P["lat"]
try: a, x0, y0, sx, sy, nd = read_window(src, lon.min() - 0.02, lon.max() + 0.02, lat.min() - 0.02, lat.max() + 0.02)
except ValueError as e: print("STOP:", e); sys.exit(0)
print("window", a.shape, "pixel", round(sx, 6), "deg | classes found:", sorted(int(c) for c in np.unique(a)))
fr = lambda cls: bin_to_cells(a, x0, y0, sx, sy, lon, lat, 0.0083333333, lambda v: float((v == cls).mean()))
B, T, C, W = fr(50), fr(10), fr(40), fr(80); z = lambda L: np.array([0.0 if v is None else v for v in L])
B, T, C, W = z(B), z(T), z(C), z(W)
with open(ROOT / "data/raw/worldcover/landcover_ncr_1km.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["lon", "lat", "builtup", "tree", "crop", "water"]); w.writerows(zip(np.round(lon, 5), np.round(lat, 5), np.round(B, 3), np.round(T, 3), np.round(C, 3), np.round(W, 3)))
pop = P["pop"]; print("wrote landcover_ncr_1km.csv", len(B), "squares")
print("mean built-up share of a square:", round(float(B.mean()), 3), "| share of NCR population living in squares with <5% built-up land:", round(100 * float(pop[B < 0.05].sum() / pop.sum()), 1), "%")

import json
json.dump({"squares": int(len(B)), "mean_builtup_share": round(float(B.mean()), 3), "pop_in_lowbuiltup_pct": round(100 * float(pop[B < 0.05].sum() / pop.sum()), 1), "mean_tree_share": round(float(T.mean()), 3), "file": src.name}, open(ROOT / "data/app/landcover_check.json", "w"), indent=1)
