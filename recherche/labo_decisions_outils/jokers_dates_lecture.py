import pickle,numpy as np
from recherche import labo_decisions as L, guichet
for voile in (1,0):
    O=pickle.load(open(L.DOSSIER/f"dates-{voile}.pkl","rb"))
    X=[];Y=[];S=[]
    for n,k,v,P,a,p,j in O:
        d=dict((x,g) for g,x in j if g<20); e=dict((x,g) for g,x in j if g>19)
        if k==0: print(voile,n,v,j,round(sum(a))); continue
        X.append([d.get("wildcard",19),d.get("freehit",19),d.get("bboost",19),d.get("3xc",19),e.get("wildcard",38),e.get("freehit",38),e.get("bboost",38),e.get("3xc",38)]);Y.append(sum(a));S.append(n)
    X=np.array(X);Y=np.array(Y,float);S=np.array(S)
    for n in set(S): Y[S==n]-=Y[S==n].mean()
    for c,nom in enumerate("wc fh bb 3c WC FH BB 3C".split()):
        b=[(2,5),(6,10),(11,15),(16,19)] if c<4 else [(20,24),(25,28),(29,33),(34,38)]
        print(nom," ".join("J%d-%d %+.0f(%d)"%(lo,hi,Y[(X[:,c]>=lo)&(X[:,c]<=hi)].mean(),((X[:,c]>=lo)&(X[:,c]<=hi)).sum()) for lo,hi in b), "± %.0f"%(Y.std()/36**.5))
