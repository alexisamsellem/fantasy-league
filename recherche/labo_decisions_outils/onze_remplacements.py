"""Onze, banc et brassard choisis en comptant les remplacements : même effectif, points réels."""
import numpy as np, pickle, itertools, glob
from recherche import labo_decisions as L, guichet
from simulateur import regles
COMB=[c for c in itertools.combinations(range(13),10)]
def esperance(ep,p,xi,ordre):
    """xi : 10 indices de champ ; ordre : les 3 autres, premier remplaçant d'abord."""
    N=np.zeros(5); N[0]=1
    for i in xi:
        a=1-p[i]; N=np.append(N[:1]*(1-a),N[1:]*(1-a)+N[:-1]*a)
    N/=max(N.sum(),1e-9)
    tot=ep[list(xi)].sum(); K=np.array([1.0,0,0,0])
    for j in ordre:
        tot+=ep[j]*sum(N[n]*K[k] for n in range(5) for k in range(4) if n>k)
        K=np.append(K[:1]*(1-p[j]),K[1:]*(1-p[j])+K[:-1]*p[j])
    return tot
def choisir(eq,e,p,poste,banc=True,brassard=True):
    g=[i for i in eq if poste[i]==1]; f=sorted([i for i in eq if poste[i]!=1],key=lambda i:(-e[i],i))
    ep=np.array([e[i] for i in f]); q=np.array([p[i] for i in f]); po=[poste[i] for i in f]
    best=None
    base=None
    for c in COMB:
        n=[sum(po[i]==k for i in c) for k in (2,3,4)]
        if not (3<=n[0]<=5 and 2<=n[1]<=5 and 1<=n[2]<=3): continue
        s=ep[list(c)].sum()
        if base is None or s>base+1.5: base=max(base or 0,s)
        if s<base-2.0: continue
        r=[i for i in range(13) if i not in c]
        for o in (itertools.permutations(r) if banc else [r]):
            t=esperance(ep,q,c,o) if banc else s
            if best is None or t>best[0]+1e-9: best=(t,c,o)
    if e[g[0]]+(1-p[g[0]])*e[g[1]]*banc < e[g[1]]+(1-p[g[1]])*e[g[0]]*banc: g=g[::-1]
    onze=[g[0]]+[f[i] for i in best[1]]; reste=[g[1]]+[f[i] for i in best[2]]
    m=sorted(onze,key=lambda i:(-e[i],i))
    if brassard:
        cv=max(((e[a]+(1-p[a])*e[b],a,b) for a in m[:5] for b in m[:5] if a!=b))
        c,v=cv[1],cv[2]
    else: c,v=m[0],m[1]
    return onze+reste,c,v
if __name__=="__main__":
    import sys
    d=pickle.loads(L.chemin(L.REFERENCE,{}).read_bytes()); R={}
    for n in sys.argv[1].split(","):
        s=L.saison(n,True); P=L.lire_previsions(n,1); Q=pickle.load(open(L.DOSSIER/f"p1-{n}-1.pkl","rb"))
        for v,x in list(d["saisons"][n,1].items())[:int(sys.argv[2])]:
            for gw,(eq,cap,j) in zip(s.gws,x["equipes"]):
                ids,_,E,pr=P[gw]; e=dict(zip(ids,L.moyenne(E)[:,0]*pr[:,0])); i2,_,Z=Q[gw]; p=dict(zip(i2,np.clip(Z[:,0],.01,.995)))
                l=s.lignes[gw]; F={i:regles.Fiche(s.postes[i],l[i]["points"],l[i]["minutes"]+l[i]["cartons"]) if i in l else regles.Fiche(s.postes[i],0,0) for i in eq}
                j=None if j in("wildcard","freehit") else j
                for m,(a,b) in dict(base=(False,False),banc=(True,False),brassard=(False,True),tout=(True,True)).items():
                    o,c,w=choisir(eq,e,p,s.postes,a,b)
                    ch=o[1:11]; w2=[i for i in o[1:11]]+o[12:]; ep=np.array([e[i] for i in w2]); q=np.array([p[i] for i in w2])
                    R.setdefault((n,"E"+m),[]).append(esperance(ep,q,range(10),(10,11,12))+e[o[0]]+(1-p[o[0]])*e[o[11]]+e[c]+(1-p[c])*e[w])
                    R.setdefault((n,m),[]).append(regles.points_equipe(o,c,w,F,j))
        k=int(sys.argv[2]); print(n,{m:round((np.sum(R[n,m])-np.sum(R[n,"base"]))/k,1) for m in("banc","brassard","tout")},"attendu",{m:round((np.sum(R[n,"E"+m])-np.sum(R[n,"Ebase"]))/k,1) for m in("banc","brassard","tout")},flush=True)
