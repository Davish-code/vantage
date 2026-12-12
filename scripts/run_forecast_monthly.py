"""Monthly class-wise EV forecast for Delhi (VAHAN monthly registrations).
Backtest: train to 2025-10, predict 12 months 2025-11..2026-10. Last full month = 2026-10 (2026-11 partial, dropped).
Models: M0 mean of last 12 mo, M1 linear trend (last 24 mo), M2 Holt damped trend, M3 logistic S-curve on cumulative stock.
Scenarios (assumption ids in output): LOW flat, BASE best-by-backtest, HIGH policy path (car EV share ramps to POLICY_SHARE)."""
import csv, io, json, sys, glob, numpy as np
from scipy.optimize import curve_fit
RAW="data/raw/vahan/"
G={"2W":["M-Cycle/Scooter","Moped","Motorised Cycle (CC 25cc)","Motor Cycle/Scooter-Used For Hire","M-Cycle/Scooter-With Side Car"],
"3W":["Three Wheeler (Goods)","Three Wheeler (Passenger)","Three Wheeler (Personal)","e-Rickshaw with Cart (G)","e-Rickshaw(P)"],
"Car":["Motor Car","Motor Cab","Luxury Cab","Maxi Cab"],
"Bus":["Bus","Omni Bus","Omni Bus (Private Use)","Educational Institution Bus","School Bus"],
"Goods":["Goods Carrier","Articulated Vehicle"]}
def load():
    months=[]; rows={}
    for f in ["m-19-21.csv","m-22-24.csv","m-25-26.csv"]:
        t=open(RAW+f,encoding="utf-8-sig").read(); t=t[t.index("Vehicle Class,"):]
        r=list(csv.reader(io.StringIO(t))); h=r[0][1:-1]; months+=h
        for x in r[1:]:
            if x: rows.setdefault(x[0],[]).extend(int(v) for v in x[1:-1])
    out={g:np.sum([rows[k] for k in ks if k in rows],axis=0).astype(float) for g,ks in G.items()}
    return months,out
months,S=load()
LAST=months.index("2026-Oct")+1      # drop partial Nov
months=months[:LAST]; S={g:v[:LAST] for g,v in S.items()}
POLICY_SHARE=0.30   # Delhi EV policy target: 30% of new cars electric (policy figure, as in Round 1)
# A-POL-1 now MEASURED (VAHAN Public Report, Delhi, all RTOs, ALL fuels, financial years; Motor Car + Motor Cab):
#   FY22-23 191,724 | FY23-24 203,244 | FY24-25 191,863 | FY25-26 201,085  (FY26-27 partial: 152,436 so far)
# Mean of the last three complete years = 198,731 -> 199,000 new cars+cabs per year (was my 150,000 guess).
DELHI_NEW_CARS_YR=199000
def m0(y,h): return np.full(h,y[-12:].mean())
def m1(y,h):
    w=y[-24:]; x=np.arange(len(w)); b,a=np.polyfit(x,w,1); return np.maximum(a+b*np.arange(len(w),len(w)+h),0)
def m2(y,h):
    best=None
    for al in (.1,.2,.3,.5):
        for be in (.05,.1,.2):
            for ph in (.8,.9,.98):
                l,b=y[:12].mean(),0.0; sse=0
                for v in y[12:]:
                    p=l+ph*b; sse+=(v-p)**2; ln=al*v+(1-al)*p; b=be*(ln-l)+(1-be)*ph*b; l=ln
                if best is None or sse<best[0]: best=(sse,al,be,ph,l,b)
    _,al,be,ph,l,b=best
    return np.maximum(np.array([l+sum(ph**i for i in range(1,k+1))*b for k in range(1,h+1)]),0)
def m3(y,h):
    c=np.cumsum(y); t=np.arange(len(c))
    f=lambda t,K,r,t0: K/(1+np.exp(-r*(t-t0)))
    try:
        p,_=curve_fit(f,t,c,p0=[c[-1]*3,.05,len(c)],bounds=([c[-1],1e-3,0],[c[-1]*50,.5,len(c)*3]),maxfev=20000)
        T=np.arange(len(c)-1,len(c)+h); cc=f(T,*p); return np.maximum(np.diff(cc),0)
    except Exception: return m1(y,h)
