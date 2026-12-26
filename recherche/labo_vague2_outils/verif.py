"""l'essai redonne-t-il la prévision du labo ?"""
import sys,tempfile,time; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_previsions as L, labo_vague2 as V
import numpy as np
s=sys.argv[3] if len(sys.argv)>3 else "2022-23"; t=time.process_time()
with tempfile.TemporaryDirectory() as d: _,T=L.prevoir((sys.argv[1],s,(),d))
P=np.load(V.D/f"pred-{sys.argv[2]}.npz")[s]; K=V.reponses(s)
a=T[np.lexsort((T[:,2],T[:,1],T[:,0]))][:,3]; b=P[np.lexsort((K[:,2],K[:,1],K[:,0]))]
print("écart max",abs(a-b).max(),"moyen",abs(a-b).mean(),"cpu",time.process_time()-t)
