import sys; sys.path[:0]=['/home/user/fantasy-league/recherche/labo_vague2_outils']
from ev2 import *
for s in V.S: c[s].update(np.load(V.D/f"lot3-{s}.npz")); c[s]["T"]=np.load(V.D/"pred-T-reseaux.npz")[s]; c[s]["n4tt"]=np.load(V.D/f"lot1-{s}.npz")["n_tt"]
def anc(d): return np.average([d["mor"],d["dir"],d["lin"]],0,(2,1,3))
E={"M-ref":lambda d:.25*anc(d)+.25*G(d)+.5*d["n4tt"]}
for n in ("mt_z","mt_somme","groupe"): E["M-"+n]=lambda d,n=n:.25*anc(d)+.25*G(d)+.5*d[n]
if __name__=="__main__":
    # capitaine : trois premiers et premier du jour
    for n,f in {"T":lambda d:d["T"],"elite":lambda d:d["elite"],"T+elite":lambda d:d["T"]+d["elite"],"gros":lambda d:d["gros"],"T+5gros":lambda d:d["T"]+5*d["gros"],"T+10gros":lambda d:d["T"]+10*d["gros"],"T+20gros":lambda d:d["T"]+20*d["gros"]}.items():
        o=[]
        for s in V.S:
            K=V.reponses(s); sc=V.sans_chance(s); h=K[:,1]==0; p=f(c[s])[h]; k=K[h]; z=np.array([sc.get((int(a),int(b)),0) for a,b in k[:,[0,2]]]); r=[]
            for g in np.unique(k[:,0]):
                q=np.flatnonzero(k[:,0]==g); q=q[np.argsort(-p[q],kind="stable")[:3]]; r.append((k[q[0],3],z[q[0]],k[q,3].mean(),z[q].mean()))
            o.append(np.mean(r,0))
        o=np.array(o); print(f"cap {n:9s} 1er réel {o[:,0].mean():.2f} 1er lissé {o[:,1].mean():.2f} 3 réels {o[:,2].mean():.2f} 3 lissés {o[:,3].mean():.2f}",o[:,3].round(2),flush=True)
    for n,g in E.items():
        V.montrer({s:g(c[s]) for s in V.S},n,contre="base_v" if n=="M-ref" else "M-ref")
