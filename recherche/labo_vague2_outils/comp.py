"""chaque composant de la base, à part"""
import sys,time; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
from concurrent.futures import ProcessPoolExecutor
def job(s):
    m=V.L._module(V.BASE); (X,y,z,s60,j),T,K,noms=V.monde(s,m); o={}; t=time.process_time()
    pr=T[:,noms.index("presence")]; pr=np.where(np.isnan(pr),1,pr); nm=K[:,V.C["matchs"]]
    N=m.Neurones(X,y,z); Z=N._reduire(T)
    for k,r in enumerate(N.reseaux): o[f"n{k}"]=r.predict(Z)*pr*nm
    for f,g in ((24,6),(24,7),(10,8)): o[f"s{g}"]=m.arbres(X[:,:-16],z,250,f,graine=g).predict(T[:,:-16])*pr*nm
    B,U=X[:,:-24],T[:,:-24]; M=m.Morceaux(B,y,z,s60,j); o["mor"]=M.predict(U)*nm
    o["p60"]=np.mean([a.predict(U) for a in M.p60],0); o["p1"]=M.p1.predict(U)
    o["dir"]=m.arbres(B,z,300,graine=5).predict(U)*pr*nm; o["lin"]=m.Lineaire(B,y).predict(U)*pr*nm
    np.savez_compressed(V.D/f"comp-{s}.npz",**o); return s,len(X),time.process_time()-t
if __name__=="__main__":
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job,V.S): print(r,flush=True)
    c={s:np.load(V.D/f"comp-{s}.npz") for s in V.S}
    P={s:np.average([np.average([d["mor"],d["dir"],d["lin"]],0,(2,1,3)),np.mean([d[f"s{g}"] for g in (6,7,8)],0),np.mean([d[f"n{k}"] for k in range(9)],0)],0,(1,1,2)) for s,d in c.items()}
    V.mesurer(P,"base"); 
    ref=V.L.mesurer(V.L.REFERENCE); np.save(V.D/"mes-service.npy",ref)
    V.montrer(P,"base","service")
