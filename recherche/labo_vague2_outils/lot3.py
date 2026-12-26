"""réseaux à plusieurs tâches, cible rapportée au groupe, gros scores"""
import sys; sys.path[:0]=['/home/user/fantasy-league/recherche/labo_vague2_outils']
from lot1 import *
from recherche import guichet
from sklearn.neural_network import MLPClassifier
def morceaux_cible(L):
    """[présence, attaque sans chance, match sans but et reste, bonus] par match, lignes d'entraînement"""
    o=np.zeros((len(L),3)); but={1:6,2:6,3:5,4:4}
    for q in np.unique(L[:,0]):
        sa=guichet.charger(V.S[int(q)]); xgok={g for g,j in sa.lignes.items() if any(l["a_xg"] for l in j.values()) and sum(l["xg"] for l in j.values())>0}; memo={}
        for r in np.flatnonzero(L[:,0]==q):
            g,i=int(L[r,1]+L[r,2]),int(L[r,3])
            if (g,i) not in memo:
                l=sa.lignes[g][i]; n=l["matchs"]; p=sa.postes[i]
                xg,xa=(l["xg"],1.25*l["xa"]) if g in xgok else (.55*l["buts"]+.45*l["menace"]/110,.4*l["passes"]+.6*l["creation"]/105)
                att=but[p]*(.3*l["buts"]+.7*xg)+3*(.3*l["passes"]+.7*xa); pr=2 if l["minutes"]>=60*n else float(l["minutes"]>0)
                memo[g,i]=(pr,att/n,l["bonus"]/n)
            o[r]=memo[g,i]
    return o
def job3(s):
    t=time.process_time(); m,X,y,z,s60,j,T,K,noms,F,L,E,fin=debut(s); o={}
    XF,TE=np.column_stack([X,F]),np.column_stack([T,E]); Q=morceaux_cible(L); Y=np.column_stack([Q,z-Q.sum(1),z])
    e=Y.std(0); e[-1]=e[-1]/1.0
    N=m.Neurones.__new__(m.Neurones); N.trou=np.nan_to_num(np.nanmean(XF,0,dtype=float)); q=np.where(np.isnan(XF),N.trou,XF); N.m,N.e=q.mean(0,dtype=float),q.std(0,dtype=float)+1e-9; del q
    Z=N._reduire(TE); a=b=0
    def fit(k,Yk,h,g,al=3.): return MLPRegressor(hidden_layer_sizes=h,alpha=al,batch_size=512,learning_rate_init=5e-4,max_iter=6,random_state=g).fit(N._reduire(XF[k]),Yk)
    for g in range(4):
        k=np.random.default_rng(g).permutation(len(X))[:200000]; r=fit(k,Y[k]/e,(48,),g).predict(Z)*e; a=a+r[:,-1]*fin/4; b=b+r[:,:-1].sum(1)*fin/4
    o["mt_z"],o["mt_somme"]=a,b
    # cible rapportée à la moyenne de son groupe (même jour visé, même poste), parmi les bons
    lin=m.Lineaire(X,z).predict(X); gr=(L[:,0]*1e5+(L[:,1]+L[:,2])*10+L[:,1+C["poste"]]).astype(int); u,inv=np.unique(gr,return_inverse=True); res=z-lin
    mg=np.bincount(inv,res)/np.bincount(inv); o["groupe"]=reseau(m,XF,[z-mg[inv]],TE,range(4))[0]*fin
    # gros score du jour même
    h=np.flatnonzero((L[:,2]<=1)&(lin>2)); c1=0; f1=0
    for g in range(4):
        c1=c1+MLPClassifier((32,),alpha=3.,batch_size=512,learning_rate_init=5e-4,max_iter=12,random_state=g).fit(N._reduire(XF[h]),y[h]>=9).predict_proba(Z)[:,1]*fin/4
        f1=f1+MLPRegressor(hidden_layer_sizes=(32,),alpha=3.,batch_size=512,learning_rate_init=5e-4,max_iter=12,random_state=g).fit(N._reduire(XF[h]),z[h]).predict(Z)*fin/4
    o["gros"],o["elite"]=c1,f1
    np.savez_compressed(V.D/f"lot3-{s}.npz",**o); return s,len(h),time.process_time()-t
if __name__=="__main__":
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job3,V.S): print(r,flush=True)
