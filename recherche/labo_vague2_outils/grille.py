import sys; sys.path[:0]=['/home/user/fantasy-league/recherche/labo_vague2_outils']
from ev2 import *
if __name__=="__main__":
    for l in (0.,.2,.4,.6):
        for a in (0.,.2,.4):
            f=lambda d:l*d["lin"]+a*(.35*d["mor"]+.15*d["dir"]+.5*G(d))+(1-l-a)*d["N_tt"]
            V.montrer({s:f(c[s]) for s in V.S},f"g-{l}-{a}",contre="base_v",detail=())
