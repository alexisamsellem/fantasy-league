import numpy as np
R=np.load("data/recherche/labo-decisions/panneau.npy")
s,gw,h,po,prix,part,ach,ve,r,a,y,nb=R.T
ep=(r+a)/2
# achetables : 150 mieux prevus ou plus possedes par (s,gw,h)
g=s*10000+gw*100+h
ok=np.zeros(len(R),bool)
for k in np.unique(g):
    i=np.flatnonzero(g==k); ok[i[np.argsort(-ep[i])[:120]]]=1; ok[i[np.argsort(-part[i])[:120]]]=1
Z=lambda: None
print("bloc h  | corr ep, part, log part | top21 points par match: modele, part, melanges")
def top(score,m,k=20):
    out=[]
    for x in np.unique(g[m]):
        i=np.flatnonzero((g==x)&m); out.append(y[i[np.argsort(-score[i])[:k]]].mean())
    return np.mean(out)
def rk(v,m):   # rang normalise->echelle ep
    out=np.zeros(len(v))
    for x in np.unique(g[m]):
        i=np.flatnonzero((g==x)&m); o=np.argsort(np.argsort(-v[i])); out[i]=np.sort(ep[i])[::-1][o]
    return out
for lo,hi in ((1,1),(2,2),(3,3),(4,5),(6,8),(9,14),(15,38)):
  for hs in ((0,),(1,2,3,4)):
    m=ok&(gw>=lo)&(gw<=hi)&np.isin(h,hs)&(nb==1)
    f=rk(part,m)
    c=[]
    for si in range(6):
        k=m&(s==si); X=np.column_stack([np.ones(k.sum()),ep[k],f[k]]); c.append(np.linalg.lstsq(X,y[k],rcond=None)[0][1:])
    c=np.array(c)
    print(lo,hi,hs,"coef ep %.2f foule %.2f (>0: %d/6)"%(c[:,0].mean(),c[:,1].mean(),(c[:,1]>0).sum()),"top20",*["%.2f"%top((1-w)*ep+w*f,m) for w in (0,.15,.3,.5,1)])
