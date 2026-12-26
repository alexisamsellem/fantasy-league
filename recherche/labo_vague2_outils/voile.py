import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import guichet, calendrier_cache as cc
import numpy as np
for s in guichet.JOUABLES:
    S=guichet.charger(s); con,dev=cc.calendriers(S); vrai={}
    for m in S.matchs: vrai.setdefault(m.gw,[]).append((m.domicile,m.exterieur))
    T=np.zeros((5,4),int)
    for gw in S.gws:
        for h in range(5):
            g=gw+h
            if g not in vrai: continue
            a=lambda L:{c:sum(c in m for m in L) for c in S.clubs}
            x,y=a(vrai[g]),a(con[gw].get(g,[]))
            for c in S.clubs: T[h]+=[x[c]>y[c] , x[c]<y[c], x[c]>1, 1]
    print(s,dev,"par horizon [match non annoncé, match annoncé puis retiré, vrais doubles]:",T[:,:3].tolist())
