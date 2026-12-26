"""cible débruitée par apprentissage, analogues (noyau), cible entièrement sans chance"""
import sys; sys.path[:0]=['/home/user/fantasy-league/recherche/labo_vague2_outils']
from lot1 import *
from recherche import guichet
def stats_match(L):
    """xG, xA, menace, création, minutes, titulaire, arrêts, xg connus, par match, lignes d'entraînement"""
    o=np.zeros((len(L),8))
    for q in np.unique(L[:,0]):
        sa=guichet.charger(V.S[int(q)]); ok={g for g,j in sa.lignes.items() if any(l["a_xg"] for l in j.values()) and sum(l["xg"] for l in j.values())>0}
        memo={}
        for r in np.flatnonzero(L[:,0]==q):
            g,i=int(L[r,1]+L[r,2]),int(L[r,3])
            if (g,i) not in memo:
                l=sa.lignes[g][i]; n=l["matchs"]; a=g in ok; memo[g,i]=(l["xg"]/n if a else np.nan,l["xa"]/n if a else np.nan,l["menace"]/n,l["creation"]/n,l["minutes"]/n,l["cartons"]/n,l["arrets"]/n,a)
            o[r]=memo[g,i]
    return o
class Noyau:
    """ridge sur des cosinus au hasard : une moyenne des situations passées qui se ressemblent"""
    def __init__(s,Z,y,n=1500,portee=14.,l=30.,graine=0):
        r=np.random.default_rng(graine); s.W=r.standard_normal((Z.shape[1],n))/portee; s.b=r.uniform(0,2*np.pi,n); G=np.zeros((n,n));v=np.zeros(n); s.y=y.mean(); s.m=0
        for k in range(0,len(Z),20000): P=np.cos(Z[k:k+20000]@s.W+s.b); s.m=s.m+P.sum(0)
        s.m=s.m/len(Z)
        for k in range(0,len(Z),20000): P=np.cos(Z[k:k+20000]@s.W+s.b)-s.m; G+=P.T@P; v+=P.T@(y[k:k+20000]-s.y)
        s.w=np.linalg.solve(G+l*np.eye(n),v)
    def predict(s,Z): return np.concatenate([(np.cos(Z[k:k+20000]@s.W+s.b)-s.m)@s.w for k in range(0,len(Z),20000)])+s.y
def job4(s):
    t=time.process_time(); m,X,y,z,s60,j,T,K,noms,F,L,E,fin=debut(s); o={}
    XF,TE=np.column_stack([X,F]),np.column_stack([T,E]); po=L[:,1+C["poste"]]
    M=stats_match(L); ce=X[:,noms.index("sans_encaisser")]
    A=np.column_stack([po,ce,M]); u=m.arbres(A,y,200,31,.05,200,part=.5).predict(A); za=.3*z+.7*u
    o["n_app"],o["n_app0"]=[v*fin for v in reseau(m,XF,[za,u],TE,range(4))]
    N=m.Neurones.__new__(m.Neurones); N.trou=np.nan_to_num(np.nanmean(XF,0,dtype=float)); q=np.where(np.isnan(XF),N.trou,XF); N.m,N.e=q.mean(0,dtype=float),q.std(0,dtype=float)+1e-9; del q
    Z=N._reduire(TE)
    for por in (10.,20.):
        k=np.random.default_rng(int(por)).permutation(len(X))[:150000]; o[f"noyau{int(por)}"]=Noyau(N._reduire(XF[k]),z[k],portee=por).predict(Z)*fin
    np.savez_compressed(V.D/f"lot4-{s}.npz",**o); return s,np.corrcoef(u,z)[0,1],np.corrcoef(u,y)[0,1],time.process_time()-t
if __name__=="__main__":
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job4,V.S): print(r,flush=True)
