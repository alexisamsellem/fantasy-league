import pickle,sys,numpy as np
v=sys.argv[1]
L=pickle.load(open(f'data/recherche/labo-jokers/mesures-{v}.pkl','rb'))
S=sorted({l['saison'] for l in L})
CH={'tc':'3xc','bb':'bboost','fh':'freehit'}
for f,(a,b) in enumerate(((2,19),(20,38))):
  for j in CH:
    T={}
    for l in L:
        if a<=l['gw']<=b: T.setdefault((l['saison'],l['v']),[]).append((l['gw'],l[j+'_p'],l[j+'_r'],l['joker']))
    # seuils Longstaff–Schwartz LOO : valeur d'attendre = moyenne (autres saisons) du prévu obtenu en suivant la règle
    res=[]
    for s in S:
        app=[{g:p for g,p,_,_ in t} for k,t in T.items() if k[0]!=s]
        V={b+1:0}
        for g in range(b,a-1,-1):
            V[g]=np.mean([max(t.get(g,0),V[g+1]) for t in app])
        for k,t in T.items():
            if k[0]!=s: continue
            for g,p,r,_ in t:
                if p>=V[g+1]: break
            champ=[(g2,p2,r2) for g2,p2,r2,jk in t if jk==CH[j]]
            m=max(t,key=lambda x:x[1])
            res.append((s,g,p,r,*(champ[0] if champ else (0,np.nan,np.nan)),m[0],m[1],m[2]))
    R=np.array([x[1:] for x in res],float)
    print(f'fen{f+1} {j}: option prévu %.1f réel %.1f | champion prévu %.1f réel %.1f | max prévu %.1f réel %.1f | moyenne %.1f'%(R[:,1].mean(),R[:,2].mean(),np.nanmean(R[:,4]),np.nanmean(R[:,5]),R[:,7].mean(),R[:,8].mean(),np.mean([p for t in T.values() for _,p,_,_ in t])))
    for s in S: print('    ',s,[(int(x[1]),round(x[2],1),round(x[3]),'ch',int(x[4]),round(x[5],1),'max',int(x[7]),round(x[8],1),round(x[9])) for x in res if x[0]==s])
