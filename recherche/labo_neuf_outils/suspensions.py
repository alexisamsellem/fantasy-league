"""Au bord de la suspension : 5 jaunes avant le 19e match du club = 1 match ; 10 avant le 32e = 2 matchs. Le modèle le voit-il ?"""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import guichet
import numpy as np
D = pickle.load(open("/home/user/fantasy-league/data/recherche/labo-neuf/regimes.pkl", "rb"))
R = {}
for s, (K, p, z, q, y, X) in D.items():
    sa = guichet.charger(s)
    cum, joues = {}, {}
    J, M, U = {}, {}, {}                    # jaunes, matchs du club, jaunes par match joué
    mj = {}
    for g in range(1, 40):
        for i in cum:
            J[g, i], U[g, i] = cum[i], (cum[i] + 1.2) / (mj[i] + 8)
        for c in sa.clubs:
            M[g, c] = sum(1 for m in sa.matchs if m.gw < g and c in (m.domicile, m.exterieur))
        for i, l in sa.lignes.get(g, {}).items():
            cum[i] = cum.get(i, 0) + l["jaunes"]
            mj[i] = mj.get(i, 0) + l["minutes"] / 90
    j = np.array([J.get((int(g), int(i)), 0) for g, i in zip(K[:, 0], K[:, 2])])
    u = np.array([U.get((int(g), int(i)), .15) for g, i in zip(K[:, 0], K[:, 2])])
    mc = np.array([M[int(g), int(c)] for g, c in zip(K[:, 0], K[:, 7])])
    R[s] = (K, p, z, q, y, j, mc, u, (K[:, 4] > 0) * 1.0)
pickle.dump(R, open("/home/user/fantasy-league/data/recherche/labo-neuf/susp.pkl", "wb"))
for nom, f in (("4 jaunes, club <= 17 matchs", lambda j, m: (j == 4) & (m <= 17)), ("3 jaunes, club <= 17", lambda j, m: (j == 3) & (m <= 17)),
               ("9 jaunes, club 19 à 30", lambda j, m: (j == 9) & (m <= 30)), ("4 jaunes, club >= 19 (témoin)", lambda j, m: (j == 4) & (m >= 19))):
    for h in range(5):
        a, b, n = [], [], 0
        for K, p, z, q, y, j, mc, u, jo in R.values():
            base = (p > 2) & (q > .5) & (K[:, 1] == h) & (K[:, 10] == 1)
            k = base & f(j, mc)
            t = base & (j <= 2) & (np.abs(mc - 10) <= 7) if "<= 17" in nom else base & (j <= 8) & (mc >= 19)
            n += k.sum()
            if k.sum() > 10:
                a.append((z - p)[k].mean() - (z - p)[t].mean())
                b.append((y - q)[k].mean() - (y - q)[t].mean())
        print(f"{nom:32s} J+{h} n={n:5d} points {np.mean(a):+.2f} ± {np.std(a, ddof=1) / len(a) ** .5:.2f} ({sum(np.array(a) < 0)}/{len(a)})  60 min {np.mean(b):+.3f} ± {np.std(b, ddof=1) / len(b) ** .5:.3f}")
