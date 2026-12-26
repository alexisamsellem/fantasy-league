"""Comment la prévision d'un même match bouge-t-elle en une semaine ?"""
import numpy as np, pickle
from recherche import labo_decisions as L, guichet
Q=np.linspace(0,1,41); out={}
for n in guichet.JOUABLES:
    P=L.lire_previsions(n,1); r=[];w=[];hh=[]
    for gw in sorted(P):
        if gw+1 not in P or gw<2: continue
        a,ga,Ea,pa=P[gw]; b,gb,Eb,pb=P[gw+1]; A=L.moyenne(Ea)*pa; B=L.moyenne(Eb)*pb
        com=[g for g in ga[1:5] if g in gb]
        if not com: continue
        ia=[ga.index(g) for g in com]; ib=[gb.index(g) for g in com]; pos={i:k for k,i in enumerate(b)}
        for k,i in enumerate(a):
            x=A[k,ia]
            if i in pos and x.mean()>2.0:
                y=B[pos[i],ib]; r.append(y.sum()/x.sum()); w.append(x.mean())
                if len(com)>2: hh.append(((y-x)/x.mean()))
    out[n]=np.array(r); H=np.array([h[:3] for h in hh]); 
    print(n,len(r),"moyenne %.3f mediane %.3f ec %.3f"%(np.mean(r),np.median(r),np.std(r)),"q",np.round(np.quantile(r,[.01,.05,.25,.5,.75,.95,.99]),2),"corr entre semaines",np.round(np.corrcoef(H.T)[0,1:],2))
pickle.dump(out,open(L.DOSSIER/"revisions.pkl","wb"))
for n in guichet.JOUABLES:
    x=np.concatenate([v for k,v in out.items() if k!=n]); print(repr(n),tuple(float(z) for z in np.round(np.quantile(x,np.linspace(.0125,.9875,21)),2)))
