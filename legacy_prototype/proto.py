import math, time, sys, json
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix, csr_matrix
rng=np.random.default_rng(7)
# ---------- hex grid (res-8-like cells, 0.737 km2) ----------
R=9; sp=0.924
cells=[(q,r) for q in range(-R,R+1) for r in range(-R,R+1) if abs(q+r)<=R]
N=len(cells)
X=np.array([sp*(q+r/2) for q,r in cells]); Y=np.array([sp*(math.sqrt(3)/2)*r for q,r in cells])
D=np.hypot(X[:,None]-X[None,:],Y[:,None]-Y[None,:])
T=D*1.3/24*60          # minutes, circuity 1.3, 24 km/h
Tmax,Wmax=10,15
A=(T<=Tmax)
# ---------- queue ----------
def erlangC(c,a):
    if a>=c: return 1.0
    s=0.0;t=1.0
    for k in range(c):
        s+=t; t*=a/(k+1)
    top=t*c/(c-a); return top/(s+top)
def Wq(c,a,h): return erlangC(c,a)*h/(c-a) if a<c else 1e9
def cap(c,h):
    lo,hi=0.0,c/h
    for _ in range(60):
        m=(lo+hi)/2
        if Wq(c,m*h,h*60)<=Wmax: lo=m
        else: hi=m
    return lo   # sessions per hour
TYPES={"swap":dict(h=5/60,P=3,cmax=12,cost=0.4),"dcfc":dict(h=30/60,P=60,cmax=8,cost=1.0)}
for t,v in TYPES.items(): v["cap"]=[0]+[cap(c,v["h"]) for c in range(1,v["cmax"]+1)]
phi={"swap":0.25,"dcfc":0.10}; pi=0.10; CFinf=0.6
CF=lambda x: CFinf+(1-CFinf)/x
# ---------- synthetic data (ALL SYNTHETIC) ----------
def blobs(n,scale):
    d=np.zeros(N)
    for _ in range(n):
        cx,cy=rng.uniform(-6,6,2); s=rng.uniform(1.5,3.0); a=rng.uniform(0.5,1.0)
        d+=a*np.exp(-((X-cx)**2+(Y-cy)**2)/(2*s*s))
    return d/d.max()*scale
dem={"swap":blobs(6,380)+rng.uniform(0,20,N),"dcfc":blobs(6,200)+rng.uniform(0,8,N)}
lam={t:dem[t]*phi[t]*pi for t in dem}
S=np.clip(rng.normal(150,50,N),20,None)           # transformer headroom kW
dgrid=rng.uniform(0.1,3.0,N)                       # km to feeder
F=2.0+1.0*dgrid                                    # new-site fixed cost (land+trenching)
def xmax(t,j):
    P=TYPES[t]["P"]; m=0
    for x in range(1,TYPES[t]["cmax"]+1):
        if x*P*CF(x)<=S[j]: m=x
    return m
XM={t:[xmax(t,j) for j in range(N)] for t in TYPES}
exist={}  # (type,j)->c0
for j in rng.choice(N,14,replace=False): exist[("dcfc",int(j))]=int(rng.integers(2,4))
for j in rng.choice(N,12,replace=False): exist[("swap",int(j))]=int(rng.integers(3,6))
for k,c0 in list(exist.items()):
    exist[k]=min(c0,XM[k[0]][k[1]]) if XM[k[0]][k[1]]>0 else c0
def cost_of(t,j,c):
    c0=exist.get((t,j),0)
    if c<=c0: return 0.0
    return TYPES[t]["cost"]*(c-c0)+(F[j] if c0==0 else 0.0)
