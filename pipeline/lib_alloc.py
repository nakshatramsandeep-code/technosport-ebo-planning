"""Phase 4 allocation helpers. All functions split a store's shelf budget (pieces) over items."""
import numpy as np, pandas as pd
from scipy.stats import poisson

def _groups(store):
    order=np.argsort(store,kind='stable'); s=store[order]; cuts=np.flatnonzero(np.diff(s))+1
    return order,np.r_[0,cuts],np.r_[cuts,len(s)],s
def largest_remainder(shares,store,budget):
    """Proportional split: budget x share, rounded so each store's pieces add up exactly."""
    order,a,b,s=_groups(store); sh=np.asarray(shares,float)[order]; res=np.zeros(len(sh))
    for i,j in zip(a,b):
        B=budget.get(s[i],0); v=np.clip(sh[i:j],0,None); tot=v.sum()
        if B<=0 or tot<=0: continue
        x=v*B/tot; fl=np.floor(x); rem=int(round(B-fl.sum()))
        if rem>0: fl[np.argpartition(-(x-fl),min(rem,len(x))-1)[:rem]]+=1
        res[i:j]=fl
    out=np.zeros(len(sh)); out[order]=res; return out
def prob_fill(lam,store,budget):
    """Probability-based fill: add pieces in order of the chance the next piece sells (Poisson P(D>=k)),
    until the store's budget is used. This maximises expected sales covered for a given number of pieces."""
    order,a,b,s=_groups(store); l=np.clip(np.asarray(lam,float)[order],1e-9,None); res=np.zeros(len(l))
    for i,j in zip(a,b):
        B=int(budget.get(s[i],0)); v=l[i:j]
        if B<=0: continue
        lo,hi=1e-6,0.999999                                    # marginal probability threshold tau
        for _ in range(28):
            tau=(lo+hi)/2; k=poisson.isf(tau,v)
            if k.sum()>B: lo=tau
            else: hi=tau
        k=poisson.isf(hi,v); k=np.where(np.isnan(k),0,k)
        left=int(B-k.sum())
        if left>0:                                              # spend leftovers on the next most likely piece
            nxt=poisson.sf(k,v); top=np.argpartition(-nxt,min(left,len(v))-1)[:left]; k[top]+=1
        res[i:j]=k
    out=np.zeros(len(l)); out[order]=res; return out
def keep_by_tau(lam,tau):
    """Keep = number of pieces that each still have at least `tau` chance of selling in the window."""
    k=poisson.isf(tau,np.clip(np.asarray(lam,float),1e-9,None)); return np.where(np.isnan(k),0,k)
def share_within_store(x,store):
    x=np.clip(np.nan_to_num(np.asarray(x,float)),0,None); tot=pd.Series(x).groupby(store).transform('sum').to_numpy()
    return np.where(tot>0,x/np.where(tot>0,tot,1),0.0)
