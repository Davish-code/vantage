"""Tiny pure-Python reader for ESRI shapefiles (polygons only) + .dbf attributes. No extra libraries needed.
Plain-language: a shapefile is a list of shapes (here: state / district outlines) plus a table of names."""
import struct, pathlib
import numpy as np

def read_dbf(path):
    b = pathlib.Path(path).read_bytes()
    n, hlen, rlen = struct.unpack("<IHH", b[4:12]); fields = []; o = 32
    while b[o] != 0x0D:
        fields.append((b[o:o + 11].split(b"\0")[0].decode("latin1"), b[o + 16])); o += 32
    rows = []
    for i in range(n):
        rec = b[hlen + i * rlen: hlen + (i + 1) * rlen]; p = 1; d = {}
        for name, ln in fields:
            d[name] = rec[p:p + ln].decode("utf-8", "ignore").strip(); p += ln
        rows.append(d)
    return rows

def read_polygons(path):
    """-> list of shapes; each shape = list of rings (numpy arrays of lon,lat), with its bbox."""
    b = pathlib.Path(path).read_bytes(); o = 100; out = []
    while o + 8 <= len(b):
        _, clen = struct.unpack(">ii", b[o:o + 8]); body = b[o + 8: o + 8 + clen * 2]; o += 8 + clen * 2
        t = struct.unpack("<i", body[:4])[0]
        if t not in (5, 15, 25):
            out.append(None); continue
        bbox = struct.unpack("<4d", body[4:36]); npart, npts = struct.unpack("<ii", body[36:44])
        parts = list(struct.unpack("<%di" % npart, body[44:44 + 4 * npart])) + [npts]
        pts = np.frombuffer(body, dtype="<f8", count=2 * npts, offset=44 + 4 * npart).reshape(-1, 2)
        out.append({"bbox": bbox, "rings": [pts[parts[i]:parts[i + 1]] for i in range(npart)]})
    return out

def _in_ring(x, y, ring):
    xs, ys = ring[:, 0], ring[:, 1]; x1, y1, x2, y2 = xs[:-1], ys[:-1], xs[1:], ys[1:]
    ok = ((y1 > y) != (y2 > y)); xi = x1 + (y - y1) * (x2 - x1) / np.where(y2 == y1, 1e-12, (y2 - y1))
    return bool((ok & (x < xi)).sum() % 2)

def locate(lon, lat, shapes):
    """index of the shape containing the point (even-odd rule over all rings), or -1."""
    for i, s in enumerate(shapes):
        if s is None: continue
        x0, y0, x1, y1 = s["bbox"]
        if lon < x0 or lon > x1 or lat < y0 or lat > y1: continue
        if sum(_in_ring(lon, lat, r) for r in s["rings"]) % 2: return i
    return -1
