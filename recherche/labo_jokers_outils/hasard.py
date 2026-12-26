import collections,numpy as np
from recherche.labo_jokers import *
from recherche.calendrier_cache import calendriers
N=collections.Counter();D=collections.defaultdict(collections.Counter);dep=collections.Counter()
for s in guichet.JOUABLES:
    S=guichet.charger(s);cal,_=calendriers(S);vrai={(m.domicile,m.exterieur):m.gw for m in S.matchs}
    for t in S.gws:
        vus={m:g for g,ms in cal[t].items() for m in ms}
        for m,g in vrai.items():
            if g<t: continue
            per=('t<20' if t<20 else 't<26' if t<26 else 't<31' if t<31 else 't31+')
            if m not in vus: N[per]+=1; D[per][min(g-t,10)]+=1
            else:
                dep[per,'vu']+=1
                if vus[m]!=g and vus[m]<=t+4: dep[per,'déplacé <5']+=1
for p in N: print(p,N[p],{h:round(D[p][h]/N[p],3) for h in range(11)})
print(dep)
