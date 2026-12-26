import numpy as np, pickle
from recherche import labo_decisions as L, guichet
R=[]
for si,n in enumerate(guichet.JOUABLES):
    s=L.saison(n,False); P=L.lire_previsions(n,0)
    for gw in range(1,39):
        if gw not in P: continue
        v=s.vue(gw); ids,gws,E,pr=P[gw]
        sel=np.array([v.selection[i] for i in ids],float); m=sel.sum()/15 or 1
        ach=np.array([v.achats.get(i,0) for i in ids],float); ve=np.array([v.ventes.get(i,0) for i in ids],float)
        prix=np.array([v.prix[i] for i in ids],float); po=np.array([v.poste[i] for i in ids])
        for h,g in enumerate(gws[:5]):
            nb=np.array([v.nombre_matchs(i,g) for i in ids])
            y=np.array([s.lignes[g][i]["points"] if i in s.lignes[g] else 0 for i in ids],float)
            ok=nb>0
            q=E[:,:,h]*pr[:,h]
            R.append(np.column_stack([np.full(len(ids),si),np.full(len(ids),gw),np.full(len(ids),h),po,prix,sel/m,ach/m,ve/m,q[0],q[1],y,nb])[ok])
R=np.concatenate(R); np.save("data/recherche/labo-decisions/panneau.npy",R); print(R.shape)
