"""Erlang C queue maths. a = offered load in Erlangs (arrival rate x session time), c = plugs."""
def erlang_c(c:int,a:float)->float:
    """Probability that an arriving EV has to wait. Needs c > a."""
    if c<=a: return 1.0
    s=0.0; t=1.0
    for k in range(c):
        s+=t; t*=a/(k+1)
    top=t*c/(c-a)
    return top/(s+top)

def mean_wait_min(c:int,a:float,session_min:float)->float:
    """Mean queueing wait W_q in minutes (M/M/c)."""
    if c<=a: return float("inf")
    return erlang_c(c,a)*session_min/(c-a)

def capacity(c:int,session_min:float,w_max_min:float=15.0,tol:float=1e-6)->float:
    """Largest offered load a (Erlangs) that c plugs can carry with W_q <= w_max (bisection)."""
    lo,hi=0.0,float(c)-1e-9
    for _ in range(200):
        mid=(lo+hi)/2
        if mean_wait_min(c,mid,session_min)<=w_max_min: lo=mid
        else: hi=mid
        if hi-lo<tol: break
    return lo

def coincidence_factor(x:int,cf_inf:float=0.6)->float:
    return cf_inf+(1-cf_inf)/x

def grid_load_kw(x:int,power_kw:float,cf_inf:float=0.6)->float:
    return x*power_kw*coincidence_factor(x,cf_inf)

def max_plugs_for_transformer(headroom_kw:float,power_kw:float,cf_inf:float=0.6,cmax:int=20)->int:
    best=0
    for x in range(1,cmax+1):
        if grid_load_kw(x,power_kw,cf_inf)<=headroom_kw: best=x
    return best
