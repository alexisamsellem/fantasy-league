"""Prévisions par modèle AVANT la présence annoncée, présence à part (base 17)."""
import numpy as np, pickle, sys
from concurrent.futures import ProcessPoolExecutor
from recherche import labo_decisions as L, guichet
def f(n):
    C=L.module(L.DOSSIER/"b17.py"); p=C.Previsions(L.saison(n,False)); C.HORIZON=40
    for voile in (0,1):
        s=L.saison(n,voile); out={}
        for gw in s.gws:
            vue=s.vue(gw); gws=[g for g in range(gw,min(gw+5,39)) if g in vue.calendrier]
            cles,X,noms,lieux,dos=C.variables(vue,gws)
            C.remplir_clubs(X,noms,lieux,dos,p.reperes[0])
            tout=np.column_stack([X,C.talent(X,noms,p.reperes[1]),C.signaux(vue,gws),C.foule(X,noms)]).astype(np.float32); base=tout[:,:-24]
            la=np.nan_to_num(X[:,noms.index("presence")],nan=1.0); nb=X[:,noms.index("nb_matchs")]
            P=np.array([p.morceaux.predict(base),*(m.predict(base) for m in p.directs),np.mean([m.predict(tout[:,:-16]) for m in p.signaux],0),p.neurones.predict(tout)])*nb
            B=np.zeros((5,len(vue.joueurs),len(gws))); A=np.ones(B.shape[1:]); pos={i:k for k,i in enumerate(vue.joueurs)}; col={g:k for k,g in enumerate(gws)}
            ou=np.array([(pos[i],col[g]) for i,g in cles]); B[:,ou[:,0],ou[:,1]]=P; A[ou[:,0],ou[:,1]]=la
            out[gw]=(list(vue.joueurs),gws,B,A)
        pickle.dump(out,open(L.DOSSIER/f"brut-{n}-{voile}.pkl","wb"))
    return n
if __name__=="__main__":
    with ProcessPoolExecutor(int(sys.argv[1])) as ex:
        for n in ex.map(f,guichet.JOUABLES): print(n,flush=True)
