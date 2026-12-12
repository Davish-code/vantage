"""Usage: python scripts/convert_worldpop.py [path\\to\\ind_ppp_2020_1km_Aggregated.tif]
Turns the WorldPop India 1 km population GeoTIFF into a plain table: data/raw/worldpop/pop_india_1km.csv  (lon,lat,pop; one row per 1 km square that has people;
lon/lat = square centre). Then it CHECKS itself against the Delhi-NCR table we already use (data/raw/pop_ncr_1km.csv): same squares should give nearly the same people.
Reads with rasterio if installed (pip install rasterio), otherwise with tifffile (pip install tifffile). Takes about a minute."""
import csv, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
if src is None:
    for c in sorted((ROOT / "data/raw/worldpop").glob("ind_ppp_2020_1km_Aggregated*")): src = c; break
if src is None or not src.exists(): print("WorldPop file not found: put ind_ppp_2020_1km_Aggregated.tif in data/raw/worldpop/ (step skipped)."); sys.exit(0)
def read_raster(p):
    try:
        import rasterio
        with rasterio.open(p) as d:
            a = d.read(1).astype("float64"); t = d.transform; nd = d.nodata
            return a, t.c, t.f, t.a, -t.e, nd
    except ImportError:
        import tifffile
        with tifffile.TiffFile(p) as tf:
            pg = tf.pages[0]; a = pg.asarray().astype("float64"); tg = pg.tags
            sx, sy = tg[33550].value[:2]; tp = tg[33922].value; nd = None
            if 42113 in tg:
                try: nd = float(str(tg[42113].value).strip("\x00"))
                except ValueError: pass
            return a, tp[3] - tp[0] * sx, tp[4] + tp[1] * sy, sx, sy, nd
a, x0, y0, sx, sy, nd = read_raster(src)
bad = ~np.isfinite(a) | (a < 0) | ((a == nd) if nd is not None else False); a[bad] = 0.0
print("raster", a.shape, "pixel size (deg):", round(sx, 6), "| India population in file:", f"{a.sum():,.0f}")
if abs(sx - 0.0083333) > 0.0005: sys.exit("This does not look like the 1 km file (pixel should be about 0.00833 degrees). Use ind_ppp_2020_1km_Aggregated.tif")
rr, cc = np.nonzero(a > 0); lon = x0 + (cc + 0.5) * sx; lat = y0 - (rr + 0.5) * sy; pop = a[rr, cc]
out = ROOT / "data/raw/worldpop/pop_india_1km.csv"; out.parent.mkdir(parents=True, exist_ok=True)
with open(out, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["lon", "lat", "pop"]); w.writerows(zip(np.round(lon, 5), np.round(lat, 5), np.round(pop, 1)))
print("wrote", out, len(pop), "squares")
ncr = ROOT / "data/raw/pop_ncr_1km.csv"
if ncr.exists():
    R = [(float(r["lon"]), float(r["lat"]), float(r["pop"])) for r in csv.DictReader(open(ncr))]
    lo0, lo1 = min(r[0] for r in R) - sx / 2, max(r[0] for r in R) + sx / 2; la0, la1 = min(r[1] for r in R) - sy / 2, max(r[1] for r in R) + sy / 2
    m = (lon >= lo0) & (lon <= lo1) & (lat >= la0) & (lat <= la1)
    mine, theirs = float(pop[m].sum()), float(sum(r[2] for r in R))
    print(f"CHECK Delhi-NCR box: new file {mine:,.0f} vs table we use {theirs:,.0f} -> ratio {mine / theirs:.3f}  (about 1.0 means the same data; other values mean a different WorldPop version/year)")
