import sys; sys.path[:0]=['/home/user/fantasy-league/recherche/labo_vague2_outils']
from ev3 import *
for s in V.S: c[s].update(np.load(V.D/f"lot4-{s}.npz"))
E={"M-"+n:(lambda d,n=n:.25*anc(d)+.25*G(d)+.5*d[n]) for n in ("n_app","n_app0")}
E.update({"K-"+n:(lambda d,n=n:.75*(.25*anc(d)+.25*G(d)+.5*d["n4tt"])+.25*d[n]) for n in ("noyau10","noyau20")})
E["K-seul10"]=lambda d:d["noyau10"]
if __name__=="__main__":
    for n,g in E.items(): V.montrer({s:g(c[s]) for s in V.S},n,contre="M-ref")
