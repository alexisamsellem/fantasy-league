"""Chance d'entrer en jeu (p1) de la base 17, journée en cours et suivantes ; garde aussi les modèles."""
import numpy as np, pickle, sys
from recherche import labo_decisions as L, guichet
for n in guichet.JOUABLES:
    C=L.module(L.DOSSIER/"b17.py"); guichet._cache=None
    p=C.Previsions(L.saison(n,False)); C.HORIZON=40
    for voile in (0,1):
        s=L.saison(n,voile); out={}
        for gw in s.gws:
            vue=s.vue(gw); gws=[g for g in range(gw,min(gw+5,39)) if g in vue.calendrier]
            cles,X,noms,lieux,dos=C.variables(vue,gws)
            C.remplir_clubs(X,noms,lieux,dos,p.reperes[0])
            base=np.column_stack([X,C.talent(X,noms,p.reperes[1])]).astype(np.float32)
            p60=np.mean([m.predict(base) for m in p.morceaux.p60],0); p1=np.maximum(p.morceaux.p1.predict(base),p60)
            P=np.zeros((len(vue.joueurs),len(gws))); pos={i:k for k,i in enumerate(vue.joueurs)}; col={g:k for k,g in enumerate(gws)}
            nb=X[:,noms.index("nb_matchs")]
            for (i,g),x,m in zip(cles,p1,nb): P[pos[i],col[g]]=1-(1-x)**m
            out[gw]=(list(vue.joueurs),gws,P)
        pickle.dump(out,open(L.DOSSIER/f"p1-{n}-{voile}.pkl","wb"))
    print(n,flush=True)
