"""Change log between two registry snapshots.

Plain-language: every time the registry is rebuilt we compare it with the previous version and write down what was ADDED,
REMOVED or CHANGED (points, type, power, status), so a number in the app can always be traced to a dated change.
Stations are matched by position (within 50 m), because station ids are renumbered at every rebuild."""
import math
from collections import defaultdict
from vantage.registry.resolve import haversine_m

FIELDS = ("cls", "points", "power_kw_max", "status", "operator", "name")

def diff(old, new, dist_m=50.0):
    cell = 0.0006
    b = defaultdict(list)
    for i, r in enumerate(old): b[(int(float(r["lat"]) / cell), int(float(r["lon"]) / cell))].append(i)
    used, added, changed = set(), [], []
    for n in new:
        la, lo = float(n["lat"]), float(n["lon"]); kx, ky = int(la / cell), int(lo / cell); best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in b.get((kx + dx, ky + dy), []):
                    if i in used: continue
                    d = haversine_m(la, lo, float(old[i]["lat"]), float(old[i]["lon"]))
                    if d < dist_m and (best is None or d < best[0]): best = (d, i)
        if best is None: added.append(n); continue
        used.add(best[1]); o = old[best[1]]
        ch = {f: (o.get(f, ""), n.get(f, "")) for f in FIELDS if f in o and f in n and str(o.get(f, "")) != str(n.get(f, "")) and not (o.get(f, "") in ("", None) and n.get(f, "") in ("", None))}
        ch = {f: v for f, v in ch.items() if not (f == "points" and _same_num(v[0], v[1]))}
        if ch: changed.append(dict(station=n.get("station_id"), lat=la, lon=lo, changes=ch))
    removed = [o for i, o in enumerate(old) if i not in used]
    return dict(added=[dict(station=a.get("station_id"), name=a.get("name"), cls=a.get("cls"), points=a.get("points"), lat=a["lat"], lon=a["lon"], sources=a.get("sources")) for a in added],
                removed=[dict(station=r.get("station_id"), name=r.get("name"), cls=r.get("cls"), points=r.get("points")) for r in removed], changed=changed,
                summary=dict(old=len(old), new=len(new), added=len(added), removed=len(removed), changed=len(changed)))

def _same_num(a, b):
    try: return float(a) == float(b)
    except (TypeError, ValueError): return False
