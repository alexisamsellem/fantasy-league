import pickle,numpy as np,collections
from recherche.labo_jokers import *
B=np.load(DOSSIER/'calib.npy')
D={}
for s in guichet.JOUABLES:
    S=guichet.charger(s)
    for g in S.gws:
        c=collections.Counter(x for m in S.matchs if m.gw==g for x in m[1:3]); D[int(s[:4]),g]=(sum(v>1 for v in c.values()),20-len(c))
m=(B[:,2]==B[:,3]);b=B[m]; d=np.array([D[int(r[0]),int(r[2])] for r in b])
for lo,hi in((0,0),(1,2),(3,4),(5,6),(7,8),(9,14)):
    k=(d[:,0]>=lo)&(d[:,0]<=hi)&(b[:,2]>1)&(d[:,1]<=4); w2=k&(b[:,2]>=20)
    print('doubles',lo,hi,'n sem',len({(r[0],r[2]) for r in b[k]}),'cap %.1f banc %.1f écart %.1f | fen2 cap %.1f banc %.1f écart %.1f'%(b[k,5].mean(),b[k,7].mean(),b[k,9].mean(),b[w2,5].mean(),b[w2,7].mean(),b[w2,9].mean()))
for lo,hi in((0,0),(1,2),(3,4),(5,6),(7,20)):
    k=(d[:,1]>=lo)&(d[:,1]<=hi)&(d[:,0]==0)&(b[:,2]>1)
    print('blanches',lo,hi,len({(r[0],r[2]) for r in b[k]}),b[k][:,[5,7,9]].mean(0).round(1))
# doubles encore invisibles
from recherche import dates
for s in guichet.JOUABLES:
    S=guichet.charger(s); print(s,end=' ')
    for t in (2,8,12,15,18,20,22,24,26,28,30,32,34):
        cal=dates.calendrier_connu(s,t); n={}
        f=lambda ms:sum(v>1 for v in collections.Counter(x for m in ms for x in m).values())
        for g in S.gws:
            if g>t:
                a=D[int(s[:4]),g][0]-f(cal.get(g,[]))
                if a>0:n[g]=a
        print(t,n,end=' | ')
    print()
