"""Un joueur que le modèle a sous-estimé une saison l'est-il encore la saison d'après ? (code du joueur, saisons passées seulement)"""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import guichet
import numpy as np
D = pickle.load(open("/home/user/fantasy-league/data/recherche/labo-neuf/regimes.pkl", "rb"))
R = {}
for s, (K, p, z, q, y, X) in D.items():
    code = guichet.charger(s).codes
    m = (K[:, 1] == 0) & (p > 1.5)
    for nom, r in (("points", z - p), ("reel", K[:, 3] / K[:, 10] - p), ("60", y - q)):
        for i in np.unique(K[m, 2]):
            k = m & (K[:, 2] == i)
            R.setdefault((s, nom), {})[code[int(i)]] = (r[k].mean(), k.sum(), p[k].mean(), K[k, 6][0], z[k].mean())
S = list(D)
for nom in ("points", "reel", "60"):
    for ecart in (1, 2):
        o = []
        for a, b in zip(S, S[ecart:]):
            A, B = R[a, nom], R[b, nom]
            c = [x for x in A if x in B and A[x][1] >= 10 and B[x][1] >= 6]
            x, w = np.array([A[i][0] * A[i][1] / (A[i][1] + 15) for i in c]), np.array([B[i][1] for i in c], float)
            v = np.array([B[i][0] for i in c])
            x, v = x - np.average(x, weights=w), v - np.average(v, weights=w)
            o.append(((w * x * v).sum() / (w * x * x).sum(), np.sqrt(np.average(x ** 2, weights=w)), len(c)))
        print(nom, "écart", ecart, "pente", np.round([a for a, _, _ in o], 2), "moy %.2f ± %.2f" % (np.mean([a for a, _, _ in o]), np.std([a for a, _, _ in o], ddof=1) / len(o) ** .5),
              "écart-type du signal", round(np.mean([a for _, a, _ in o]), 2), "n", o[0][2])
