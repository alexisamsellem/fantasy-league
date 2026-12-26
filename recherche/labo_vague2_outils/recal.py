"""recalage (MOS) : reste moyen par poste, prix, distance, appris sur les cinq autres saisons"""
import sys; sys.path[:0]=['/home/user/fantasy-league','/home/user/fantasy-league/recherche/labo_vague2_outils']
from recherche import labo_vague2 as V
import numpy as np
P=np.load(V.D/"pred-T-reseaux.npz"); C=V.C; D={}
for s in V.S:
    K=V.reponses(s); sc=V.sans_chance(s); z=np.array([sc.get((int(g+h),int(i)),0) for g,h,i in K[:,:3]]); po=K[:,C["poste"]]; nm=K[:,C["matchs"]]; p=P[s]/nm
    lp=np.log(K[:,C["prix"]]/np.array([1,47,47,62,68.])[po.astype(int)]); X=np.column_stack([po==k for k in (1,2,3,4)]+[(po==k)*lp for k in (1,2,3,4)]+[(po==k)*(p-3) for k in (1,2,3,4)]+[K[:,1]-2,K[:,0]<=1])*1.
    D[s]=(X,z/nm-p,p,nm)
def go(l,cible=None):
    o={}
    for s in V.S:
        A=np.zeros((14,14));b=np.zeros(14)
        for t in V.S:
            if t==s: continue
            X,r,p,nm=D[t]; k=p>2.3; A+=X[k].T@X[k]; b+=X[k].T@r[k]
        w=np.linalg.solve(A+l*np.eye(14),b); X,r,p,nm=D[s]; g=np.clip((p-1.5)/1.,0,1); o[s]=(p+g*(X@w))*nm
        print(s,w.round(2))
    return o
if __name__=="__main__":
    V.montrer(go(3000),"recal",contre="T-reseaux"); V.montrer(go(20000),"recal_fort",contre="T-reseaux")
