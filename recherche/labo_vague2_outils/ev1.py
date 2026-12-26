import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
c={s:{**np.load(V.D/f"comp-{s}.npz"),**np.load(V.D/f"lot1-{s}.npz")} for s in V.S}
n4=lambda d:np.mean([d[f"n{j}"] for j in range(4)],0)
def par_rang(s,score,b):
    """remet les valeurs de b dans l'ordre du score, par journée, horizon et poste"""
    K=V.reponses(s); o=b.copy(); g=(K[:,0]*1e3+K[:,1]*10+K[:,6]).astype(int); ordre=np.lexsort((score,g)); o2=np.lexsort((b,g)); o[ordre]=b[o2]; return o
E={"ref4":lambda d,s:.7*n4(d)+.3*d["lin"]}
for n in ("re_5","re_10","re_10p","n_tt"): E["L-"+n]=lambda d,s,n=n:.7*d[n]+.3*d["lin"]
for n in ("lin_y","lin_z","lin_tt"): E["N-"+n]=lambda d,s,n=n:.7*n4(d)+.3*d[n]
E["A-z"]=lambda d,s:.55*n4(d)+.25*d["lin"]+.2*d["ga_z"]
E["A-re"]=lambda d,s:.55*n4(d)+.25*d["lin"]+.2*d["ga_re"]
def f(d,s):
    b=E["ref4"](d,s); k=V._lire("te",s); X=np.concatenate(k[0]); pr=X[:,k[2].index("presence")]; pr=np.where(np.isnan(pr),1,pr); q=b/np.maximum(pr,.05)
    return .5*b+.5*par_rang(s,d["rang"]+0.*q,q)*pr
E["R-rang"]=f
if __name__=="__main__":
    for n,g in E.items():
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        V.montrer({s:g(c[s],s) for s in V.S},n,contre="ref4" if n!="ref4" else "base")