# ---------- evaluator (common to all plans; nearest-station assignment, generous to baselines) ----------
def evaluate(plan):
    cov={}; viol=0; tot=0; spent=0
    for t in TYPES:
        st=[(j,c) for (tt,j),c in plan.items() if tt==t]
        for (j,c) in st:
            if c*TYPES[t]["P"]*CF(c)>S[j]+1e-9: viol+=1
            spent+=cost_of(t,j,c)
        load={j:0.0 for j,_ in st}; assign=np.full(N,-1)
        for i in range(N):
            best=None;bt=1e9
            for (j,c) in st:
                if A[i,j] and T[i,j]<bt: best,bt=j,T[i,j]
            if best is not None: assign[i]=best; load[best]+=lam[t][i]
        covd=0
        for i in range(N):
            j=assign[i]
            if j<0: continue
            c=dict(st)[j]; frac=min(1.0,TYPES[t]["cap"][c]/load[j]) if load[j]>0 else 1.0
            covd+=dem[t][i]*frac
        cov[t]=covd/dem[t].sum()
    w=sum(dem[t].sum() for t in TYPES)
    totcov=sum(cov[t]*dem[t].sum() for t in TYPES)/w
    return dict(cov_total=totcov,cov_swap=cov["swap"],cov_dcfc=cov["dcfc"],grid_violations=viol,spent=spent)
base_plan=dict(exist)
# ---------- VANTAGE MILP ----------
def solve(B,tl=120):
    sites=[]  # (t,j,c)
    for t in TYPES:
        for j in range(N):
            c0=exist.get((t,j),0)
            lo=max(c0,1); hi=max(XM[t][j],c0)
            if (t,j) in exist or XM[t][j]>=1:
                for c in range(lo,hi+1): sites.append((t,j,c))
    nu=len(sites); uidx={s:k for k,s in enumerate(sites)}
    pairs=[];
    for t in TYPES:
        for j in range(N):
            if any(s[0]==t and s[1]==j for s in []): pass
    jt=sorted({(s[0],s[1]) for s in sites})
    fidx={}
    for (t,j) in jt:
        for i in np.where(A[:,j])[0]: fidx[(i,j,t)]=nu+len(fidx)
    nv=nu+len(fidx)
    cobj=np.zeros(nv)
    for (i,j,t),k in fidx.items(): cobj[k]=-dem[t][i]
    rows=[];lb=[];ub=[]
    M=lil_matrix((N*2+len(jt)*2+1,nv)); r=0
    # demand <=1
    byit={}
    for (i,j,t),k in fidx.items(): byit.setdefault((i,t),[]).append(k)
    for (i,t),ks in byit.items():
        if r>=M.shape[0]: break
        for k in ks: M[r,k]=1
        lb.append(-np.inf);ub.append(1);r+=1
    M=M[:r] if False else M
    rows_cnt=r
    # capacity & one-level per site
    extra=lil_matrix((len(jt)*2,nv)); lb2=[];ub2=[]; e=0
    bj={}
    for (i,j,t),k in fidx.items(): bj.setdefault((t,j),[]).append((i,k))
    lev={}
    for s,k in uidx.items(): lev.setdefault((s[0],s[1]),[]).append((s[2],k))
    for (t,j) in jt:
        for i,k in bj.get((t,j),[]): extra[e,k]=lam[t][i]
        for c,k in lev[(t,j)]: extra[e,k]=-TYPES[t]["cap"][c]
        lb2.append(-np.inf);ub2.append(0);e+=1
        for c,k in lev[(t,j)]: extra[e,k]=1
        if (t,j) in exist: lb2.append(1);ub2.append(1)
        else: lb2.append(0);ub2.append(1)
        e+=1
    bud=np.zeros(nv)
    for s,k in uidx.items(): bud[k]=cost_of(*s)
    from scipy.sparse import vstack
    Mtop=M[:rows_cnt].tocsr()
    cons=[LinearConstraint(Mtop,lb,ub),LinearConstraint(extra.tocsr(),lb2,ub2),LinearConstraint(csr_matrix(bud),-np.inf,B)]
    integrality=np.zeros(nv); integrality[:nu]=1
    bounds=Bounds(np.zeros(nv),np.ones(nv))
    t0=time.time()
    res=milp(cobj,constraints=cons,integrality=integrality,bounds=bounds,options=dict(time_limit=tl,mip_rel_gap=0.01))
    dt=time.time()-t0
    plan={}
    if res.x is not None:
        for s,k in uidx.items():
            if res.x[k]>0.5: plan[(s[0],s[1])]=s[2]
    return plan,-res.fun if res.x is not None else None,dt,res.status,getattr(res,'mip_gap',None),nu,len(fidx)
