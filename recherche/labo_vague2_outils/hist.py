"""la saison passée match par match : fin de saison du joueur, retrouvée par son code"""
import sys; sys.path[:0]=['/home/user/fantasy-league','/home/user/fantasy-league/recherche/labo_vague2_outils']
from lot2 import *
from recherche import guichet
HN=("fs_titu5","fs_titu15","fs_min_entree","fs_pts90","fs_xg90","fs_xa90","fs_bps90","fs_menace90","fs_creation90","fs_sans_jouer","fs_prix_ecart","fs_part","fs_meme_club")
def fin_saison(t):
    s=guichet.charger(t); gs=s.gws; T=len(gs); o={}
    par={}
    for k,g in enumerate(gs):
        for i,l in s.lignes[g].items(): par.setdefault(i,[]).append((T-1-k,l))
    tot=sum(l["selection"] for l in s.lignes[gs[-1]].values())/15
    for i,L in par.items():
        a=np.array([x[0] for x in L],float); g=lambda c:np.array([x[1][c] for x in L],float); mn,n=g("minutes"),g("matchs")
        ti=np.where([x[1]["a_xg"] and x[1]["xg"]>=0 and (t!="2022-23" or gs[T-1-x[0]]>16) for x in L],g("titulaire"),np.minimum(n,mn//60)); w=.93**a; m=(w*mn).sum()+120
        r=lambda c:90*(w*g(c)).sum()/m
        d5,d15=a<5,a<15; j=np.flatnonzero(mn>0); u=L[-1][1]
        o[s.codes[i]]=(ti[d5].sum()/max(n[d5].sum(),1),ti[d15].sum()/max(n[d15].sum(),1),(mn[d15].sum()+30)/max((mn[d15]>0).sum()+1,1),r("points"),r("xg"),r("xa"),r("bps"),r("menace"),r("creation"),float(a[j].min()) if len(j) else 38.,u["prix"],u["selection"]/tot,s.clubs[u["club"]])
    return o
def lignes(t,interdite):
    """tableau (K de t) des signaux, ou vide si la saison d'avant est interdite"""
    K=V.reponses(t); av=f"{int(t[:4])-1}-{int(t[2:4]):02d}"; H=np.full((len(K),len(HN)),np.nan,np.float32)
    if av not in V.S or av==interdite: return H
    f=fin_saison(av); s=guichet.charger(t)
    memo={}
    for r,(i,c,p) in enumerate(zip(K[:,2].astype(int),K[:,7].astype(int),K[:,8])):
        if (i,c,p) not in memo:
            x=f.get(s.codes[i]); memo[i,c,p]=(np.nan,)*len(HN) if x is None else (*x[:10],p-x[10],x[11],float(x[12]==s.clubs[c]))
        H[r]=memo[i,c,p]
    return H
def job6(s):
    t=time.process_time(); m,X,y,z,s60,j,T,K,noms,F,L,E,fin=debut(s); o={}
    HA=np.concatenate([lignes(q,s)[np.load(V.D/f"tt-{q}.npz")["idx"]] for q in V.S if q!=s]); HT=lignes(s,None)
    # masquer une fois sur trois : le modèle apprend à s'en passer
    XF,TE=np.column_stack([X,HA]),np.column_stack([T,HT]); a=0
    for h,sc,g in FORMES: a=a+reseau(m,XF,[z if sc else y],TE,(g,),h)[0]*fin/9
    o["N_h"]=a
    U,B=np.column_stack([X[:,:-16],HA]),np.column_stack([T[:,:-16],HT]); o["S_h"]=np.mean([m.arbres(U,z,170,f,graine=g).predict(B) for f,g in ((24,6),(24,7),(10,8))],0)*fin
    np.savez_compressed(V.D/f"lot6-{s}.npz",**o); return s,round(float(np.isnan(HT[:,0]).mean()),2),time.process_time()-t
if __name__=="__main__":
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job6,V.S): print(r,flush=True)
    c={s:{**np.load(V.D/f"compv-{s}.npz"),**np.load(V.D/f"lot6-{s}.npz")} for s in V.S}; b=np.load(V.D/"pred-base_v.npz")
    N=lambda d:np.mean([d[f"n{j}"] for j in range(9)],0); G=lambda d:np.mean([d[f"s{g}"] for g in (6,7,8)],0)
    P={s:b[s]+.5*(d["N_h"]-N(d))+.25*(d["S_h"]-G(d)) for s,d in c.items()}
    for a,z in ((1,1),(2,4),(5,9),(10,38)):
        o=[]
        for s in V.S:
            K=V.reponses(s); k=(K[:,0]>=a)&(K[:,0]<=z)&(b[s]>2); o.append(np.mean((P[s][k]-K[k,3])**2)-np.mean((b[s][k]-K[k,3])**2))
        print("écart d'erreur J",a,z,np.round(o,3),flush=True)
    V.montrer(P,"J-hist",contre="J-base_v"); b0=np.load(V.D/"pred-base.npz"); V.montrer({s:b0[s] for s in V.S},"J-base",contre="J-base_v")
