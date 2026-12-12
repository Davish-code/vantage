"""Usage: python scripts/convert_vahan_state.py "Karnataka" file1.csv [file2.csv ...] [--drop-last]
Turns VAHAN dashboard exports (the same layout as the Delhi files m-19-21.csv, m-22-24.csv, m-25-26.csv: 'Vehicle Class' rows, one column per month,
filtered to Fuel = Electric(BOV)/Pure EV for ONE state) into  data/raw/vahan/states/<State>.csv  with columns month,2W,3W,Car,Bus,Goods.
Give the files in date order. --drop-last removes the final column if that month is only partly complete.
After this, run:  python scripts/run_forecast_states.py   and that state switches from the assumed multiple to its own history."""
import csv, io, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
G = {"2W": ["M-Cycle/Scooter", "Moped", "Motorised Cycle (CC 25cc)", "Motor Cycle/Scooter-Used For Hire", "M-Cycle/Scooter-With Side Car"],
     "3W": ["Three Wheeler (Goods)", "Three Wheeler (Passenger)", "Three Wheeler (Personal)", "e-Rickshaw with Cart (G)", "e-Rickshaw(P)"],
     "Car": ["Motor Car", "Motor Cab", "Luxury Cab", "Maxi Cab"], "Bus": ["Bus", "Omni Bus", "Omni Bus (Private Use)", "Educational Institution Bus", "School Bus"],
     "Goods": ["Goods Carrier", "Articulated Vehicle"]}
a = [x for x in sys.argv[1:] if not x.startswith("--")]
if len(a) < 2: sys.exit(__doc__)
state, files = a[0], a[1:]; months, rows = [], {}
for f in files:
    t = open(f, encoding="utf-8-sig").read(); t = t[t.index("Vehicle Class,"):]
    r = list(csv.reader(io.StringIO(t))); months += r[0][1:-1]
    for x in r[1:]:
        if x: rows.setdefault(x[0], []).extend(int(v.replace(",", "") or 0) for v in x[1:-1])
n = len(months) - (1 if "--drop-last" in sys.argv else 0)
S = {g: np.sum([rows[k][:len(months)] for k in ks if k in rows], axis=0)[:n] for g, ks in G.items()}
d = ROOT / "data/raw/vahan/states"; d.mkdir(parents=True, exist_ok=True)
with open(d / f"{state}.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["month", *G]); [w.writerow([months[i], *[int(S[g][i]) for g in G]]) for i in range(n)]
print(state, n, "months written; total EVs registered in that period:", {g: int(S[g].sum()) for g in G})
