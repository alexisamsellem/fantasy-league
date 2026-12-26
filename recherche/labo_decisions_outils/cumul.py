import json,glob,pickle,numpy as np
from recherche import labo_decisions as L, juge, guichet
from simulateur.classement import intervalle
R={}
for f in glob.glob("data/recherche/juge/resultats/*.json"):
    r=json.load(open(f))
    if r["parties"]==12: R[r["essai"],r["voile"]]=r
c=juge.sha(glob.glob("recherche/essais/012*")[0]); e=juge.sha(glob.glob("recherche/essais/021*")[0])
_,_,o,_=L.une_saison((str(L.CHAMPION),{},"2024-25",0,[0]))
print("labo = juge ?",sum(o[0]["points"]),sum(R[c,False]["saisons"]["2024-25"]["points"][0]))
_,_,o,_=L.une_saison((str(L.RACINE/"data/recherche/decision-03.py"),{},"2024-25",1,[0]))
print("labo = juge ?",sum(o[0]["points"]),sum(R[e,True]["saisons"]["2024-25"]["points"][0]))
b=pickle.loads(L.chemin(L.CHAMPION,{}).read_bytes()); d=pickle.loads(L.chemin(L.DOSSIER/"pl2.py",{"JOKERS_PREVUS":True}).read_bytes())
for v in (0,1):
    J=[np.array(R[e,bool(v)]["saisons"][n]["points"])-np.array(R[c,bool(v)]["saisons"][n]["points"]) for n in guichet.JOUABLES]
    N=[np.array([np.subtract(d["saisons"][n,v][k]["points"],b["saisons"][n,v][k]["points"]) for k in range(100,112)]) for n in guichet.JOUABLES]
    for nom,x in (("juge",J),("labo",N),("ensemble",[np.concatenate(z) for z in zip(J,N)])):
        m=[z.mean(0) for z in x]; lo,hi=intervalle(m); p=np.concatenate(m).mean()
        print("caché" if v else "normal",nom,"%+.2f (%+.2f ; %+.2f)"%(p,lo,hi),"saison %+.0f"%np.mean([z.sum() for z in m]),[round(z.sum()) for z in m])
