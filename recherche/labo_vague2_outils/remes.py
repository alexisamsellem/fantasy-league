import sys,time; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
if __name__=="__main__":
    t=time.time()
    R=V.L.tables(V.L.REFERENCE); P={}
    for s in V.S:
        k=V.reponses(s); r=R[s]; o=np.lexsort((k[:,2],k[:,1],k[:,0])); q=np.lexsort((r[:,2],r[:,1],r[:,0])); p=np.zeros(len(k)); p[o]=r[q][:,3]; P[s]=p
    V.mesurer(P,"service")
    rd=lambda n:{s:v for s,v in np.load(V.D/f"pred-{n}.npz").items()}
    V.mesurer(rd("base"),"base"); print(time.time()-t); V.montrer(None,"base","service")
    for n in sys.argv[1:]: V.montrer(rd(n),n)
    print(time.time()-t)
