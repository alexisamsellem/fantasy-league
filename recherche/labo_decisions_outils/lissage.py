import numpy as np, pandas as pd
D=pd.read_pickle("data/recherche/labo-decisions/lisse.pkl")
D["e"]=(D.r+D.a)/2; D["e0"]=(D.r0+D.a0)/2; D["d"]=(D.r-D.a).abs(); D["dl"]=D.r-D.a
for h in range(5):
    m=D[(D.h==h)&(D.p==1)&(D.p0==1)]
    for nom,cols in (("e+e0",["e","e0"]),("e+desaccord",["e","d"]),("r+a",["r","a"]),("r a r0 a0",["r","a","r0","a0"])):
        c=[np.linalg.lstsq(np.column_stack([np.ones(len(x)),x[cols]]),x.y,rcond=None)[0][1:] for _,x in m.groupby("s")]
        c=np.array(c); print(h,nom,np.round(c.mean(0),2),"±",np.round(c.std(0,ddof=1)/6**.5,2))
    g=m.groupby(["s","gw"])
    print("  top20:",[round(np.mean([x.y.values[np.argsort(-((1-w)*x.e+w*x.e0).values)[:20]].mean() for _,x in g]),3) for w in (0,.2,.3,.5)], "r-poids",[round(np.mean([x.y.values[np.argsort(-((1-w)*x.a+w*x.r).values)[:20]].mean() for _,x in g]),3) for w in (0.3,.5,.7,.85,1)])
