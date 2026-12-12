import json, numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
import proto as P
def lp_eval(plan):
    tot=0.0; cov={}; viol=0; spent=0.0
    for t in P.TYPES:
        st=[(j,c) for (tt,j),c in plan.items() if tt==t]
        for (j,c) in st:
            if c*P.TYPES[t]["P"]*P.CF(c)>P.S[j]+1e-9: viol+=1
            spent+=P.cost_of(t,j,c)
        dem=P.dem[t]; lam=P.lam[t]; cap=P.TYPES[t]["cap"]
        pairs=[(i,k) for i in range(P.N) for k,(j,c) in enumerate(st) if P.A[i,j]]
        if not pairs: cov[t]=0.0; continue
        n=len(pairs); cvec=-np.array([dem[i] for i,k in pairs])
        Aub=lil_matrix((P.N+len(st),n)); b=np.zeros(P.N+len(st))
        for v,(i,k) in enumerate(pairs):
            Aub[i,v]=1; Aub[P.N+k,v]=lam[i]
        b[:P.N]=1
        for k,(j,c) in enumerate(st): b[P.N+k]=cap[c]
        r=linprog(cvec,A_ub=Aub.tocsr(),b_ub=b,bounds=(0,1),method="highs")
        cov[t]=-r.fun/dem.sum()
    w=sum(P.dem[t].sum() for t in P.TYPES)
    totcov=sum(cov[t]*P.dem[t].sum() for t in P.TYPES)/w
    return dict(cov_total=totcov,cov_swap=cov["swap"],cov_dcfc=cov["dcfc"],grid_violations=viol,spent=spent)


TRUE_CAP={t:list(P.TYPES[t]["cap"]) for t in P.TYPES}; TRUE_XM={t:list(P.XM[t]) for t in P.XM}
def planner(B,mode):
    for t in P.TYPES:
        P.TYPES[t]["cap"]=list(TRUE_CAP[t]); P.XM[t]=list(TRUE_XM[t])
    if mode=="noqueue":   # plan as if every plug can run at full utilisation
        for t in P.TYPES:
            h=P.TYPES[t]["h"]; P.TYPES[t]["cap"]=[c/h*0.999 for c in range(len(TRUE_CAP[t]))]
    if mode=="nogrid":    # ignore transformer headroom
        for t in P.TYPES: P.XM[t]=[P.TYPES[t]["cmax"]]*P.N
    p=P.solve(B)[0]
    for t in P.TYPES:
        P.TYPES[t]["cap"]=list(TRUE_CAP[t]); P.XM[t]=list(TRUE_XM[t])
    return p
def run(label):
    out={}
    for B in (40,80,120):
        row={}
        for m in ("full","noqueue","nogrid"):
            row[m]=lp_eval(planner(B,m)); print(label,B,m,round(row[m]["cov_total"]*100,1),row[m]["grid_violations"],flush=True)
        out[B]=row
    return out
res={"synthetic_mix":run("syn")}
real={"swap":352471,"dcfc":25165+4135}; tot=sum(real.values()); T0=sum(P.dem[t].sum() for t in P.TYPES)
for t in P.TYPES:
    sh=P.dem[t]/P.dem[t].sum(); P.dem[t][:]=sh*T0*real[t]/tot; P.lam[t][:]=P.dem[t]*P.phi[t]*P.pi
res["real_mix"]=run("real")
json.dump(res,open("results_ablation.json","w"),default=float,indent=1)
