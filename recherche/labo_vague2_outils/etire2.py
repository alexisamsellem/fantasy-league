import sys; sys.path[:0]=['/home/user/fantasy-league','/home/user/fantasy-league/recherche/labo_vague2_outils']
from etire import *
B=np.load(V.D/"pred-base_v.npz")
E={f"etire_{a}":(lambda s,a=a:niv(s,lambda p,K:p+a*np.maximum(p-3,0))) for a in (.12,.5,1.)}
E["etire_carre"]=lambda s:niv(s,lambda p,K:p+.06*np.maximum(p-2,0)**2)
if __name__=="__main__":
    for n,f in E.items(): V.montrer({s:f(s) for s in V.S},n,contre="T-reseaux")
