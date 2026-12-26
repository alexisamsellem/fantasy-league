"""Points PRÉVUS des J20-38 selon le plan imposé (calendrier normal). Que ressemble le meilleur plan ?"""
import sys,pickle,numpy as np
from concurrent.futures import ProcessPoolExecutor
from recherche.labo_jokers import *
from simulateur import regles
from simulateur.partie import appliquer,jouer
V=pickle.load(open(DOSSIER/'valeurs.pkl','rb'))
def un(nom):
    m=module('data/recherche/joker-1.py'); s=saison(nom,False); P=previsions(nom,False)
    class Pre(m.Previsions):
        def __init__(self,saison): self.deja={}
        def _calculer(self,vue,gws):
            ids,g0,E=P[vue.gw]; return dict(zip(ids,E[:,[g0.index(g) for g in gws]]))
    m.Previsions=Pre
    fixe=[None]; vrai=m.plan_jokers
    m.plan_jokers=lambda cal,t,disp: vrai(cal,t,disp) if fixe[0] is None else {g:j for g,j in fixe[0].items() if g>=t}
    vues={g:s.vue(g) for g in s.gws}
    class S2:
        nom=s.nom; postes=s.postes; lignes=s.lignes; gws=s.gws
        def vue(self,g): return vues[g]
    S=S2(); r=np.random.default_rng(int(nom[:4])); val=V[nom,False][20]
    etats={}
    for v in (0,1):
        p=jouer(S,m.Politique(variation=v)); etats[v]=p.etats[20]; base={j.gw:j.decision.joker for j in p.journees if j.decision.joker and j.gw>19}
    top=lambda k,n:sorted(val,key=lambda g:-k(val[g]))[:n]
    B=top(lambda x:x[2]-x[1],4);C=top(lambda x:x[0],4);F=top(lambda x:x[1],5)+[g for g in val if len({c for z in vues[20].calendrier[g] for c in z})<=16]
    plans=[base]
    while len(plans)<34:
        b,c,f=r.choice(B),r.choice(C),r.choice(F); w=b-1 if r.random()<.6 else r.integers(20,37)
        if len({b,c,f,w})==4 and w>=20: plans.append({int(w):'wildcard',int(b):'bboost',int(c):'3xc',int(f):'freehit'})
    out=[]
    for pl in plans:
        fixe[0]=pl; t=0
        for v in (0,1):
            e=etats[v]; pol=m.Politique(variation=v); pol.commencer(S)
            for g in range(20,39):
                d=pol.decider(vues[g],e); e,cout,_=appliquer(e,d,vues[g])
                ids,_,E=P[g]; q=dict(zip(ids,E[:,0])); x=np.array([q[i] for i in d.equipe]); c=q[d.capitaine]
                t+=x[:11].sum()+c*(1+(d.joker=='3xc'))+(1. if d.joker=='bboost' else .08)*x[11:].sum()-cout
        out.append((t/2,' '.join(f'{j[:2]}{g}' for g,j in sorted(pl.items()))))
    return nom,out
if __name__=='__main__':
    with ProcessPoolExecutor(2) as ex:
        for nom,o in ex.map(un,guichet.JOUABLES):
            print(nom,'plan du champion',round(o[0][0]),o[0][1],'| moyenne au hasard',round(np.mean([x for x,_ in o[1:]])),flush=True)
            for x,p in sorted(o[1:],reverse=True)[:6]: print('    ',round(x),p,flush=True)
            print('     pire',min(o[1:]))
