# Fair evaluator: every plan (sites + plugs) is scored by the BEST possible dispatch of demand to its stations (LP with
# queue-capacity per site), so no method is penalised for how its plan assumes demand is split.
import json, numpy as np, sys
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
import proto as P
_o=P.milp
def _m(*a,**k):
    k['options']=dict(time_limit=600,mip_rel_gap=0.001); return _o(*a,**k)
P.milp=_m
from b4 import b_capgreedy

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

def run(label):
    print("==",label,"existing",round(lp_eval(P.exist)["cov_total"]*100,1))
    out={"existing":lp_eval(P.exist)}
    for B in (40,80,120):
        p,obj,dt,stt,gap,nu,nf=P.solve(B)
        plans={"VANTAGE":p,"B1":P.b_grid(B),"B2":P.b_pop(B),"B3":P.b_greedy(B),"B4":b_capgreedy(B)}
        row={k:lp_eval(v) for k,v in plans.items()}
        row["VANTAGE"]["gap"]=gap; row["VANTAGE"]["solve_s"]=round(dt,1); row["VANTAGE"]["milp_obj"]=obj/sum(P.dem[t].sum() for t in P.TYPES)
        out[B]=row
        print(B,{k:round(v["cov_total"]*100,1) for k,v in row.items()},"viol",{k:v["grid_violations"] for k,v in row.items()},"gap",round(gap,4),"s",round(dt,1),flush=True)
    return out
res={}
res["synthetic_mix"]=run("original synthetic class mix")
real={"swap":352471,"dcfc":25165+4135}; tot=sum(real.values()); T0=sum(P.dem[t].sum() for t in P.TYPES)
for t in P.TYPES:
    sh=P.dem[t]/P.dem[t].sum(); P.dem[t][:]=sh*T0*real[t]/tot; P.lam[t][:]=P.dem[t]*P.phi[t]*P.pi
res["real_mix"]=run("REAL Delhi class mix (92.3% 2W/3W, 7.7% 4W+bus/goods)")
json.dump(res,open("results_fair_tight.json","w"),default=float,indent=1)
