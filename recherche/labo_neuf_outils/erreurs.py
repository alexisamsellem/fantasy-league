"""Erreur de chaque pièce ajoutée à la base, le jour même et ensuite (points sans chance)."""
import sys,pickle,json,numpy as np
sys.path[:0]=["/home/user/fantasy-league","/home/user/fantasy-league/recherche/labo_neuf_outils"]
from recherche import labo_vague2 as V
from match_cale import cale,B
D="/home/user/fantasy-league/data/recherche/labo-neuf/"
F=pickle.load(open(D+"oublis.pkl","rb")); R=pickle.load(open(D+"susp.pkl","rb")); W=json.load(open(D+"oublis.json"))
def err(P):
    o=[]
    for s in V.S:
        K=V.reponses(s); m=(B[s]>2)&(K[:,10]==1); z=R[s][2]; o.append([((P[s]/K[:,10]-z)[m&h]**2).mean() for h in (K[:,1]==0,K[:,1]>0)])
    return np.array(o)
def ou(P,w):
    r={}
    for s in V.S:
        nm=V.reponses(s)[:,10]; p=P[s]/nm; r[s]=np.maximum(p+F[s][:,[0,1,3]]@(np.array(W[s])*w)*np.clip(p-.5,0,1),0)*nm
    return r
M={s:cale(s,False) for s in V.S}; mix={s:.67*B[s]+.33*M[s] for s in V.S}
e0=err({s:B[s] for s in V.S}); print("base",e0.mean(0))
for n,P in (("oublis",ou({s:B[s] for s in V.S},1)),("abs seul",ou({s:B[s] for s in V.S},np.array([1,0,0]))),("susp seul",ou({s:B[s] for s in V.S},np.array([0,1,0]))),("susp x2",ou({s:B[s] for s in V.S},np.array([0,2,0]))),("retour seul",ou({s:B[s] for s in V.S},np.array([0,0,1]))),("match",mix),("match+oublis",ou(mix,1)),("match+susp+ret",ou(mix,np.array([0,1,1])))):
    e=err(P)-e0; print(n,"J %+.4f (%d/6)  J+1..4 %+.4f (%d/6)"%(e[:,0].mean(),(e[:,0]<0).sum(),e[:,1].mean(),(e[:,1]<0).sum()))
f=V.D/"pred-EL-tout-6000-z.npz"; EL=np.load(f)
EL={s:EL[s] for s in V.S}; d={s:EL[s]-B[s] for s in V.S}
for n,P in (("enligne",EL),("enligne+match",{s:.67*EL[s]+.33*M[s] for s in V.S}),("enligne sur mix",{s:np.maximum(mix[s]+d[s],0) for s in V.S})):
    e=err(P)-e0; print(n,"J %+.4f (%d/6)  J+1..4 %+.4f (%d/6)"%(e[:,0].mean(),(e[:,0]<0).sum(),e[:,1].mean(),(e[:,1]<0).sum()),e[:,0].round(3))
