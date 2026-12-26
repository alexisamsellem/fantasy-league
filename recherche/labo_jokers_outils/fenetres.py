import json,glob,hashlib,numpy as np
R={}
for f in glob.glob('data/recherche/juge/resultats/*.json'):
    d=json.load(open(f))
    if d['parties']==12: R[d['essai'],d['voile']]=d
h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
C=h('recherche/champion.py')
for f in sorted(glob.glob('recherche/essais/*.py')):
    for v in(False,True):
        if (h(f),v) not in R: continue
        o=[]
        for s in R[C,v]['saisons']:
            a,b=R[h(f),v]['saisons'][s],R[C,v]['saisons'][s]; g=np.array(a['gws']); d=np.mean(a['points'],0)-np.mean(b['points'],0)
            o.append((d[g<=19].sum(),d[g>19].sum()))
        o=np.array(o); print(f[16:50],'CACHÉ ' if v else 'normal','J1-19 %+.0f  J20-38 %+.0f'%tuple(o.mean(0)),'| par saison',o.round().astype(int).tolist())
