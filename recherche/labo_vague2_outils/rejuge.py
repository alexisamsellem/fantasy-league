import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
if __name__=="__main__":
    for n in sys.argv[1:]:
        z=np.load(V.D/f"pred-{n}.npz"); V.montrer({s:z[s] for s in V.S},"J-"+n,contre="J-base_v")
