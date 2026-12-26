import sys; sys.path[:0]=['/home/user/fantasy-league/recherche/labo_vague2_outils']
from ev3 import *
for n,w in (("T",0),("+10",10),("+20",20),("+40",40),("gros seul",1e4)):
    o=[]
    for s in V.S:
        K=V.reponses(s); sc=V.sans_chance(s); h=K[:,1]==0; d=c[s]; T0=d["T"][h]; p=T0+w*d["gros"][h]; k=K[h]; z=np.array([sc.get((int(a),int(b)),0) for a,b in k[:,[0,2]]]); r=[]
        for g in np.unique(k[:,0]):
            q=np.flatnonzero(k[:,0]==g); q=q[np.argsort(-T0[q],kind="stable")[:10]]; q=q[np.argsort(-p[q],kind="stable")[:2]]; r.append((k[q[0],3],z[q[0]],k[q,3].mean(),z[q].mean(),k[q[0],3]>=10))
        o.append(np.mean(r,0))
    o=np.array(o); print(n,"parmi les 10 premiers :",o.mean(0).round(3),o[:,1].round(2))
