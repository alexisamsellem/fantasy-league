"""signaux de titulaire pour toutes les lignes ; index des lignes d'entraînement"""
import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V, labo_titulaire as TT, guichet
import numpy as np
from concurrent.futures import ProcessPoolExecutor
def job(s):
    sa=guichet.charger(s); X,G,noms,O,dos,K=V._lire("te",s); X=np.concatenate(X)
    f=lambda c:X[:,noms.index(c)]
    ut=(np.nan_to_num(f("minutes_0.94"))>0)|(f("part")>.003)|(f("journee")<=2)
    ex=np.array([int(i) in sa.lignes.get(int(g+h),{}) for g,h,i in K[:,:3]]); idx=np.flatnonzero(ut&ex)
    n=len(V._lire("ex",s)[6]); print(s,n,len(idx),flush=True); assert n==len(idx)
    A=np.zeros((len(K),len(TT.NOMS)),np.float32); B=A.copy()
    for g in sa.gws:
        v=sa.vue(g); p={i:k for k,i in enumerate(v.joueurs)}; q=np.flatnonzero(K[:,0]==g); w=[p[int(i)] for i in K[q,2]]
        A[q]=TT.titulaire(v)[w]; B[q]=TT.titulaire(v,True)[w] if g%5==3 else A[q]
    np.savez(V.D/f"tt-{s}.npz",test=A,train=B[idx],idx=idx)
if __name__=="__main__":
    with ProcessPoolExecutor(2) as ex: list(ex.map(job,V.S))
