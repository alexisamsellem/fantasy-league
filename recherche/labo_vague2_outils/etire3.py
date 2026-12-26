import sys; sys.path[:0]=['/home/user/fantasy-league','/home/user/fantasy-league/recherche/labo_vague2_outils']
from etire2 import *
if __name__=="__main__":
    V.montrer({s:P[s] for s in V.S},"J-T",contre="base_v",detail=())
    for n in ("etire_0.5","etire_carre"): V.montrer({s:E[n](s) for s in V.S},"J-"+n,contre="J-T")
    V.montrer({s:np.load(V.D/"pred-base_v.npz")[s] for s in V.S},"J-base_v",contre="J-T")
