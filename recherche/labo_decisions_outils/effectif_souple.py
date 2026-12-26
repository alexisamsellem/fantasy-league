"""Que valent, cinq à neuf semaines plus tard, l'argent en banque et la forme de l'effectif, à points prévus égaux ?"""
import numpy as np, pickle, os
os.environ["BASE"]="ch12.py"
from recherche import labo_decisions as L, guichet
from simulateur import partie, regles
L.CHAMPION=L.DOSSIER/"ch12.py"
import glob
d=[pickle.load(open(f,"rb")) for f in glob.glob(str(L.DOSSIER/"parties-ch12/*.pkl"))]
d=[x for x in d if x["nom"][1] in ('{"JOKERS_PREVUS": true}','{}') and x["nom"][0].startswith(("pl2","ch12"))]
X=[];Y=[];G=[];Y2=[]
for x in d:
    for (n,voile),ps in x["saisons"].items():
        if voile==0: continue
        s=L.Memo(L.saison(n,voile)); P=L.lire_previsions(n,voile)
        for v,p in ps.items():
            et=partie.etat_initial(); prev=None; at=np.array(p["attendu"]); jk=[e[2] for e in p["equipes"]]
            for k,(gw,(eq,cap,joker)) in enumerate(zip(s.gws,p["equipes"])):
                vue=s.vue(gw); dec=partie.Decision([i for i in eq if i not in et.effectif],[i for i in et.effectif if i not in eq],eq,cap,eq[1] if eq[0]==cap else eq[0],joker)
                et,c,b=partie.appliquer(et,dec,vue)
                if k+10>len(at) or gw<3 or joker=="freehit" or "wildcard" in jk[k+1:k+10]: continue
                ids,gws,E,pr=P[gw]; M=L.moyenne(E)*pr; pos={i:j for j,i in enumerate(ids)}
                e=np.array([M[pos[i],1:5].mean() for i in et.effectif]); px=np.array([vue.prix[i] for i in et.effectif]); cl=[vue.club[i] for i in et.effectif]
                ve=sum(regles.prix_vente(a,vue.prix[i]) for i,a in et.effectif.items())
                o=np.sort(e)[::-1]
                X.append([o[:11].sum()+o[0],o[11:].sum(),et.banque/10,ve/10+et.banque/10,et.libres,px.std()/10,(px>=100).sum(),(e<1).sum(),max(cl.count(c) for c in cl),len(set(cl))])
                Y.append(at[k+5:k+10].mean()); Y2.append(np.array(p["points"])[k+5:k+10].mean()); G.append((n,gw))
X=np.array(X);Y=np.array(Y);Y2=np.array(Y2)
g=np.unique([f"{a}{b}" for a,b in G],return_inverse=True)[1]
def dem(z): 
    z=z.astype(float).copy()
    for k in range(g.max()+1): z[g==k]-=z[g==k].mean(0)
    return z
sai=np.array([a for a,_ in G]); A=dem(X);B=dem(Y);B2=dem(Y2)
noms="onze_prevu banc_prevu banque valeur_totale libres ecart_prix chers morts max_club nb_clubs".split()
for nom,b in (("attendu",B),("reel",B2)):
    c=np.array([np.linalg.lstsq(A[sai==n],b[sai==n],rcond=None)[0] for n in guichet.JOUABLES])
    print(nom,len(b),"R2 %.3f ; onze seul %.3f"%(1-((b-A@np.linalg.lstsq(A,b,rcond=None)[0])**2).sum()/(b**2).sum(),np.corrcoef(A[:,0],b)[0,1]**2))
    for k,m in enumerate(noms): print("  %-14s %+.3f ± %.3f par unité ; écart-type de la variable %.2f ; signe %d/6"%(m,c[:,k].mean(),c[:,k].std(ddof=1)/6**.5,A[:,k].std(),max((c[:,k]>0).sum(),(c[:,k]<0).sum())))
