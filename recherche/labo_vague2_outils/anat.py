import sys,json,glob,hashlib; sys.path[:0]=['/home/user/fantasy-league']
from recherche import guichet
import numpy as np
from collections import Counter
s="2025-26"; S=guichet.charger(s); sha={}
for n in ("012","017","025","027","028"): sha[hashlib.sha256(open(glob.glob(f'recherche/essais/{n}*.py')[0],'rb').read()).hexdigest()]=n
R={}
for f in glob.glob('data/recherche/juge/resultats/*.json'):
    r=json.load(open(f))
    if r["essai"] in sha and not r["voile"] and r["parties"]==12: R[sha[r["essai"]]]=r
for n in sorted(R):
    r=R[n]; P=np.array(r["saisons"][s]["points"]); D=r["decisions"][s]; po=np.zeros(5);cap=0;de=0;J=Counter();tr=0;jp=Counter()
    for v,ds in D.items():
        for d in ds:
            L=S.lignes.get(d["gw"],{}); on=d["equipe"][:11]
            for i in on:
                l=L.get(i)
                if not l: continue
                po[S.postes[i]]+=l["points"]/12; a=l.get("defense",(0,0,0)); q=S.postes[i]; nn=l["matchs"]; de+=(2*nn*((a[0]+a[1]>=10*nn) if q==2 else (a[0]+a[1]+a[2]>=12*nn))/12 if q>1 else 0); J[S.noms[i]]+=1/12
            c=L.get(d["capitaine"]); cap+=c["points"]/12 if c else 0; tr+=len(d["entrants"])/12 if d["gw"]>1 else 0
            if d["joker"]: jp[(d["joker"],d["gw"])]+=1
    c=np.array(r["saisons"][s]["couts"]).sum()/12
    print(n,"total",P.sum(1).mean().round(),"par partie ±",P.sum(1).std().round(),"| gardien, déf, mil, att",po[1:].round(),"| capitaine",round(cap),"| pts déf.",round(de),"| transferts",round(tr,1),"coût",c,"| quarts",[int(P[:,a:a+10].sum(1).mean()) for a in (0,10,20,30)])
    print("    ",[(k,round(v,1)) for k,v in J.most_common(16)]); print("    ",sorted(jp.items(),key=lambda x:x[0][1])[:20])
