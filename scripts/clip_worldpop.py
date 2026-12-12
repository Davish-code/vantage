import sys, csv
import numpy as np
import rasterio
from rasterio.windows import from_bounds

# usage: python scripts/clip_worldpop.py path\to\worldpop.tif data\raw\pop_ncr_1km.csv
src_path, out_path = sys.argv[1], sys.argv[2]
W, S, E, N = 76.70, 28.20, 77.80, 28.95   # Delhi-NCR box

with rasterio.open(src_path) as src:
    win = from_bounds(W, S, E, N, src.transform)
    a = src.read(1, window=win).astype("float64")
    t = src.window_transform(win)
    nodata = src.nodata

a[a < 0] = 0
if nodata is not None:
    a[a == nodata] = 0

# shrink to roughly 1 km cells (0.0083 degrees) by adding blocks together
f = max(1, int(round(0.0083 / abs(t.a))))
h, w = (a.shape[0] // f) * f, (a.shape[1] // f) * f
b = a[:h, :w].reshape(h // f, f, w // f, f).sum(axis=(1, 3))

rows = []
for i in range(b.shape[0]):
    for j in range(b.shape[1]):
        if b[i, j] > 0:
            lon = t.c + (j * f + f / 2) * t.a
            lat = t.f + (i * f + f / 2) * t.e
            rows.append((round(lon, 5), round(lat, 5), round(float(b[i, j]), 1)))

with open(out_path, "w", newline="") as fh:
    cw = csv.writer(fh)
    cw.writerow(["lon", "lat", "pop"])
    cw.writerows(rows)

print("cells:", len(rows), "| total people:", round(sum(r[2] for r in rows)))