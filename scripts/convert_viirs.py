"""Usage: python scripts/convert_viirs.py [path\\to\\VNL_...tif]
NIGHT LIGHTS (VIIRS annual, 15 arc-second pixels) -> one number per 1 km square of Delhi-NCR: data/raw/viirs/viirs_ncr_1km.csv (lon,lat,radiance).
The global file is about 10 GB: we read ONLY the rectangle around Delhi-NCR (a few seconds). No upload needed; run it on your laptop.
radiance = average light at night in nW/cm2/sr (0 = dark). It is a proxy for commercial / economic activity (the 'C' term of the demand formula)."""
import csv, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from vantage.rasterio_lite import read_window, bin_to_cells
src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else next(iter(sorted((ROOT / "data/raw/viirs").glob("*.tif"))), None)
if src is None: print("No .tif in data/raw/viirs (step skipped). If your file ends in .tif.gz it must be unzipped first (7-Zip), the file is then about 10 GB."); sys.exit(0)
P = np.genfromtxt(ROOT / "data/raw/pop_ncr_1km.csv", delimiter=",", names=True); lon, lat = P["lon"], P["lat"]
a, x0, y0, sx, sy, nd = read_window(src, lon.min() - 0.02, lon.max() + 0.02, lat.min() - 0.02, lat.max() + 0.02)
a = a.astype("float64"); a[~np.isfinite(a)] = 0.0
if nd is not None: a[a == nd] = 0.0
a[a < 0] = 0.0
print("window", a.shape, "pixel", round(sx, 5), "deg | brightest pixel:", round(a.max(), 1), "| mean:", round(a.mean(), 2))
vals = bin_to_cells(a, x0, y0, sx, sy, lon, lat, 0.0083333333, lambda v: float(v.mean()))
vals = np.array([0.0 if v is None else v for v in vals])
with open(ROOT / "data/raw/viirs/viirs_ncr_1km.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["lon", "lat", "radiance"]); w.writerows(zip(np.round(lon, 5), np.round(lat, 5), np.round(vals, 3)))
pop = P["pop"]; print("wrote viirs_ncr_1km.csv", len(vals), "squares | correlation with population:", round(float(np.corrcoef(np.log1p(vals), np.log1p(pop))[0, 1]), 2), "(positive = lights follow people, as expected)")
print("share of NCR population living in squares with ZERO measured light:", round(100 * float(pop[vals <= 0.05].sum() / pop.sum()), 1), "%")

import json
json.dump({"squares": int(len(vals)), "correlation_log_light_vs_log_pop": round(float(np.corrcoef(np.log1p(vals), np.log1p(pop))[0, 1]), 2), "pop_in_dark_squares_pct": round(100 * float(pop[vals <= 0.05].sum() / pop.sum()), 1),
           "max_radiance": round(float(vals.max()), 1), "file": src.name}, open(ROOT / "data/app/viirs_check.json", "w"), indent=1)
