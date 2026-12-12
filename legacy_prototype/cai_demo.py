import numpy as np, proto as P
N=P.N; T=P.T; Tmax=P.Tmax
def w(t): # Gaussian-decay weight within catchment
    z=np.where(t<=Tmax, (np.exp(-0.5*(t/Tmax)**2)-np.exp(-0.5))/(1-np.exp(-0.5)),0.0); return z
W=w(T)
Astar=1.3
def cai(plan, rho=None, t="dcfc"):
    h=P.TYPES[t]["h"]; a=P.lam[t]*h               # demand in Erlangs per hex
    sup=np.zeros(N)
    for (tt,j),c in plan.items():
        if tt==t: sup[j]=c*(1.0 if rho is None else rho.get((tt,j),1.0))
    # step 1: supply-to-demand ratio per site
    R=np.zeros(N)
    for j in range(N):
        if sup[j]>0:
            den=(a*W[:,j]).sum(); R[j]=sup[j]/den if den>0 else 0
    # step 2: accessibility per hex
    A=(W*R[None,:]).sum(axis=1)
    return a,A
rng=np.random.default_rng(3)
for t in ("dcfc","swap"):
    a,A=cai(P.exist,None,t)
    tot_sup=sum(c for (tt,j),c in P.exist.items() if tt==t)
    naive=tot_sup/(Astar*a.sum())
    under=(A<Astar); share=a[under].sum()/a.sum()
    # ghost chargers: 25% of listed stations not operational
    ex=[k for k in P.exist if k[0]==t]; ghosts=set(rng.choice(len(ex),max(1,len(ex)//4),replace=False))
    rho={ex[i]:0.0 for i in ghosts}
    a2,A2=cai(P.exist,rho,t); share2=a2[A2<Astar].sum()/a2.sum()
    naive2=sum(c*rho.get(k,1.0) for k,c in P.exist.items() if k[0]==t)/(Astar*a.sum())
    print(t,"city-wide naive adequacy (supply/required)=%.2f"%naive,"| share of demand in hexes with CAI<1: %.0f%%"%(100*share),
          "| listed->verified (25%% ghosts): naive %.2f, share underserved %.0f%% -> %.0f%%"%(naive2,100*share,100*share2))
# adequate-on-average example: scale supply up so naive>=1
for t in ("dcfc",):
    a,_=cai(P.exist,None,t)
    plan=dict(P.exist)
    # add plugs at top-demand cells until citywide ratio >=1.0, mimicking 'adequate by ratio' but badly placed (placed at few hot spots)
    order=np.argsort(-a); tot=sum(c for (tt,j),c in plan.items() if tt==t)
    k=0
    while tot<Astar*a.sum() and k<len(order):
        j=int(order[k]); 
        if (t,j) not in plan: plan[(t,j)]=3; tot+=3
        k+=1
    a,A=cai(plan,None,t)
    print("hot-spot-heavy plan: naive ratio=%.2f"%(tot/(Astar*a.sum())),"share demand with CAI<1: %.0f%%"%(100*a[A<Astar].sum()/a.sum()))
