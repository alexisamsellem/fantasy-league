import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
P=np.load(V.D/"pred-T-reseaux.npz"); C=V.C; A={}
for s in V.S:
    K=V.reponses(s); sc=V.sans_chance(s); z=np.array([sc.get((int(g+h),int(i)),0) for g,h,i in K[:,:3]]); k=P[s]>0
    A[s]=(K,P[s],z)
def tab(nom,f,cats,cond=lambda K,p:p>2.5):
    print("==",nom)
    for c in cats:
        o=[];n=0
        for K,p,z in A.values():
            m=cond(K,p)&(f(K,p)==c); n+=m.sum(); o.append((z-p)[m].mean() if m.sum()>20 else np.nan)
        print(f"  {str(c):8s} n={n:6d}",np.round(o,2),"moy",np.round(np.nanmean(o),2))
nm=lambda K,p:K[:,C["matchs"]]
tab("matchs",nm,(1,2,3)); 
tab("double par horizon",lambda K,p:K[:,1]+10*nm(K,p),(20,21,22,23,24))
simple=lambda K,p:(p>3)&(nm(K,p)==1)
tab("poste",lambda K,p:K[:,C["poste"]],(1,2,3,4),simple)
tab("prix",lambda K,p:np.digitize(K[:,C["prix"]],[50,60,75,95,115]),range(6),simple)
tab("horizon",lambda K,p:K[:,1],range(5),simple)
tab("moment",lambda K,p:np.digitize(K[:,0],[2,6,12,20,30]),range(6),simple)
tab("niveau prévu",lambda K,p:np.digitize(p,[3,3.5,4,4.5,5,6]),range(7),lambda K,p:(p>2.5)&(nm(K,p)==1))
tab("poste x prix",lambda K,p:K[:,C["poste"]]*10+np.digitize(K[:,C["prix"]],[50,60,80,100]),(10,11,20,21,22,30,31,32,33,34,41,42,43,44),simple)
