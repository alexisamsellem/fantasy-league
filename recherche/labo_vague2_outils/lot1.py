"""lot 1 : réanalyse de la cible, signaux de titulaire, classement"""
import sys,time,warnings; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np, lightgbm as lgb
from sklearn.neural_network import MLPRegressor
from concurrent.futures import ProcessPoolExecutor
warnings.simplefilter("ignore"); C=V.C
def cles(s):
    """(saison, journée, h, joueur, poste, prix) des lignes d'entraînement, tt compris"""
    F,L=[],[]
    for k,t in enumerate(V.S):
        if t==s: continue
        d=np.load(V.D/f"tt-{t}.npz"); K=V.reponses(t)[d["idx"]]; F.append(d["train"]); L.append(np.column_stack([np.full(len(K),k),K]))
    return np.concatenate(F),np.concatenate(L)
def lisser(r,L,portee,oubli=1.0):
    """moyenne des restes du même joueur sur les matchs gw..gw+portee, chaque match une fois"""
    s,gw,i,g=L[:,0].astype(int),L[:,1].astype(int),L[:,3].astype(int),(L[:,1]+L[:,2]).astype(int)
    R=np.zeros((6,48+portee,900));N=np.zeros_like(R); np.add.at(R,(s,g,i),r);np.add.at(N,(s,g,i),1); M=np.divide(R,N,out=np.zeros_like(R),where=N>0); P=(N>0)*1.
    A=sum(oubli**k*np.roll(M,-k,1) for k in range(portee)); B=sum(oubli**k*np.roll(P,-k,1) for k in range(portee))
    return (A/np.maximum(B,1e-9))[s,gw,i]
def reseau(m,X,ys,T,graines,h=(32,),n=200000,w=None,it=6):
    N=m.Neurones.__new__(m.Neurones); N.trou=np.nan_to_num(np.nanmean(X,0,dtype=float)); Q=np.where(np.isnan(X),N.trou,X); N.m,N.e=Q.mean(0,dtype=float),Q.std(0,dtype=float)+1e-9; del Q
    Z=N._reduire(T); out=[0]*len(ys)
    for g in graines:
        r=np.random.default_rng(g); k=r.permutation(len(X))[:n] if w is None else r.choice(len(X),n,p=w/w.sum()); A=N._reduire(X[k])
        for j,y in enumerate(ys): out[j]=out[j]+MLPRegressor(hidden_layer_sizes=h,alpha=3.,batch_size=512,learning_rate_init=5e-4,max_iter=it,random_state=g).fit(A,y[k]).predict(Z)/len(graines)
    return out
def debut(s):
    m=V.L._module(V.BASE); (X,y,z,s60,j),T,K,noms=V.monde(s,m); F,L=cles(s); E=np.load(V.D/f"tt-{s}.npz")["test"]
    pr=T[:,noms.index("presence")]; fin=np.where(np.isnan(pr),1,pr)*K[:,C["matchs"]]
    return m,X,y,z,s60,j,T,K,noms,F,L,E,fin
def job(s):
    t=time.process_time(); m,X,y,z,s60,j,T,K,noms,F,L,E,fin=debut(s); o={}
    XF,TE=np.column_stack([X,F]),np.column_stack([T,E]); b=noms.index
    U,B=X[:,:-24],T[:,:-24]
    for n,A,Q,cib in (("lin_y",X,T,y),("lin_z",X,T,z),("lin_tt",XF,TE,y),("lin_ttb",np.column_stack([U,F]),np.column_stack([B,E]),y)): o[n]=m.Lineaire(A,cib).predict(Q)*fin
    r=z-m.Lineaire(X,z).predict(X); base=z-r
    c1=[base+a*r+(1-a)*lisser(r,L,p) for a,p in ((.5,5),(.3,10),(0,10))]
    for n,v in zip(("re_5","re_10","re_10p"),reseau(m,X,c1,T,range(4))): o[n]=v*fin
    o["n_tt"]=reseau(m,XF,[z],TE,range(4))[0]*fin
    for n,cc in (("ga_z",z),("ga_re",c1[1])): o[n]=m.arbres(X[:,:-16],cc,250,24,graine=6).predict(T[:,:-16])*fin
    # classement par poste et jour
    gr=(L[:,0]*1e6+L[:,1]*1e4+L[:,2]*1e3+L[:,1+C["poste"]]).astype(int); u=np.unique(gr); u=np.random.default_rng(0).permutation(u)[:int(.35*len(u))]
    k=np.flatnonzero(np.isin(gr,u)); k=k[np.argsort(gr[k],kind="stable")]; _,nb=np.unique(gr[k],return_counts=True)
    lab=np.clip(np.round(z[k]),0,15).astype(int)
    q=lgb.train(dict(objective="lambdarank",lambdarank_truncation_level=15,label_gain=list(np.arange(16)*1.),learning_rate=.05,num_leaves=24,min_child_samples=100,reg_lambda=10,feature_fraction=.4,max_bin=127,seed=0,deterministic=True,force_col_wise=True,num_threads=1,verbose=-1),lgb.Dataset(X[k][:,:-16],lab,group=nb),250)
    o["rang"]=q.predict(T[:,:-16])
    np.savez_compressed(V.D/f"lot1-{s}.npz",**o); return s,time.process_time()-t
if __name__=="__main__":
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job,V.S): print(r,flush=True)
