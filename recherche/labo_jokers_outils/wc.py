import pickle,numpy as np
B=np.load('data/recherche/labo-jokers/calib.npy')
L=pickle.load(open('data/recherche/labo-jokers/mesures-0.pkl','rb'))
G={}
for r in B: G.setdefault((r[0],r[1],r[2]),{})[int(r[4])]=r[9]
X=[];y=[];cle=[]
for l in L:
    g=G.get((int(l['saison'][:4]),l['v'],l['gw']))
    if g and all(h in g for h in range(5)) : X.append([g[h] for h in range(5)]+[1]); y.append(l['wc_p']); cle.append(l['gw'])
X=np.array(X);y=np.array(y);w,*_=np.linalg.lstsq(X,y,rcond=None);print(len(y),'poids',w.round(2),'R2',1-((y-X@w)**2).sum()/((y-y.mean())**2).sum(), y.mean(), y.std())
A=B[:,2:]
for nom,i in(('cap',3),('banc',5),('fh',7),('banc réel',9)):
    print(nom,[ (h,round(float(np.std(A[m,i+1]-np.polyval(np.polyfit(A[m,i],A[m,i+1],1),A[m,i]))),2)) for h in(1,2,3,4,6,9,14) for m in [A[:,2]==h]])
print('écart type banc_ideal - banc effectif:',(A[A[:,2]==0,5]-A[A[:,2]==0,9]).mean())
Z=np.c_[X,np.maximum(X[:,:5]-12,0)]
w,*_=np.linalg.lstsq(Z,y,rcond=None);print('non linéaire',w.round(2),'R2',1-((y-Z@w)**2).sum()/((y-y.mean())**2).sum())
d=.85**np.arange(5)
for lo in(0,10,15,20,25):
    q=(X[:,1]>=lo)&(X[:,1]<lo+5); 
    if q.sum()>4: print('écart h=1',lo,q.sum(),'gain wc',y[q].mean().round(1),'prévu linéaire',(X[q]@np.array([.46,.25,.21,.18,.13,2.42])).mean().round(1))
