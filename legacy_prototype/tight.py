import json, numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
import proto as P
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



orig=P.milp
def m2(*a,**k):
    k["options"]=dict(time_limit=900,mip_rel_gap=0.001); return orig(*a,**k)
P.milp=m2
real={"swap":352471,"dcfc":25165+4135}; tot=sum(real.values()); T0=sum(P.dem[t].sum() for t in P.TYPES)
for t in P.TYPES:
    sh=P.dem[t]/P.dem[t].sum(); P.dem[t][:]=sh*T0*real[t]/tot; P.lam[t][:]=P.dem[t]*P.phi[t]*P.pi
out={}
for B in (120,):
    p,obj,dt,stt,gap,nu,nf=P.solve(B)
    out[B]=dict(VANTAGE=lp_eval(p),gap=gap,solve_s=dt,B4=lp_eval(b_capgreedy(B)))
    print(B,out[B],flush=True)
json.dump(out,open("results_tight.json","w"),default=float,indent=1)
