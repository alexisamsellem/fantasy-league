"""tables hors jeu de l'essai 12, de la base avec contribution défensive (2025-26 surtout)"""
import sys,time,tempfile,glob; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
def aligne(s,T):
    k=V.reponses(s); o=np.lexsort((k[:,2],k[:,1],k[:,0])); q=np.lexsort((T[:,2],T[:,1],T[:,0])); p=np.zeros(len(k)); p[o]=T[q][:,3]; return p
if __name__=="__main__":
    e12=glob.glob('recherche/essais/012*.py')[0]; o12,od={},{}
    with tempfile.TemporaryDirectory(dir=V.D) as d, tempfile.TemporaryDirectory(dir=V.D) as d2, ProcessPoolExecutor(2,get_context("spawn"),max_tasks_per_child=1) as ex:
        a=ex.submit(V.L.prevoir,('data/recherche/prev2-02.py',"2025-26",(),d2)); r=list(ex.map(V.L.prevoir,[(e12,s,(),d) for s in reversed(V.S)])); 
        def2=a.result()[1]
    for s,T in r: o12[s]=aligne(s,T)
    np.savez_compressed(V.D/"pred-e12.npz",**o12)
    b=np.load(V.D/"pred-base_v.npz"); od={s:b[s] for s in V.S}; od["2025-26"]=aligne("2025-26",def2); np.savez_compressed(V.D/"pred-base_def.npz",**od)
