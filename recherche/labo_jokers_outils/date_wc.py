"""Total PRÉVU des journées 1-19 (et 20-24) selon la date imposée du premier wildcard. Aucun point réel."""
import sys,numpy as np
from concurrent.futures import ProcessPoolExecutor
import recherche.labo_jokers_prevus as LP
from recherche.labo_jokers import *
from simulateur.partie import jouer
CH=sys.argv[1]
def un(x):
    nom,w=x; m=module(CH); s=saison(nom,True); P=previsions(nom,True)
    class Pre(m.Previsions):
        def __init__(self,saison):
            self.deja,self.reves={},{}; self.doubles=[m.doubles_cachees(x) for x in dates.SAISONS if x!=saison.nom]
        def _calculer(self,vue,gws):
            ids,g0,E=P[vue.gw]; return dict(zip(ids,E[:,[g0.index(g) for g in gws]]))
    m.Previsions=Pre; vrai=m.choisir_joker
    def force(ideales,onze,banc,t,disp,*r):
        if t<=19 and (0,'wildcard') in disp:
            if t==w or (t==w+1): 
                a,plan=vrai(ideales,onze,banc,t,disp-{(0,'wildcard')},*r)
                return 'wildcard',{**plan,**({a:a} if 0 else {})}
            a,plan=vrai(ideales,onze,banc,t,disp-{(0,'wildcard')},*r)
            return a,{**plan,w:'wildcard'}
        return vrai(ideales,onze,banc,t,disp,*r)
    m.choisir_joker=force
    out=[]
    for v in range(2):
        t1=t2=0
        for j in jouer(s,m.Politique(variation=v),[g for g in s.gws if g<=24]).journees:
            ids,_,E=P[j.gw]; e=dict(zip(ids,E[:,0])); x=np.array([e[i] for i in j.decision.equipe]); c=e[j.decision.capitaine]; jk=j.decision.joker
            y=x[:11].sum()+c*(1+(jk=='3xc'))+(1. if jk=='bboost' else .08)*x[11:].sum()-j.cout
            if j.gw<=19:t1+=y
            else:t2+=y
        out.append((t1,t2))
    return nom,w,np.mean(out,0)
if __name__=='__main__':
    W=(3,4,6,8,10,13,16,18)
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(un,[(s,w) for w in W for s in guichet.JOUABLES]))
    for w in W:
        a=np.array([r[2] for r in R if r[1]==w]); print('wildcard en J',w,'J1-19 %.0f  J20-24 %.0f  total %.0f'%(*a.mean(0),a.sum(1).mean()),a.sum(1).round(),flush=True)
