"""prévoir d'un coup la somme des cinq journées ; noyau de foule en moins"""
import sys; sys.path[:0]=['/home/user/fantasy-league/recherche/labo_vague2_outils']
from lot1 import *
def etaler(X,noms,cles,poids):
    """une ligne par (joueur, journée de décision) : colonnes fixes + match de chaque journée"""
    var=[noms.index(c) for c in ("buts_pour","buts_contre","domicile","sans_encaisser","presence","nb_matchs")]
    u,pr,inv=np.unique(cles[:,0],return_index=True,return_inverse=True); W=np.zeros((len(u),5,len(var)),np.float32); W[inv,cles[:,1].astype(int)]=np.nan_to_num(X[:,var],nan=1.); return u,pr,inv,W.reshape(len(u),-1)
def job5(s):
    t=time.process_time(); m,X,y,z,s60,j,T,K,noms,F,L,E,fin=debut(s); o={}
    lin=m.Lineaire(X,z).predict(X); w=.85**np.arange(5)
    ca=np.column_stack([L[:,0]*1e6+L[:,1]*1e4+L[:,3],L[:,2]]); ct=np.column_stack([K[:,0]*1e4+K[:,2],K[:,1]])
    u,pr,inv,W=etaler(X,noms,ca,w); nm=X[:,noms.index("nb_matchs")]; h=L[:,2].astype(int)
    S=np.bincount(inv,w[h]*nm*z); N=np.bincount(inv,w[h]*nm); A=np.column_stack([X[pr],F[pr],W]); y5=S/np.maximum(N,.4)
    ut,pt,it,Wt=etaler(T,noms,ct,w); B=np.column_stack([T[pt],E[pt],Wt]); v=0; ok=np.flatnonzero(N>1)
    Nn=m.Neurones.__new__(m.Neurones); Nn.trou=np.nan_to_num(np.nanmean(A,0,dtype=float)); q=np.where(np.isnan(A),Nn.trou,A); Nn.m,Nn.e=q.mean(0,dtype=float),q.std(0,dtype=float)+1e-9
    Z=Nn._reduire(B); R=Nn._reduire(A[ok])
    for g in range(6): v=v+MLPRegressor(hidden_layer_sizes=(32,),alpha=3.,batch_size=256,learning_rate_init=5e-4,max_iter=12,random_state=g).fit(R,y5[ok],).predict(Z)/6
    # répartie sur les journées comme le fait la base, au total près
    b=np.load(V.D/"pred-T-reseaux.npz")[s]; ht=K[:,1].astype(int); nt=K[:,C["matchs"]]
    base=np.bincount(it,w[ht]*b); nn=np.bincount(it,w[ht]*nt); tot=v*nn
    pres=np.bincount(it,w[ht]*nt*(fin/nt))/nn; o["somme5"]=b*((tot*pres)/np.maximum(base,.3))[it]; o["fac"]=(tot*pres)[it]/nn[it]
    np.savez_compressed(V.D/f"lot5-{s}.npz",**o); return s,A.shape,time.process_time()-t
if __name__=="__main__":
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job5,V.S): print(r,flush=True)
    c={s:np.load(V.D/f"lot5-{s}.npz")["somme5"] for s in V.S}; b=np.load(V.D/"pred-T-reseaux.npz")
    V.montrer({s:.5*b[s]+.5*np.clip(c[s],0,15) for s in V.S},"somme5",contre="T-reseaux")
