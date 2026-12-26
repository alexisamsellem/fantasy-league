"""Calendriers de jokers tirés au hasard, plan averti : que peut rapporter une meilleure date ? (points attendus)"""
import numpy as np, sys, pickle, time
from concurrent.futures import ProcessPoolExecutor
from recherche import labo_decisions as L, guichet
from simulateur.partie import jouer
N=int(sys.argv[1]); voile=int(sys.argv[2])
def tirage(k):
    if k==0: return None
    r=np.random.default_rng(k); out={}
    for a,b in ((2,19),(20,38)):
        g=r.choice(np.arange(a,b+1),4,replace=False)
        out.update(zip(map(int,g),("wildcard","freehit","bboost","3xc")))
    return out
def f(x):
    n,ks=x; C=L.module(L.DOSSIER/"p17.py"); s=L.Memo(L.saison(n,voile)); g=L.Gardees(n,voile); C.previsions=lambda _:g
    jour={gw:dict(zip(ids,L.moyenne(E)[:,0]*pr[:,0])) for gw,(ids,_,E,pr) in g.d.items()}
    vrai=C.plan_jokers; out=[]
    for k in ks:
        P=tirage(k)
        C.plan_jokers=vrai if P is None else (lambda cal,dep,dispo,P=P:{a:j for a,j in P.items() if a>=dep and a in cal})
        for v in (100,101) if k==0 else (100,):
            p=jouer(s,C.Politique(variation=v))
            out.append((n,k,v,P,[L.attendu(j.decision,jour[j.gw])-j.cout for j in p.journees],[j.points-j.cout for j in p.journees],[(j.gw,j.decision.joker) for j in p.journees if j.decision.joker]))
    return out
if __name__=="__main__":
    T=[(n,list(range(N+1))[i::4]) for n in guichet.JOUABLES for i in range(4)]
    with ProcessPoolExecutor(2) as ex: O=[x for l in ex.map(f,T) for x in l]
    pickle.dump(O,open(L.DOSSIER/f"dates-{voile}.pkl","wb"))
    for n in guichet.JOUABLES:
        b=np.mean([sum(o[4]) for o in O if o[0]==n and o[1]==0]); h=np.array([sum(o[4]) for o in O if o[0]==n and o[1]>0])
        print(n,"nos dates %.0f"%b,"hasard moyen %+.0f écart-type %.0f meilleur %+.0f ; part au-dessus %.2f"%(h.mean()-b,h.std(),h.max()-b,(h>b).mean()))
