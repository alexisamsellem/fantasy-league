"""Fabrique les prévisions corrigées par statut (base « b17s »), table apprise sur les cinq AUTRES saisons."""
import numpy as np, pickle, shutil
from recherche import labo_decisions as L, guichet
W=L.POIDS_17[1:]/L.POIDS_17[1:].sum()
def genre(A):
    """0 absent sans date, 1 absent avec retour prévu, 2 : 25 %, 3 : 50 %, 4 : 75 % ; -1 : rien."""
    a=A[:,0]; g=np.full(len(a),-1); g[a<1]=4; g[a<.6]=3; g[a<.4]=2; g[a==0]=np.where(A[a==0].max(1)>0,1,0); return g
def lignes(n):
    s=L.saison(n,True); P=pickle.load(open(L.DOSSIER/f"brut-{n}-1.pkl","rb")); R=[]
    for gw,(ids,gws,B,A) in P.items():
        raw=np.tensordot(W,B[1:],1); g=genre(A)
        for k in np.flatnonzero(g>=0):
            for h,j in enumerate(gws):
                if raw[k,h]>0:
                    l=s.lignes[j].get(ids[k]); R.append((g[k],h,A[k,h]>0,raw[k,h],l["points"] if l else 0))
    return np.array(R,float)
D={n:lignes(n) for n in guichet.JOUABLES}
def table(noms):
    R=np.concatenate([D[n] for n in noms]); T=np.ones((5,5,2))
    for a in range(5):
        for h in range(5):
            for la in (0,1):
                m=(R[:,0]==a)&(R[:,1]==h)&(R[:,2]==la)
                T[a,h,la]=(R[m,4].sum()+20*0.5)/(R[m,3].sum()+20) if m.sum()>30 else np.nan
    return T
if __name__=="__main__":
    out={n:table([x for x in guichet.JOUABLES if x!=n]) for n in guichet.JOUABLES}; out["autre"]=table(guichet.JOUABLES)
    pickle.dump(out,open(L.DOSSIER/"statut.pkl","wb"))
    for n,T in out.items(): print(n); print(np.round(np.hstack([T[:,:,0],T[:,:,1]]),2))
    shutil.copy(L.DOSSIER/"b17.py",L.DOSSIER/"b17s.py")
    for n in guichet.JOUABLES:
        for voile in (0,1):
            P=pickle.load(open(L.DOSSIER/f"brut-{n}-{voile}.pkl","rb")); Q=pickle.load(open(L.DOSSIER/f"prev-b17-{n}-{voile}.pkl","rb")); T=out[n]
            for gw,(ids,gws,B,A) in P.items():
                i2,toutes,E,pr=Q[gw]; assert i2==ids and toutes[:len(gws)]==gws
                raw=np.tensordot(W,B[1:],1); g=genre(A); k=np.flatnonzero(g>=0)
                for h in range(len(gws)): E[:,k,h]=raw[k,h]*T[g[k],h,(A[k,h]>0).astype(int)]
                assert np.isfinite(E).all(),(n,gw)
            pickle.dump(Q,open(L.DOSSIER/f"prev-b17s-{n}-{voile}.pkl","wb"))
            shutil.copy(L.DOSSIER/f"p1-{n}-{voile}.pkl",L.DOSSIER/f"p1-{n}-{voile}.pkl.bak")
