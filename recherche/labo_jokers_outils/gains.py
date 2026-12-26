"""Points réels ajoutés par le banc renforcé et le triple capitaine, et dates, pour des essais déjà jugés."""
import json,glob,hashlib,collections,sys,numpy as np
from recherche import guichet
from simulateur import regles
R={}
for f in glob.glob('data/recherche/juge/resultats/*.json'):
    d=json.load(open(f))
    if d['parties']==12: R[d['essai'],d['voile']]=d
Ss={s:guichet.charger(s) for s in guichet.JOUABLES}
for chemin in sys.argv[1:]:
    h=hashlib.sha256(open(chemin,'rb').read()).hexdigest()
    for voile in(False,True):
        if (h,voile) not in R: continue
        T=collections.defaultdict(list); quand=collections.defaultdict(collections.Counter)
        for s,ps in R[h,voile]['decisions'].items():
            S=Ss[s]
            for js in ps.values():
                for j in js:
                    if not j['joker']: continue
                    f=regles.fenetre(j['gw']); quand[s,f,j['joker']][j['gw']]+=1
                    l=S.lignes[j['gw']]; F={i:regles.Fiche(S.postes[i],l[i]['points'],l[i]['minutes']) for i in j['equipe'] if i in l}
                    for i in j['equipe']: F.setdefault(i,regles.Fiche(S.postes[i],0,0))
                    p=lambda jk:regles.points_equipe(j['equipe'],j['capitaine'],j['vice'],F,jk)
                    T[f,j['joker']].append(p(j['joker'])-p(None) if j['joker'] in('bboost','3xc') else p(None))
        print(chemin,'CACHÉ' if voile else 'normal',{f'{k[1]}{k[0]+1}':(round(np.mean(v),1),round(len(v)/72,2)) for k,v in sorted(T.items())})
        if '-v' in sys.argv or 1:
            for s in guichet.JOUABLES: print('   ',s,{f'{j[:2]}{f+1}':dict(quand[s,f,j].most_common(3)) for f in(0,1) for j in regles.JOKERS})
