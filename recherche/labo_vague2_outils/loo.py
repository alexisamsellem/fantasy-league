import sys; sys.path[:0]=['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
l=[(a,b) for a in (0.,.2,.4,.6) for b in (0.,.2,.4)]; b0=V.relire("base_v")
M=np.array([[np.mean(list(V.relire(f"g-{a}-{b}")["tenue_sc"][s].values()))-np.mean(list(b0["tenue_sc"][s].values())) for s in V.S] for a,b in l])
g=np.array(l); X=np.column_stack([np.ones(len(g)),g,g**2,g[:,0]*g[:,1]])
fin=[(a,b) for a in np.arange(0,.61,.05) for b in np.arange(0,.41,.05)]; f=np.array(fin); XF=np.column_stack([np.ones(len(f)),f,f**2,f[:,0]*f[:,1]])
for k,s in enumerate((*V.S,None)):
    y=M.mean(1) if s is None else np.delete(M,k,1).mean(1); w=np.linalg.lstsq(X,y,rcond=None)[0]; p=XF@w; o=p.argmax(); print(s,f[o].round(2),p[o].round(3), "" if s is None else (XF[o]@np.linalg.lstsq(X,M[:,k],rcond=None)[0]).round(3))
