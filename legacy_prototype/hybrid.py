# Hybrid run: REAL class mix from Delhi VAHAN (pulled 19 Oct 2026) + SYNTHETIC geometry, chargers and grid.
import json, numpy as np
import proto as P
from b4 import b_capgreedy
T0=sum(P.dem[t].sum() for t in P.TYPES)
real={"swap":352471,"dcfc":25165+4135}          # 2W/3W vs 4W+bus/goods, Delhi cumulative table
tot=sum(real.values())
for t in P.TYPES:
    shape=P.dem[t]/P.dem[t].sum()
    P.dem[t][:]=shape*T0*real[t]/tot
    P.lam[t][:]=P.dem[t]*P.phi[t]*P.pi
print("class shares",{t:round(real[t]/tot,3) for t in real},"total demand units",round(T0,1))
print("existing:",{k:(round(v,3) if isinstance(v,float) else v) for k,v in P.evaluate(P.exist).items()})
out={}
for B in (40,80,120):
    p,obj,dt,stt,gap,nu,nf=P.solve(B)
    row={"VANTAGE":P.evaluate(p),"B1":P.evaluate(P.b_grid(B)),"B2":P.evaluate(P.b_pop(B)),"B3":P.evaluate(P.b_greedy(B)),"B4":P.evaluate(b_capgreedy(B))}
    row["VANTAGE"]["gap"]=gap; row["VANTAGE"]["solve_s"]=round(dt,1)
    out[B]=row
    print(B,{k:round(v["cov_total"]*100,1) for k,v in row.items()},"viol",{k:v["grid_violations"] for k,v in row.items()},"gap",round(gap,4),"s",round(dt,1))
json.dump(out,open("results_hybrid.json","w"),default=float,indent=1)
