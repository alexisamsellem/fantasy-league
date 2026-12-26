import sys; sys.path[:0]=['/home/user/fantasy-league','/home/user/fantasy-league/recherche/labo_vague2_outils']
from ev2 import *
for s in V.S: c[s].update(np.load(V.D/f"lot1-{s}.npz")); c[s].update({k:v for k,v in np.load(V.D/f"lot3-{s}.npz").items()}); c[s].update(np.load(V.D/f"lot4-{s}.npz")); c[s].update(B=np.load(V.D/"pred-base_v.npz")[s],T=np.load(V.D/"pred-T-reseaux.npz")[s],TC=np.load(V.D/"pred-T-complet.npz")[s],SV=np.load(V.D/"pred-service.npz")[s])
E={"B+serv15":lambda d:.85*d["B"]+.15*d["SV"],"B+serv33":lambda d:.67*d["B"]+.33*d["SV"],
   "B+TC":lambda d:.5*d["B"]+.5*d["TC"],
   "tout":lambda d:.3*d["B"]+.25*d["TC"]+.1*d["SV"]+.1*d["mt_somme"]+.1*d["n_app"]+.1*d["re_10"]+.05*d["noyau20"]}
if __name__=="__main__":
    for n,g in E.items(): V.montrer({s:g(c[s]) for s in V.S},"J-"+n,contre="J-base_v")
