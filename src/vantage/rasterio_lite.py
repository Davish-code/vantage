"""Read ONLY a rectangle (window) out of a very large GeoTIFF (global night lights 10 GB, 10 m land-cover tiles) without loading the whole file.
Uses rasterio if installed (pip install rasterio); otherwise tifffile (pip install tifffile): uncompressed files are memory-mapped (instant), compressed ones are read whole."""
import numpy as np

def read_window(path, lon0, lon1, lat0, lat1):
    """-> (array[rows, cols] of band 1, lon of left edge, lat of top edge, pixel width deg, pixel height deg, nodata or None). Raises ValueError if the file does not cover the box."""
    try:
        import rasterio
        from rasterio.windows import from_bounds
        with rasterio.open(path) as d:
            b = d.bounds
            if lon0 < b.left or lon1 > b.right or lat0 < b.bottom or lat1 > b.top:
                raise ValueError(f"This file covers lon {b.left:.2f}..{b.right:.2f}, lat {b.bottom:.2f}..{b.top:.2f}, but we need lon {lon0:.2f}..{lon1:.2f}, lat {lat0:.2f}..{lat1:.2f}. Wrong tile?")
            w = from_bounds(lon0, lat0, lon1, lat1, d.transform).round_offsets().round_lengths(); a = d.read(1, window=w); t = d.window_transform(w)
            return a, t.c, t.f, t.a, -t.e, d.nodata
    except ImportError:
        import tifffile
        with tifffile.TiffFile(path) as tf:
            pg = tf.pages[0]; tg = pg.tags; sx, sy = tg[33550].value[:2]; tp = tg[33922].value; X0, Y0 = tp[3] - tp[0] * sx, tp[4] + tp[1] * sy
            H, W = pg.shape[-2:] if pg.ndim > 2 else pg.shape; nd = None
            if 42113 in tg:
                try: nd = float(str(tg[42113].value).strip("\x00"))
                except ValueError: pass
            if lon0 < X0 or lon1 > X0 + W * sx or lat1 > Y0 or lat0 < Y0 - H * sy:
                raise ValueError(f"This file covers lon {X0:.2f}..{X0 + W * sx:.2f}, lat {Y0 - H * sy:.2f}..{Y0:.2f}, but we need lon {lon0:.2f}..{lon1:.2f}, lat {lat0:.2f}..{lat1:.2f}. Wrong tile?")
            c0, c1 = int((lon0 - X0) / sx), int(np.ceil((lon1 - X0) / sx)); r0, r1 = int((Y0 - lat1) / sy), int(np.ceil((Y0 - lat0) / sy))
            arr = tifffile.memmap(path) if pg.compression == 1 and pg.ndim == 2 else pg.asarray()
            if arr.ndim == 3: arr = arr[0]
            return np.array(arr[r0:r1, c0:c1]), X0 + c0 * sx, Y0 - r0 * sy, sx, sy, nd

def bin_to_cells(a, x0, y0, sx, sy, cell_lon, cell_lat, cell_deg, reducer):
    """For each cell centre (lon,lat) of the 1 km population table, apply reducer(values of the pixels inside that 1 km square). Returns a list."""
    rr, cc = np.indices(a.shape); lon = x0 + (cc.ravel() + 0.5) * sx; lat = y0 - (rr.ravel() + 0.5) * sy; v = a.ravel()
    lo0 = cell_lon.min(); la0 = cell_lat.min()
    ci = np.round((cell_lon - lo0) / cell_deg).astype(np.int64); cj = np.round((cell_lat - la0) / cell_deg).astype(np.int64)
    pi = np.floor((lon - lo0) / cell_deg + 0.5).astype(np.int64); pj = np.floor((lat - la0) / cell_deg + 0.5).astype(np.int64)
    key_p = pi * 100000 + pj; order = np.argsort(key_p, kind="stable"); key_p = key_p[order]; v = v[order]
    out = []
    lo = np.searchsorted(key_p, ci * 100000 + cj, side="left"); hi = np.searchsorted(key_p, ci * 100000 + cj, side="right")
    for l, h in zip(lo, hi): out.append(reducer(v[l:h]) if h > l else None)
    return out
