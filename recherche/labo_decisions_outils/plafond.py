"""Mesure seulement (regarde l'avenir) : que vaudrait un plan qui connaîtrait déjà les prévisions futures ?"""
import numpy as np
from recherche import labo_decisions as L, guichet
from concurrent.futures import ProcessPoolExecutor
class Triche(L.Gardees):
    def __call__(self, vue, gws):
        out=super().__call__(vue,gws); 
        if not hasattr(self,"jour"): self.jour={gw:dict(zip(ids,E.mean(0)[:,0]*pr[:,0])) for gw,(ids,_,E,pr) in self.d.items()}
        return {i:np.array([v[0]]+[self.jour[g].get(i,0) if g in self.jour else x for g,x in zip(gws[1:],v[1:])]) for i,v in out.items()}
G=L.Gardees
def f(x):
    n,mode=x
    L.Gardees=Triche if mode=="triche" else G
    return n,mode,L.une_saison((str(L.DOSSIER/"pl2.py"),{"JOKERS_PREVUS":True,**({"SEUIL":0.0} if mode=="triche" else {})},n,0,[100,101]))
if __name__=="__main__":
    with ProcessPoolExecutor(1) as ex:
        r={}
        for n,m,o in ex.map(f,[(n,m) for n in guichet.JOUABLES for m in ("vrai","triche")]):
            r[n,m]=np.mean([sum(p["attendu"]) for p in o[2].values()]),np.mean([sum(p["points"]) for p in o[2].values()])
    print({n:np.round(np.subtract(r[n,"triche"],r[n,"vrai"])) for n in guichet.JOUABLES}, np.mean([np.subtract(r[n,"triche"],r[n,"vrai"]) for n in guichet.JOUABLES],0))
