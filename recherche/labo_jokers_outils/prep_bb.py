import json,glob,hashlib,pickle,collections,numpy as np
from recherche.labo_jokers import *
from simulateur import regles
V=pickle.load(open(DOSSIER/'valeurs.pkl','rb'))
H=[hashlib.sha256(open(f'data/recherche/joker-{k}.py','rb').read()).hexdigest() for k in(1,2,3)]
D=collections.defaultdict(list)
for f in glob.glob('data/recherche/juge/resultats/*.json'):
    d=json.load(open(f))
    if d['essai'] not in H: continue
    k=H.index(d['essai'])
    for s,ps in d['decisions'].items():
        P=previsions(s,d['voile'])
        for js in ps.values():
            wc={0:None,1:None}
            for j in js:
                fe=regles.fenetre(j['gw'])
                if j['joker']=='wildcard': wc[fe]=j['gw']
                if j['joker']=='bboost':
                    ids,g,E=P[j['gw']];e=dict(zip(ids,E[:,0]))
                    r=V[s,d['voile']][j['gw']][j['gw']]
                    D[k+1,(j['gw']-wc[fe]) if wc[fe] else -1].append((sum(e[i] for i in j['equipe'][11:]),r[2]-r[1]))
for k in sorted(D): x=np.array(D[k]); print(k,len(x),'banc %.1f idéal %.1f part %.2f'%(*x.mean(0),x[:,0].sum()/x[:,1].sum()))
