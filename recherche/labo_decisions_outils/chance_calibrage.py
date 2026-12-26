import numpy as np, pickle
from recherche import labo_decisions as L, guichet
R=[]
for si,n in enumerate(guichet.JOUABLES):
    s=L.saison(n,True); P=L.lire_previsions(n,1); Q=pickle.load(open(L.DOSSIER/f"p1-{n}-1.pkl","rb"))
    for gw in sorted(P):
        ids,gws,E,pr=P[gw]; M=L.moyenne(E)*pr; i2,g2,Z=Q[gw]; pos={i:k for k,i in enumerate(i2)}
        for h,g in enumerate(g2):
            l=s.lignes[g]
            for k,i in enumerate(ids):
                if M[k,h]>2: R.append((si,gw,g-gw,M[k,h],Z[pos[i],h],l[i]["points"] if i in l else 0,float(i in l and l[i]["minutes"]>0),s.postes[i],*E[:,k,h]))
R=np.array(R); np.save(L.DOSSIER/"biaisp.npy",R); s,gw,h,e,p,y,j,po=R[:,:8].T
print(len(R))
for lo,hi in ((0,.5),(.5,.7),(.7,.8),(.8,.9),(.9,.95),(.95,1)):
    k=(p>=lo)&(p<hi); print(lo,hi,k.sum(),"p %.2f joue %.2f"%(p[k].mean(),j[k].mean()),"ep %.2f reel %.2f"%(e[k].mean(),y[k].mean()))
for hh in (0,1,2,3,4):
    k=h==hh; c=np.array([np.linalg.lstsq(np.column_stack([np.ones((k&(s==q)).sum()),e[k&(s==q)],1-p[k&(s==q)]]),y[k&(s==q)],rcond=None)[0] for q in range(6)]); print(hh,np.round(c.mean(0),2),"±",np.round(c.std(0,ddof=1)/6**.5,2))
