import numpy as np
from recherche.labo_jokers import *
R=[]
for k,s in enumerate(guichet.JOUABLES):
    S=saison(s,False);P=previsions(s,False)
    for t in S.gws:
        if t>12: break
        vue=S.vue(t);ids,gws,E=P[t]
        sel=np.array([vue.selection[i] for i in ids],float);part=sel/(sel.sum()/15);prix=np.array([vue.prix[i] for i in ids],float)
        po=np.array([vue.poste[i] for i in ids]);prec=np.array([(vue.saison_precedente.get(i) or {'minutes':0})['minutes'] for i in ids])
        tot=E[:,:5].sum(1); ok=np.zeros(len(ids),bool)
        for p in(1,2,3,4):
            m=np.flatnonzero(po==p); ok[m[np.argsort(-tot[m])[:(15,40,45,20)[p-1]]]]=True; ok[m[np.argsort(-part[m])[:(8,20,25,12)[p-1]]]]=True
        for h,g in enumerate(gws[:5]):
            for n in np.flatnonzero(ok):
                l=S.lignes[g].get(ids[n])
                if l and E[n,h]>=0: R.append((k,t,h,E[n,h]/max(1,vue.nombre_matchs(ids[n],g)),part[n],prix[n]/10,po[n],prec[n]>900,l['points']/l['matchs'],l['minutes']/l['matchs']))
R=np.array(R,float)
def F(r): return np.c_[r[:,3],np.sqrt(r[:,4]),r[:,5]*0+1]
for a,b in((1,1),(2,2),(3,4),(5,7),(8,12)):
    m=(R[:,1]>=a)&(R[:,1]<=b); r=R[m]; w,*_=np.linalg.lstsq(F(r),r[:,8],rcond=None)
    e0=e1=e2=0;c=[]
    for k in range(6):
        te=r[:,0]==k; A=r[~te]; w1,*_=np.linalg.lstsq(F(A),A[:,8],rcond=None); w0,*_=np.linalg.lstsq(F(A)[:,[0,2]],A[:,8],rcond=None)
        y=r[te,8]; c.append((((y-F(r[te])[:,[0,2]]@w0)**2).mean()-((y-F(r[te])@w1)**2).mean()))
    print(f'J{a}-{b}',m.sum(),'poids modèle %.2f, racine(part) %.2f'%(w[0],w[1]),'gain erreur² LOO par saison',np.round(c,3),'| moy prévu %.2f réel %.2f'%(r[:,3].mean(),r[:,8].mean()), 'corr modèle %.3f part %.3f'%(np.corrcoef(r[:,3],r[:,8])[0,1],np.corrcoef(np.sqrt(r[:,4]),r[:,8])[0,1]))
print('--- J1 : variables en plus')
r=R[R[:,1]==1]
def G(r): return np.c_[r[:,3],r[:,5]-4.5,(r[:,6]==1),(r[:,6]==2),(r[:,6]==3),(r[:,6]==4),r[:,7]].astype(float)
w,*_=np.linalg.lstsq(G(r),r[:,8],rcond=None);print('ep, prix, G D M A, connu',w.round(2))
for k in range(6):
    te=r[:,0]==k;A=r[~te]
    out=[]
    for f in(lambda r:F(r)[:,[0,2]],G,lambda r:G(r)[:,[0,2,3,4,5]],lambda r:np.c_[r[:,3],r[:,5]-4.5,r[:,3]*0+1]):
        w,*_=np.linalg.lstsq(f(A),A[:,8],rcond=None);out.append(((r[te,8]-f(r[te])@w)**2).mean())
    print(guichet.JOUABLES[k],np.round(out,3))
for p in(1,2,3,4):
    for lo,hi in((0,1.5),(1.5,3),(3,4),(4,9)):
        q=(r[:,6]==p)&(r[:,3]>=lo)&(r[:,3]<hi)
        if q.sum()>20: print(p,lo,hi,q.sum(),'prévu %.2f réel %.2f'%(r[q,3].mean(),r[q,8].mean()),'part %.2f'%r[q,4].mean())
