import numpy as np, sys
from recherche import labo_decisions as L, guichet
R=[]
for si,n in enumerate(guichet.JOUABLES):
    s=L.saison(n,False); P=L.lire_previsions(n,0); prev=None
    for gw in sorted(P):
        ids,gws,E,pr=P[gw]; v=s.vue(gw); F=E[0]*pr; T=min(5,F.shape[1])
        prix=np.array([v.prix[i] for i in ids],float); po=np.array([v.poste[i] for i in ids])
        sel=np.array([v.selection[i] for i in ids],float); part=sel/(sel.sum()/15)
        nb=np.array([[v.nombre_matchs(i,g) for g in gws[:T]] for i in ids],float)
        tot=F[:,:T].sum(1)/np.maximum(nb.sum(1),1)
        y=np.array([sum(s.lignes[g][i]["points"] if i in s.lignes[g] else 0 for g in gws[:T]) for i in ids],float)/np.maximum(nb.sum(1),1)
        old=np.array([prev.get(i,np.nan) if prev else np.nan for i in ids])
        # valeur attendue au prix : mediane des 30 voisins de prix du poste parmi ep>1.5
        base=np.zeros(len(ids))
        for p in (1,2,3,4):
            k=np.flatnonzero((po==p)&(tot>1.5))
            if len(k)<12: continue
            c=np.polyfit(prix[k],tot[k],1,w=np.sqrt(part[k]+.01)); base[po==p]=np.polyval(c,prix[po==p])
        ok=(tot>2)&(nb.sum(1)>=T-1)&(gw>1)
        R.append(np.column_stack([np.full(len(ids),si),np.full(len(ids),gw),po,prix,part,tot,base,old,y])[ok])
        prev=dict(zip(ids,tot))
R=np.concatenate(R); np.save("data/recherche/labo-decisions/maledic.npy",R)
s,gw,po,prix,part,e,b,old,y=R.T
def reg(cols,m):
    c=np.array([np.linalg.lstsq(np.column_stack([np.ones((m&(s==k)).sum())]+[c[m&(s==k)] for c in cols]),y[m&(s==k)],rcond=None)[0][1:] for k in range(6)])
    return np.round(c.mean(0),2),"±",np.round(c.std(0,ddof=1)/6**.5,2)
m=np.isfinite(old)
print(len(R),"tous: base, exces",reg([b,e-b],m)); print("+ saut",reg([b,e-b,e-old],m)); print("+ part",reg([b,e-b,np.log(part+.001)],m))
for lo in (0,.5,1): 
    k=m&(e-b>lo); print("exces >",lo,k.sum(),reg([b,e-b],k),"biais %.3f"%(y[k]-e[k]).mean())
for a,bb in ((2,10),(11,24),(25,37)): k=m&(gw>=a)&(gw<=bb); print(a,bb,reg([b,e-b,e-old],k))
for p in (1,2,3,4): k=m&(po==p); print("poste",p,reg([b,e-b],k))
