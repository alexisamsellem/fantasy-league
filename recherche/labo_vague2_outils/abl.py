import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
c={s:np.load(V.D/f"comp-{s}.npz") for s in V.S}
if __name__=="__main__":
    N=lambda d,k=range(9):np.mean([d[f"n{j}"] for j in k],0)
    G=lambda d,k=(6,7,8):np.mean([d[f"s{j}"] for j in k],0)
    E={"nets":lambda d:N(d),"nets_a":lambda d:N(d,(0,2,4,6,8)),"nets_b":lambda d:N(d,(1,3,5,7)),
       "nets_lin":lambda d:.7*N(d)+.3*d["lin"],
       "nets_s":lambda d:.5*N(d)+.5*G(d),"nets_mor":lambda d:.6*N(d)+.4*d["mor"],
       "nets_mor_lin":lambda d:.5*N(d)+.25*d["mor"]+.25*d["lin"],
       "nets_mor_lin_s7":lambda d:.5*N(d)+.2*d["mor"]+.15*d["lin"]+.15*d["s7"],
       "lin":lambda d:d["lin"],"mor":lambda d:d["mor"],"arbres_s":lambda d:G(d)}
    for n,f in E.items(): V.montrer({s:f(c[s]) for s in V.S},"a-"+n)
