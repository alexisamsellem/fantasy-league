import sys; sys.path[:0]=['/home/user/fantasy-league/recherche/labo_vague2_outils']
from lot1 import *
FORMES=[((32,),True,g) for g in range(4)]+[((32,16),True,g) for g in (4,5,6)]+[((32,),False,g) for g in (7,8)]
def job2(s):
    t=time.process_time(); m,X,y,z,s60,j,T,K,noms,F,L,E,fin=debut(s); o={}
    XF,TE=np.column_stack([X,F]),np.column_stack([T,E]); nm=K[:,C["matchs"]]
    r=z-m.Lineaire(X,z).predict(X); zr=z-r+.3*r+.7*lisser(r,L,10)
    ry=y-m.Lineaire(X,y).predict(X); yr=y-ry+.3*ry+.7*lisser(ry,L,10)
    a=b=0
    for h,sc,g in FORMES:
        u,v=reseau(m,XF,[z,zr] if sc else [y,yr],TE,(g,),h); a=a+u*fin/9; b=b+v*fin/9
    o["N_tt"],o["N_ttre"]=a,b
    U,B=np.column_stack([X[:,:-16],F]),np.column_stack([T[:,:-16],E])
    o["S_tt"]=np.mean([m.arbres(U,z,170,f,graine=g).predict(B) for f,g in ((24,6),(24,7),(10,8))],0)*fin
    U,B=np.column_stack([X[:,:-24],F]),np.column_stack([T[:,:-24],E])
    M=m.Morceaux(U,y,z,s60,j); o["M_tt"]=M.predict(B)*nm; o["D_tt"]=m.arbres(U,z,200,graine=5).predict(B)*fin; o["Lb_tt"]=m.Lineaire(U,y).predict(B)*fin
    np.savez_compressed(V.D/f"lot2-{s}.npz",**o); return s,time.process_time()-t
if __name__=="__main__":
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job2,V.S): print(r,flush=True)
