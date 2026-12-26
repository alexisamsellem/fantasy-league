import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
C=V.C; P={n:np.load(V.D/f"pred-{n}.npz") for n in ("service","e12","base_v","base_def","T-reseaux")}
for s in ("2025-26","2024-25","2023-24"):
    K=V.reponses(s); sc=V.sans_chance(s); z=np.array([sc.get((int(g+h),int(i)),0) for g,h,i in K[:,:3]]); po=K[:,6]; pr=K[:,8]; nm=K[:,10]
    pool=np.mean([P[n][s] for n in ("service","e12","base_v")],0)>2.5
    print("==",s,"n",pool.sum())
    for n in P:
        p=P[n][s]; r=z-p; k=pool&(nm==1)
        print(f"  {n:10s} reste moyen par poste",[round(r[k&(po==q)].mean(),2) for q in (1,2,3,4)],"| 8M+",round(r[k&(pr>=80)].mean(),2),"| pente",round(np.polyfit(p[k],z[k],1)[0],2),"écart-type",round(p[k].std(),2),"| erreur",round(np.mean(r[k]**2),3)," corr intra-poste",[round(np.corrcoef(p[k&(po==q)],z[k&(po==q)])[0,1],3) for q in (1,2,3,4)])
    # 15 équipes : composition des 21 préférés sur 5 semaines
if __name__=="__main__":
    for n in ("e12","base_def"): V.montrer({s:P[n][s] for s in V.S},"J-"+n,contre="J-base_v")
    V.montrer(None,"J-T",contre="J-base_v")
