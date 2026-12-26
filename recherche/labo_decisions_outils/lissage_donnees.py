import numpy as np, pandas as pd
from recherche import labo_decisions as L, guichet
rows=[]
for si,n in enumerate(guichet.JOUABLES):
    s=L.saison(n,False); P=L.lire_previsions(n,0); prec={}
    for gw in sorted(P):
        ids,gws,E,pr=P[gw]; cur={}
        v=s.vue(gw)
        for k,g in enumerate(gws[:6]):
            for j,i in enumerate(ids):
                cur[i,g]=(E[0,j,k]*pr[j,k],E[1,j,k]*pr[j,k],pr[j,k])
                if k<5 and (i,g) in prec and prec[i,g] is not None:
                    a=prec[i,g]; 
                    if E[:,j,k].mean()*pr[j,k]>1.5 or (a[0]+a[1])/2>1.5:
                        l=s.lignes[g].get(i)
                        rows.append((si,gw,g-gw,*cur[i,g],*a,l["points"] if l else 0,vars(v)["poste"][i],v.prix[i]))
        prec=cur
D=pd.DataFrame(rows,columns="s gw h r a p r0 a0 p0 y poste prix".split()); D.to_pickle("data/recherche/labo-decisions/lisse.pkl"); print(len(D))
