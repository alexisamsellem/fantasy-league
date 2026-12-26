import json,glob,numpy as np,types,sys
from recherche import labo_decisions as L, guichet, juge
L.CHAMPION=L.DOSSIER/(sys.argv[1]+".py")
noms={juge.sha(f):f.split("/")[-1][:40] for f in glob.glob("recherche/essais/*.py")+glob.glob("recherche/references/*.py")}
J={}
R={}
for f in glob.glob("data/recherche/juge/resultats/*.json"):
    r=json.load(open(f))
    if r["parties"]!=12: continue
    R[noms.get(r["essai"],r["essai"][:8]),r["voile"]]=r
for (n,v),r in R.items():
    out=[]
    for s in guichet.JOUABLES:
        try:
            if (s,v) not in J:
                J[s,v]={gw:dict(zip(ids,E.mean(0)[:,0]*pr[:,0])) for gw,(ids,_,E,pr) in L.lire_previsions(s,int(v)).items()}
        except FileNotFoundError: continue
        a=[]
        for k,p in r["decisions"][s].items():
            a.append(sum(L.attendu(types.SimpleNamespace(**d),J[s,v][d["gw"]]) for d in p))
        out.append((np.mean(a)-np.mean(r["saisons"][s]["couts"]),np.mean([sum(x) for x in r["saisons"][s]["points"]]),np.mean(r["saisons"][s]["couts"])))
    r["res"]=np.array(out)
for v in (False,True):
    b=next(r for (n,w),r in R.items() if w==v and n.startswith(sys.argv[2]))["res"]
    print("voile",v,"base attendu %.0f reel %.0f"%tuple(b[:,:2].mean(0)))
    for (n,w),r in sorted(R.items()):
        if w!=v: continue
        d=r["res"]-b; print("  %-42s attendu %+5.0f (%s) reel %+5.0f"%(n,d[:,0].mean()," ".join("%+.0f"%x for x in d[:,0]),d[:,1].mean()))
