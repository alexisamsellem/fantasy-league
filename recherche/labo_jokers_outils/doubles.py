import numpy as np
from recherche.labo_jokers import *
rows=[]
for k,s in enumerate(guichet.JOUABLES):
    S=saison(s,False);P=previsions(s,False)
    for t in S.gws:
        vue=S.vue(t);ids,gws,E=P[t]
        nb=np.array([vue.nombre_matchs(i,t) for i in ids]); y=np.array([S.lignes[t].get(i,{'points':0})['points'] for i in ids]); mn=np.array([S.lignes[t].get(i,{'minutes':0})['minutes'] for i in ids])
        pm=E[:,0]/np.maximum(nb,1); po=np.array([vue.poste[i] for i in ids]); px=np.array([vue.prix[i] for i in ids])
        # joueurs qu'on pourrait acheter : 60 meilleurs par match parmi ceux qui jouent
        for q in np.argsort(-pm*(nb>0))[:80]: rows.append((k,t,nb[q],pm[q],E[q,0],y[q],mn[q],po[q],px[q]))
R=np.array(rows,float)
for n in(1,2):
    m=(R[:,2]==n)&(R[:,1]>=(1)); m2=m&(R[:,1]>=20)
    for nom,q in(('toute',m),('J20+',m2)):
        print('matchs',n,nom,q.sum(),'prévu %.2f réel %.2f rapport %.3f minutes/match %.0f'%(R[q,4].mean(),R[q,5].mean(),R[q,5].mean()/R[q,4].mean(),(R[q,6]/n).mean()))
    for lo,hi in((0,3),(3,4),(4,5),(5,9)):
        q=m2&(R[:,3]>=lo)&(R[:,3]<hi); print('    par match',lo,hi,q.sum(),'prévu %.2f réel %.2f %.2f'%(R[q,4].mean(),R[q,5].mean(),R[q,5].mean()/R[q,4].mean()))
for k in range(6):
    q=(R[:,0]==k)&(R[:,2]==2); u=(R[:,0]==k)&(R[:,2]==1)&(R[:,1]>=20); print(guichet.JOUABLES[k],'double %.2f (%d)  simple %.2f'%(R[q,5].sum()/R[q,4].sum(),q.sum(),R[u,5].sum()/R[u,4].sum()))
