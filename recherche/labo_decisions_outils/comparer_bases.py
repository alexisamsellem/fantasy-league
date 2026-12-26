"""Compare deux bases de prévision avec les mêmes décisions, parties appariées ; note « auto » selon les prévisions corrigées."""
import pickle,sys,numpy as np
from recherche import labo_decisions as L, guichet
L.CHAMPION=L.DOSSIER/"b17s.py"
def lire(f):
    d=pickle.load(open(f,"rb"))
    for x in d["saisons"].values():
        for p in x.values(): p.pop("auto",None)
    return d
a,b=lire(sys.argv[1]),lire(sys.argv[2])
for v in (1,0):
    for q in ("points","auto"):
        x,y=L.tableau(a,v,q),L.tableau(b,v,q); k=min(x.shape[1],y.shape[1]); e=(x[:,:k]-y[:,:k]).mean(1)
        print("caché" if v else "normal",q,k,"%+.1f ± %.1f"%(e.mean(),e.std(ddof=1)/6**.5),e.round(),"total %.0f"%x.mean())
