import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
C=V.C; B=np.load(V.D/"pred-base.npz"); D={}
for s in V.S:
    K=V.reponses(s); b=B[s]; c=np.load(V.D/f"comp-{s}.npz"); p60,p1=c["p60"],c["p1"]; nm=K[:,C["matchs"]]
    q=np.clip((b/nm-1.3*(p1-p60))/np.maximum(p60,.25),0,12)     # points attendus s'il joue une heure
    sc=V.sans_chance(s); z=np.array([sc.get((int(g+h),int(i)),0) for g,h,i in K[:,:3]])/nm; y=K[:,3]/nm
    ok=K[:,4]>=60*nm
    # écart passé : prévision du jour même
    N=np.zeros((40,900));E=np.zeros((40,900));Y=np.zeros((40,900)); h0=(K[:,1]==0)&ok
    a=(K[h0,0].astype(int),K[h0,2].astype(int)); np.add.at(N,a,1); np.add.at(E,a,(z-q)[h0]); np.add.at(Y,a,(y-q)[h0])
    f=0.97
    def cum(M):
        o=np.zeros_like(M)
        for g in range(1,40): o[g]=f*(o[g-1]+M[g-1]) if g>0 else 0
        return o
    n,e,yy=cum(N),cum(E),cum(Y); a=(K[:,0].astype(int),K[:,2].astype(int))
    D[s]=dict(K=K,b=b,p60=p60,q=q,z=z,y=y,ok=ok,n=n[a],e=e[a],ey=yy[a],nm=nm)
def tr(K): return np.digitize(K[:,C["prix"]],[55,75,95])
if __name__=="__main__":
    for nom in ("e","ey"):
      for t in range(4):
        for k in (5,15,40):
            o=[]
            for s,d in D.items():
                m=(tr(d["K"])==t)&d["ok"]&(d["n"]>0)&(d["b"]>1.5)
                x=d[nom][m]/(d["n"][m]+k); r=(d["z"]-d["q"])[m]; x=x-0; o.append((np.sum(x*(r-r.mean()))/np.sum(x*(x-x.mean())),m.sum()))
            print(nom,"tranche",t,"k",k,"pente",np.round([a for a,_ in o],2),"moy",round(np.mean([a for a,_ in o]),2),"n",o[0][1])
