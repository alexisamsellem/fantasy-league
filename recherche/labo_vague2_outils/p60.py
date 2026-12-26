"""P(60 min) : ancien contre dédié"""
import sys,time; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
from concurrent.futures import ProcessPoolExecutor
def job(s):
    m=V.L._module(V.BASE); (X,y,z,s60,j),T,K,noms=V.monde(s,m); t=time.process_time()
    tt={q:np.load(V.D/f"tt-{q}.npz") for q in V.S}; F=np.concatenate([tt[q]["train"] for q in V.S if q!=s]); E=tt[s]["test"]
    B,U=X[:,:-24],T[:,:-24]; o={"ancien":np.load(V.D/f"comp-{s}.npz")["p60"]}
    B2,U2=np.column_stack([B,F]),np.column_stack([U,E])
    o["dedie"]=np.mean([m.arbres(B2,s60,250,pas=.05,but="binary").predict(U2),m.arbres(B2,s60,350,12,.05,graine=1,but="binary").predict(U2)],0)
    from sklearn.neural_network import MLPClassifier
    import warnings; warnings.simplefilter("ignore")
    def nets(A,A2,n):
        N=m.Neurones.__new__(m.Neurones); N.trou=np.nan_to_num(np.nanmean(A,0,dtype=float)); Q=np.where(np.isnan(A),N.trou,A); N.m,N.e=Q.mean(0,dtype=float),Q.std(0,dtype=float)+1e-9; r=0
        for g in range(n):
            k=np.random.default_rng(g).permutation(len(A))[:200000]
            r=r+MLPClassifier((32,),alpha=3.,batch_size=512,learning_rate_init=5e-4,max_iter=6,random_state=g).fit(N._reduire(A[k]),s60[k]).predict_proba(N._reduire(A2))[:,1]
        return r/n
    o["nets"]=nets(X,T,3); o["nets_tt"]=nets(np.column_stack([X,F]),np.column_stack([T,E]),3)
    np.savez_compressed(V.D/f"p60-{s}.npz",**o); return s,time.process_time()-t
if __name__=="__main__":
    if len(sys.argv)<2:
        with ProcessPoolExecutor(2) as ex:
            for r in ex.map(job,V.S): print(r,flush=True)
    R={}
    for s in V.S:
        K=V.reponses(s); o=dict(np.load(V.D/f"p60-{s}.npz")); o["anc+nets"]=(o["ancien"]+o["nets"])/2; o["ded+nets_tt"]=(o["dedie"]+o["nets_tt"])/2
        b=np.load(V.D/"pred-base.npz")[s]; y=(K[:,4]>=60*K[:,V.C["matchs"]])*1.
        top=np.zeros(len(K),bool)
        for g in np.unique(K[:,0]):
            q=np.flatnonzero((K[:,0]==g)&(K[:,1]==0)); ids=set(K[q[np.argsort(-b[q])[:150]],2]); q=np.flatnonzero(K[:,0]==g); top[q[np.isin(K[q,2],list(ids))]]=True
        for n,p in o.items():
            for h in range(5):
                k=top&(K[:,1]==h); R.setdefault((n,h),[]).append(np.mean((p[k]-y[k])**2))
    for n in ("ancien","dedie","nets","nets_tt","anc+nets","ded+nets_tt"): print(f"{n:12s}",*[f"{np.mean(R[n,h]):.4f}" for h in range(5)],"| h2 par saison",np.round(np.array(R[n,2])-np.array(R["ancien",2]),4))
