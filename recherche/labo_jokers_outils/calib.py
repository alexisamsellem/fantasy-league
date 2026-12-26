# E[valeur vue à g | estimation faite h semaines avant], pour capitaine, banc idéal, écart free hit
import pickle,json,glob,hashlib,numpy as np
from recherche.labo_jokers import *
R=pickle.load(open(DOSSIER/'valeurs.pkl','rb'))
C=module(RACINE/'recherche/champion.py','champion_labo')
h=hashlib.sha256(open('recherche/champion.py','rb').read()).hexdigest()
for f in glob.glob('data/recherche/juge/resultats/*.json'):
    d=json.load(open(f))
    if d['essai']==h and d['parties']==12 and not d['voile']: DEC=d['decisions']
rows=[]
for s in guichet.JOUABLES:
    S=saison(s,False);P=previsions(s,False)
    for v in('0','1','2'):
        js=DEC[s][v]; XI={}
        eff=None
        for j in js:
            t=j['gw']
            if eff is not None or True:
                if j['joker']!='freehit' or eff is None: neuf=j['equipe']
                # effectif AVANT les transferts de t = celui de la semaine d'avant
                if eff is not None:
                    ids,gws,E=P[t];pos={i:k for k,i in enumerate(ids)};post=S.postes
                    for hh,g in enumerate(gws):
                        if g not in R[s,False][t]: continue
                        e={i:E[pos[i],hh] for i in eff}
                        o=C.meilleur_onze(eff,e,post); x=sum(e[i] for i in o)+max(e[i] for i in o)
                        XI[t,g]=(x,sum(e.values())-sum(e[i] for i in o))
                if j['joker']!='freehit': eff=j['equipe']
        for (t,g),(x,b) in XI.items():
            if (g,g) in XI:
                r,q=R[s,False][t][g],R[s,False][g][g]
                rows.append((int(s[:4]),int(v),t,g,g-t,r[0],q[0],r[2]-r[1],q[2]-q[1],r[1]-x,q[1]-XI[g,g][0],b,XI[g,g][1]))
B=np.array(rows,float); np.save(DOSSIER/"calib.npy",B); A=B[:,2:]
for nom,i in(('capitaine',3),('banc idéal',5),('écart free hit',7),('banc réel effectif',9)):
    print(nom)
    for hh in(0,1,2,3,4,6,9,14):
        m=A[:,2]==hh; b=np.polyfit(A[m,i],A[m,i+1],1)
        print('  h=%d est %.1f vrai %.1f pente %.2f ord %.1f corr %.2f'%(hh,A[m,i].mean(),A[m,i+1].mean(),*b,np.corrcoef(A[m,i],A[m,i+1])[0,1]))
