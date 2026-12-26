import pickle,sys,numpy as np,collections
v=sys.argv[1]
L=pickle.load(open(f'data/recherche/labo-jokers/mesures-{v}.pkl','rb'))
A=lambda k:np.array([l[k] for l in L],float)
for j in('tc','bb','fh'):
    p,r=A(j+'_p'),A(j+'_r'); b=np.polyfit(p,r,1)
    print(j,'prévu moy %.2f sd %.2f | réel moy %.2f sd %.2f | pente %.2f ord %.2f corr %.2f'%(p.mean(),p.std(),r.mean(),r.std(),*b,np.corrcoef(p,r)[0,1]))
    q=np.quantile(p,[0,.5,.75,.9,.97,1]); print('   ',[(round(a,1),round(r[(p>=a)&(p<=c)].mean(),1),int(((p>=a)&(p<=c)).sum())) for a,c in zip(q,q[1:])])
print('wc_p moyenne par journée')
for w in range(2,39):
    m=A('gw')==w; print(w,*[ '%s %.1f/%.1f'%(j,A(j+'_p')[m].mean(),A(j+'_r')[m].mean()) for j in('tc','bb','fh')],'wc %.1f'%A('wc_p')[m].mean(),'libres %.1f'%A('libres')[m].mean())
