import numpy as np
from recherche import juge, labo_decisions as L
from simulateur import regles
r=juge.resultat(L.CHAMPION)
T=[]
for si,(n,parts) in enumerate(r["decisions"].items()):
    s=L.saison(n,False); P=L.lire_previsions(n,0)
    e={gw:dict(zip(ids,E.mean(0)[:,0]*pr[:,0])) for gw,(ids,_,E,pr) in P.items()}
    for v in range(4):
        for d in parts[str(v)]:
            if d["joker"]=="bboost": continue
            gw=d["gw"]; q=d["equipe"]; l=s.lignes[gw]
            f={i:regles.Fiche(s.postes[i],l[i]["points"],l[i]["minutes"]+l[i]["cartons"]) if i in l else regles.Fiche(s.postes[i],0,0) for i in q}
            fin=regles.onze_final(q,f)
            absents=sum(f[i].presence==0 for i in q[:11])
            eo=np.array([e[gw].get(i,0) for i in q[:11]])
            T.append([si,gw,absents,*[e[gw].get(i,0) for i in q[11:]],*[float(i in fin) for i in q[11:]],*[f[i].points*(i in fin) for i in q[11:]],*[f[i].points for i in q[11:]],eo.min(),(eo<2).sum()])
T=np.array(T); np.save("data/recherche/labo-decisions/banc.npy",T)
print("absents par journée",T[:,2].mean(), np.bincount(T[:,2].astype(int))/len(T))
print("e banc",T[:,3:7].mean(0),"entre",T[:,7:11].mean(0),"points",T[:,11:15].mean(0),"points bruts",T[:,15:19].mean(0))
print("poids = points rapportés / e",T[:,11:15].mean(0)/T[:,3:7].mean(0), "total/saison",T[:,11:15].sum(1).mean()*38)
for a in range(4):
  print([round((T[T[:,0]==s][:,11+a].mean()/T[T[:,0]==s][:,3+a].mean()),2) for s in range(6)])
