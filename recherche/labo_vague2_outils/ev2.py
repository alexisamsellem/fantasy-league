import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
c={s:{**np.load(V.D/f"compv-{s}.npz"),**np.load(V.D/f"lot2-{s}.npz")} for s in V.S}
N=lambda d:np.mean([d[f"n{j}"] for j in range(9)],0); G=lambda d:np.mean([d[f"s{g}"] for g in (6,7,8)],0)
def mel(m,d_,l,s,n): return .25*np.average([m,d_,l],0,(2,1,3))+.25*s+.5*n
E={"T-complet":lambda d:mel(d["M_tt"],d["D_tt"],d["lin"],d["S_tt"],d["N_tt"]),
   "T-reseaux":lambda d:mel(d["mor"],d["dir"],d["lin"],G(d),d["N_tt"]),
   "T-complet_re":lambda d:mel(d["M_tt"],d["D_tt"],d["lin"],d["S_tt"],d["N_ttre"]),
   "T-complet_linb":lambda d:mel(d["M_tt"],d["D_tt"],d["Lb_tt"],d["S_tt"],d["N_tt"]),
   "P-lin4":lambda d:.4*d["lin"]+.4*d["N_tt"]+.1*d["M_tt"]+.1*d["S_tt"],
   "P-lin4re":lambda d:.4*d["lin"]+.4*d["N_ttre"]+.1*d["M_tt"]+.1*d["S_tt"],
   "P-lin6":lambda d:.6*d["lin"]+.3*d["N_tt"]+.1*d["M_tt"]}
if __name__=="__main__":
    for n,g in E.items():
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        V.montrer({s:g(c[s]) for s in V.S},n,contre="base_v")
