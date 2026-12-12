import time, json, math, numpy as np
import proto as P
from proto import *

def b_capgreedy(B, prefilter=40):
    """B4: capacity- and grid-aware greedy. Each step adds the (type, site, plugs) move with the best
    gain-per-cost where gain is measured with the SAME queue-aware evaluator (grid-feasible sizes only)."""
    plan=dict(exist); spent=sum(cost_of(t,j,c) for (t,j),c in plan.items())-sum(cost_of(t,j,c) for (t,j),c in exist.items())
    spent=0.0
    cur=evaluate(plan)["cov_total"]
    while True:
        cands=[]
        covered={t:np.zeros(N,bool) for t in TYPES}
        for (t,j) in plan: covered[t]|=A[:,j]
        for t in TYPES:
            for j in range(N):
                xm=XM[t][j]
                if xm<1: continue
                c0=plan.get((t,j),0)
                for c in {xm, max(1,math.ceil(xm/2))}:
                    if c<=c0: continue
                    k=cost_of(t,j,c)-(cost_of(t,j,c0) if c0>0 else 0)
                    if k<=0 or spent+k>B: continue
                    g=(dem[t][A[:,j]&~covered[t]]).sum()/dem[t].sum()+1e-6*(c-c0)
                    cands.append((g/k,t,j,c,k))
        if not cands: break
        cands.sort(reverse=True)
        best=None;bv=0
        for _,t,j,c,k in cands[:prefilter]:
            trial=dict(plan); trial[(t,j)]=c
            gain=evaluate(trial)["cov_total"]-cur
            if gain/k>bv: bv=gain/k;best=(t,j,c,k)
        if best is None or bv<=1e-7: break
        t,j,c,k=best; plan[(t,j)]=c; spent+=k; cur=evaluate(plan)["cov_total"]
    return plan
if __name__=="__main__":
    res=json.load(open("results.json"))
    for B in (40,80,120):
        t0=time.time(); p=b_capgreedy(B); ev=evaluate(p)
        print(B, {a:(round(b,3) if isinstance(b,float) else b) for a,b in ev.items()}, round(time.time()-t0,1),"s")
        res[str(B)]["B4_capgreedy"]=ev
    json.dump(res,open("results_b4.json","w"),default=float,indent=1)