# ---------- baselines ----------
def b_pop(B):   # population/demand-proportional: top-demand cells, fixed 3 dcfc / 4 swap
    plan=dict(exist); spent=0
    order=np.argsort(-(dem["dcfc"]/dem["dcfc"].sum()+dem["swap"]/dem["swap"].sum()))
    for j in order:
        for t,c in (("dcfc",3),("swap",4)):
            if (t,int(j)) in plan: continue
            k=cost_of(t,int(j),c)
            if spent+k<=B: plan[(t,int(j))]=c; spent+=k
        if spent>=B-0.5: break
    return plan
def b_grid(B):  # MoP-style: one dcfc(3)+swap(4) station per 3km x 3km square, ignoring queues & grid
    plan=dict(exist); spent=0
    sqid=lambda i:(int(X[i]//3),int(Y[i]//3))
    sq={}
    for i in range(N): sq.setdefault(sqid(i),[]).append(i)
    score=lambda i: dem["dcfc"][i]/dem["dcfc"].sum()+dem["swap"][i]/dem["swap"].sum()
    order=sorted(sq.values(),key=lambda v:-sum(score(i) for i in v))
    for v in order:
        j=int(max(v,key=score))
        for t,c in (("dcfc",3),("swap",4)):
            if any(tt==t and sqid(jj)==sqid(j) for (tt,jj) in plan): continue
            k=cost_of(t,j,c)
            if spent+k<=B: plan[(t,j)]=c; spent+=k
    return plan
def b_greedy(B):  # greedy max distance-coverage, ignores queue and grid (max-size sites)
    plan=dict(exist); spent=0
    covered={t:np.zeros(N,bool) for t in TYPES}
    for (t,j) in plan: covered[t]|=A[:,j]
    while True:
        best=None;bv=0
        for t in TYPES:
            c=TYPES[t]["cmax"]
            for j in range(N):
                if (t,j) in plan: continue
                k=cost_of(t,j,c)
                if spent+k>B: continue
                gain=(dem[t][A[:,j]&~covered[t]]).sum()/dem[t].sum()
                if gain/k>bv: bv=gain/k;best=(t,j,c,k)
        if best is None: break
        t,j,c,k=best; plan[(t,j)]=c; spent+=k; covered[t]|=A[:,j]
    return plan
if __name__=="__main__":
    print("cells",N,"area km2",round(N*0.737),"existing",len(exist))
    print("caps dcfc",[round(x,2) for x in TYPES['dcfc']['cap']])
    print("xmax dcfc dist",np.bincount(XM['dcfc']))
    print("baseline existing:",evaluate(exist))
    out={}
    for B in (40,80,120):
        row={}
        p,obj,dt,stt,gap,nu,nf=solve(B)
        ev=evaluate(p); ev["milp_obj_cov"]=obj/ sum(dem[t].sum() for t in TYPES); ev["solve_s"]=round(dt,1); ev["status"]=int(stt); ev["gap"]=gap; ev["nbin"]=nu; ev["nflow"]=nf
        row["VANTAGE"]=ev
        row["B1_grid_rule"]=evaluate(b_grid(B)); row["B2_demand_prop"]=evaluate(b_pop(B)); row["B3_greedy"]=evaluate(b_greedy(B))
        out[B]=row
        print("B=",B)
        for k,v in row.items(): print("  ",k,{a:(round(b,3) if isinstance(b,float) else b) for a,b in v.items()})
    json.dump(out,open("results.json","w"),default=float,indent=1)
