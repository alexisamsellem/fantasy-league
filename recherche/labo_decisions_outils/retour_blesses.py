"""Joueurs signalés : part de leur prévision ordinaire (sans l'annonce) qu'ils marquent vraiment, par statut et par semaine."""
import numpy as np, pickle
from recherche import labo_decisions as L, guichet
W=L.POIDS_17; R=[]
for si,n in enumerate(guichet.JOUABLES):
    s=L.saison(n,True); P=pickle.load(open(L.DOSSIER/f"brut-{n}-1.pkl","rb"))
    for gw in sorted(P):
        ids,gws,B,A=P[gw]; raw=np.tensordot(W[1:]/W[1:].sum(),B[1:],1); act=W[0]*B[0]+np.tensordot(W[1:],B[1:],1)*A
        for k in np.flatnonzero(A[:,0]<1) if A.size else []:
            for h,g in enumerate(gws):
                if raw[k,h]<=0: continue
                l=s.lignes[g].get(ids[k]); R.append((si,gw,h,A[k,0],A[k,h],raw[k,h],act[k,h],l["points"] if l else 0,s.vue(gw).prix[ids[k]] if False else 0))
R=np.array(R); np.save(L.DOSSIER/"retour.npy",R)
s,gw,h,p0,ph,raw,act,y,_=R.T
B=[("absent, sans date",(p0==0)&(ph==0)),("absent, retour prévu",(p0==0)&(ph>0)),("25 %",(p0>0)&(p0<.4)),("50 %",(p0>=.4)&(p0<.6)),("75 %",(p0>=.6)&(p0<1))]
for lim in (0,2.5):
  for nom,k in B:
    out=[]
    for q in range(5):
        m=k&(h==q)&(raw>lim)
        if m.sum()<40: continue
        r=[y[m&(s==z)].sum()/raw[m&(s==z)].sum() for z in range(6)]
        out.append("h%d n%d vrai %.2f utilisé %.2f [%.2f-%.2f]"%(q,m.sum(),y[m].sum()/raw[m].sum(),act[m].sum()/raw[m].sum(),min(r),max(r)))
    print(">%.1f"%lim,nom," | ".join(out))
