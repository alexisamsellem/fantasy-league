import sys; sys.path[:0]=['/home/user/fantasy-league','/home/user/fantasy-league/recherche/labo_vague2_outils']
from recherche import labo_vague2 as V
import numpy as np
P=np.load(V.D/"pred-T-reseaux.npz"); C=V.C; R=np.load(V.D/"pred-recal.npz")
def niv(s,f):
    K=V.reponses(s); nm=K[:,C["matchs"]]; p=P[s]/nm; return f(p,K)*nm
prix=lambda K:np.log(K[:,C["prix"]]/np.array([1,47,47,62,68.])[K[:,C["poste"]].astype(int)])
E={"anti_recal":lambda s:2*P[s]-R[s],
   "etire_niveau":lambda s:niv(s,lambda p,K:p+.25*np.maximum(p-3,0)),
   "etire_prix":lambda s:niv(s,lambda p,K:p*(1+.12*prix(K))),
   "tasse_prix":lambda s:niv(s,lambda p,K:p*(1-.12*prix(K))),
   "etire_loin":lambda s:niv(s,lambda p,K:p*(1+.02*(2-K[:,1])))}
if __name__=="__main__":
    for n,f in E.items(): V.montrer({s:f(s) for s in V.S},n,contre="T-reseaux")
