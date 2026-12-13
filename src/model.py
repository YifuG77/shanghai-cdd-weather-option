"""Temperature -> degree days -> capped payouts. All currency values in CNY."""
from dataclasses import dataclass
import numpy as np

TICK, LIMIT = 1000., 120.
MARGIN, PATHS, SEED = .15, 10000, 13041
DAYS = 92
day = np.arange(DAYS)
month = np.repeat([0,1,2],[30,31,31])
# A smooth seasonal mean restricted to the summer, with first and second annual harmonics.
X = np.column_stack([np.ones(DAYS)] + [f(day * j * 2*np.pi/365.25)
                                    for j in (1,2) for f in (np.sin, np.cos)])
PROJ = X @ np.linalg.pinv(X)

def degree(t,base=18.):
    return np.maximum(t-base,0).sum(axis=-1)


def pay(i, k, p, cap=LIMIT):
    call=TICK*np.clip(i-k,0,cap)
    put=TICK*np.clip(p-i,0,cap)
    return call, call-put


def price(payout):
    return payout.mean()+MARGIN*payout.std(ddof=1)


def trend_fit(y):
    x = np.arange(len(y))-(len(y)-1)/2
    b = (x @ y) / (x @ x)
    return y.mean()+b*(len(y)+1)/2, b, y-y.mean()-b*x


@dataclass
class OU:
    mu: np.ndarray
    slope: float
    rho: float
    sd: np.ndarray
    extra: float
    annual_sd: float
    daily_sd: float


def fit(T):
    n = len(T)
    # OLS on a balanced day x year panel. The centered year regressor is
    # orthogonal to the seasonal design. No lag crosses a winter.
    x = np.arange(n)-(n-1)/2
    mean = PROJ @ T.mean(axis=0)
    _, b, resid = trend_fit(T.mean(axis=1))
    e = T - mean - b*x[:,None]
    rho = np.clip((e[:,1:]*e[:,:-1]).sum()/(e[:,:-1]**2).sum(),.01,.99)
    u = e[:,1:]-rho*e[:,:-1]
    sd = np.array([np.sqrt(np.mean(u[:,month[1:]==j]**2)) for j in range(3)])
    # Variance of a summer sum under the fitted daily AR(1), calculated from
    # each independent innovation's total downstream weight.
    coeff = (1-rho**np.arange(DAYS,0,-1))/(1-rho)
    scales = sd[month].copy()
    scales[0] /= np.sqrt(1-rho**2)
    var = np.sum((coeff*scales)**2)
    target = (resid @ resid)/(n-2)*DAYS**2
    extra = np.sqrt(max(target-var,0))/DAYS
    return OU(mean+b*(n+1)/2,b,rho,sd,extra,np.sqrt(target),np.sqrt(var))


def simulate(m,z,adj=True,scale=1.):
    # Last column is an independent summer-wide innovation for the extension.
    eps=z[:,:DAYS]*m.sd[month]*scale
    eps[:,0] /= np.sqrt(1-m.rho**2)
    for j in range(1,DAYS):
        eps[:,j] += m.rho*eps[:,j-1]
    if adj: eps += z[:,DAYS,None]*m.extra*scale
    return eps+m.mu


def normals(year, n=PATHS):
    return np.random.default_rng(SEED+year).standard_normal((n,DAYS+1))


def strikes(T):
    # Fixed across competing engines. Detrended historical quartiles shifted to the target summer.
    a=degree(T)
    _,b,_=trend_fit(a)
    aligned=a+b*np.arange(len(a),0,-1)
    p,k=np.quantile(aligned,[.25,.75])
    return float(k),float(p),aligned


def quotes(T,year):
    k,p,aligned=strikes(T)
    m=fit(T)
    z=normals(year)
    raw=degree(T)
    sims={'Burn':raw,'Burn_trend':aligned,'OU':degree(simulate(m,z,False)),
          'OU_plus':degree(simulate(m,z,True))}
    return m,k,p,sims