M={"M0 mean12":m0,"M1 linear24":m1,"M2 holt-damped":m2,"M3 logistic":m3}
def wape(a,p): return float(np.abs(a-p).sum()/max(a.sum(),1))
def cum_err(a,p): return float((p.sum()-a.sum())/max(a.sum(),1))
res={}; best={}
tr=len(months)-12
for g,y in S.items():
    res[g]={}
    for n,f in M.items():
        p=f(y[:tr],12); res[g][n]={"wape":wape(y[tr:],p),"stock_err_12m":cum_err(y[tr:],p)}
    best[g]=min(res[g],key=lambda n:res[g][n]["wape"])
# forward
HM=50  # Nov 2026 .. Dec 2030
fm=[]; yy,mm=2026,11
for i in range(HM): fm.append(f"{yy}-{mm:02d}"); mm+=1; yy+=(mm>12); mm=1 if mm>12 else mm
stock0={g:float(S[g].sum()) for g in S}
scen={"low":{}, "base":{}, "high":{}}; breaks={}
for g,y in S.items():
    r6=y[-10:].mean(); p12=y[-22:-10].mean()
    brk = p12>0 and (r6/p12<0.5 or r6/p12>2.5)          # structural break rule (A-BRK-1)
    base=np.full(HM,y[-6:].mean()) if brk else M[best[g]](y,HM)
    breaks[g]=bool(brk); scen["base"][g]=base
    scen["low"][g]=np.maximum(0.0,base-0.5*np.abs(base-y[-12:].mean()))   # A-LOW-1: half the growth (or half the decline) of base relative to the last-12-month mean
    hi=base.copy()
    if g=="Car":
        tgt=POLICY_SHARE*DELHI_NEW_CARS_YR/12               # monthly registrations at 30% share
        ramp=np.linspace(0,1,HM)                            # linear ramp, reached Dec 2030
        hi=np.maximum(base*1.25,y[-12:].mean()+(tgt-y[-12:].mean())*ramp)   # policy path is a FLOOR for the high case; trend +25% (A-HIGH-1) when that is higher
    else: hi=base*1.25                                       # A-HIGH-1: +25% vs base
    scen["high"][g]=hi
out={"months_history":months,"history":{g:S[g].tolist() for g in S},"stock_2026_10":stock0,
 "backtest":res,"best_model":best,"structural_break_flat_level":breaks,"forecast_months":fm,
 "assumptions":{"A-POL-1":{"policy_car_share":POLICY_SHARE,"delhi_new_cars_per_year":DELHI_NEW_CARS_YR,"note":"MEASURED: mean of FY23-24, FY24-25, FY25-26 Delhi new Motor Car + Motor Cab registrations, all fuels (VAHAN Public Report). Older years undercount (active-vehicle filter), so only recent complete years are used."},
  "A-LOW-1":"low = base minus half the distance between base and the last-12-month mean (half the growth, never below 0)","A-HIGH-1":"high = base +25% for non-car classes; car = max(base +25%, linear ramp to policy) share by 2030-12",
  "A-BRK-1":"if last-10-month mean is <0.5x or >2.5x the prior 12 months, base = flat at last-6-month mean (policy/regime break, not forecastable)","partial_month_dropped":"2026-Nov","scrappage":"ignored (EV fleet young)"},"scenarios":{}}
for s in scen:
    out["scenarios"][s]={g:{"monthly":scen[s][g].round(0).tolist(),
      "stock_end":{str(Y):round(stock0[g]+scen[s][g][:(Y-2026)*12+2].sum()) for Y in (2027,2028,2029,2030)}} for g in S}
json.dump(out,open("data/app/forecast_monthly.json","w"))
print("best model per class:",best,"breaks:",breaks)
for g in S: print(g,{n:(round(v['wape'],2),round(v['stock_err_12m'],2)) for n,v in res[g].items()})
for s in scen:
    tot={Y:sum(out["scenarios"][s][g]["stock_end"][str(Y)] for g in S) for Y in (2027,2028,2029,2030)}; print(s,tot)
print("stock now",{g:int(v) for g,v in stock0.items()},int(sum(stock0.values())))
