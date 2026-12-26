"""Essai 25 contre champion 12 : juge et labo réunis."""
import json,glob,pickle,numpy as np
from recherche import labo_decisions as L, juge, guichet
from simulateur.classement import intervalle
R={}
for f in glob.glob("data/recherche/juge/resultats/*.json"):
    r=json.load(open(f))
    if r["parties"]==12: R[r["essai"],r["voile"]]=r
c=juge.sha(glob.glob("recherche/essais/012*")[0]); e=juge.sha(glob.glob("recherche/essais/025*")[0])
A=pickle.loads(L.chemin(L.REFERENCE,{}).read_bytes())
B=[pickle.load(open(f,"rb")) for f in glob.glob(str(L.DOSSIER/"parties-ch12/*.pkl"))]; B=next(b for b in B if b["nom"][0].startswith("ch12"))
for v in (0,1):
    J=[np.subtract(R[e,bool(v)]["saisons"][n]["points"],R[c,bool(v)]["saisons"][n]["points"]) for n in guichet.JOUABLES]
    N=[np.array([np.subtract(A["saisons"][n,v][k]["points"],B["saisons"][n,v][k]["points"]) for k in range(100,112)]) for n in guichet.JOUABLES]
    for nom,x in (("juge",J),("labo",N),("ensemble",[np.concatenate(z) for z in zip(J,N)])):
        m=[z.mean(0) for z in x]; lo,hi=intervalle(m)
        print("caché" if v else "normal",nom,"%+.2f (%+.2f ; %+.2f)"%(np.concatenate(m).mean(),lo,hi),"saison %+.0f"%np.mean([z.sum() for z in m]),[round(z.sum()) for z in m])
