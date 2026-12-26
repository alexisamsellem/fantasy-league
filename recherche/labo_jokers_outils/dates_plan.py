"""Joue un essai hors juge (prévisions relues du disque) et montre QUAND les jokers partent, prévu seulement. Aucun score affiché."""
import sys,collections,pickle
from concurrent.futures import ProcessPoolExecutor
from recherche.labo_jokers import *
from simulateur.partie import jouer
def un(x):
    chemin,nom,voile,n=x
    m=module(chemin); s=saison(nom,voile); P=previsions(nom,voile)
    vrai=m.Previsions
    class Pre(vrai):
        def __init__(self,saison):
            self.deja,self.reves={},{}
            if hasattr(m,"doubles_cachees"): self.doubles=[m.doubles_cachees(x) for x in dates.SAISONS if x!=saison.nom]
        def _calculer(self,vue,gws):
            ids,g0,E=P[vue.gw]; k=[g0.index(g) for g in gws]
            return dict(zip(ids,E[:,k]))
    m.Previsions=Pre
    out=[]
    for v in range(n):
        p=jouer(s,m.Politique(variation=v)); out.append(p)
    return nom,voile,out
def lancer(chemin,n=2,modes=(False,True),proc=2):
    with ProcessPoolExecutor(proc) as ex:
        return list(ex.map(un,[(chemin,s,v,n) for v in modes for s in guichet.JOUABLES]))
if __name__=='__main__':
    import time;t=time.time()
    R=lancer(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 2)
    for nom,voile,ps in R:
        print(nom,'VOILE ' if voile else 'normal',[' '.join(f'{j.decision.joker[:2]}{j.gw}' for j in p.journees if j.decision.joker) for p in ps])
    print(round(time.time()-t),'s')
