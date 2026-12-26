import json,glob,hashlib,numpy as np
from recherche.juge import lignes
from simulateur.classement import comparer
R={}
for f in glob.glob('data/recherche/juge/resultats/*.json'):
    d=json.load(open(f))
    if d['parties']==12: R[d['essai'],d['voile']]=d
E={f.split('/')[-1][:3]:hashlib.sha256(open(f,'rb').read()).hexdigest() for f in glob.glob('recherche/essais/*.py')}
for v in(False,True):
    for a,b in(('002','001'),('002','003'),('002','005'),('002','007'),('007','005'),('006','001'),('007','001')):
        e,lo,hi,g,n=comparer(lignes(R[E[a],v],'a')+lignes(R[E[b],v],'b'),'a','b'); print('caché ' if v else 'normal',a,'contre',b,'%+.2f (%+.2f ; %+.2f) %d/6'%(e,lo,hi,g),'soit %+.0f par saison'%(37.8*e))
for k in('001','002','003','005','006','007'):
    print(k,{v:(round(R[E[k],v]['duree']),round(R[E[k],v]['cpu'])) for v in(False,True)},len(open(glob.glob(f'recherche/essais/{k}*')[0]).readlines()))
