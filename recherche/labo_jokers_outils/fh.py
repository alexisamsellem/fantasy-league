import pickle,numpy as np,collections
from recherche.labo_jokers import *
L=[l for k in(0,1) for l in pickle.load(open(DOSSIER/f'mesures-{k}.pkl','rb'))]
D={}
for s in guichet.JOUABLES:
    S=guichet.charger(s)
    for g in S.gws:
        c=collections.Counter(x for m in S.matchs if m.gw==g for x in m[1:3]); D[s,g]=(sum(v>1 for v in c.values()),20-len(c))
def g(f,nom):
    q=[l for l in L if f(*D[l['saison'],l['gw']])]
    par=collections.defaultdict(list)
    for l in q: par[l['saison'],l['gw']].append((l['fh_p'],l['fh_r'],l['tc_p'],l['tc_r'],l['bb_p'],l['bb_r']))
    x=np.array([np.mean(v,0) for v in par.values()]); n=len(x)
    print(f'{nom:28s} sem {n:3d} | FH prévu %.1f réel %.1f (±%.1f) rapport %.2f | TC %.1f %.1f | BB %.1f %.1f'%(x[:,0].mean(),x[:,1].mean(),x[:,1].std()/n**.5,x[:,1].mean()/x[:,0].mean(),*x[:,2:].mean(0)))
g(lambda d,b:d==0 and b==0,'normale'); g(lambda d,b:d in(1,2) ,'1-2 doubles'); g(lambda d,b:d in(3,4),'3-4 doubles'); g(lambda d,b:d>=5,'5+ doubles')
g(lambda d,b:d==0 and b>=1 and b<=3,'blanche 1-3'); g(lambda d,b:d==0 and b>=4,'blanche 4+')
par=collections.defaultdict(list)
for l in L:
    d,b=D[l['saison'],l['gw']]; par[l['saison'],l['gw']].append((l['fh_p'],b,d,l['fh_r'],l['n0']))
K=list(par);X=np.array([np.mean(par[k],0) for k in K]);sa=np.array([k[0] for k in K])
for nom,c in(('p,B,D',[0,1,2]),('p',[0]),('p,B',[0,1]),('p,D',[0,2])):
    w,*_=np.linalg.lstsq(X[:,c],X[:,3],rcond=None); r=X[:,3]-X[:,c]@w; cov=np.linalg.inv(X[:,c].T@X[:,c])*r.var()
    loo=[np.linalg.lstsq(X[sa!=s][:,c],X[sa!=s][:,3],rcond=None)[0].round(2).tolist() for s in guichet.JOUABLES]
    e=np.mean([((X[sa==s][:,3]-X[sa==s][:,c]@np.array(l))**2).sum() for s,l in zip(guichet.JOUABLES,loo)])
    print(nom,w.round(2),'±',np.sqrt(np.diag(cov)).round(2),'LOO',loo,'err',round(e))
