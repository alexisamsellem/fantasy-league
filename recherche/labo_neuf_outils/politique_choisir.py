"""Réunit les deux tirages au hasard et choisit la politique de chaque saison sur les cinq autres. Écrit politique.json."""
import sys, pickle, json
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_neuf as N
import numpy as np
NEUTRE = dict(futur=0.85, banc=0.08, seuil=1.0, finale=1.0, payant=4.0, relais=2.0, brassard=4.0, capitaine=1.0,
              reseaux=0.5, lineaire=0.125, prix=0.0, foule=0.0, etire=0.0, sur=0.0, defense=0.0, attaque=0.0, loin=0.0, elan=0.0)
ECH = dict(futur=.13, banc=.09, seuil=1, finale=1, payant=2, relais=2, brassard=4, capitaine=.3, reseaux=.3, lineaire=.17,
           prix=.2, foule=.6, etire=.2, sur=.4, defense=.1, attaque=.1, loin=.5, elan=1)
d = [x for f in ("plan-pol.pkl", "plan-pol2.pkl") for x in pickle.load(open(N.D / f, "rb"))]
c = pickle.load(open(sorted(N.D.glob("parties-champion28*.pkl"))[0], "rb"))
d += [(s, w, NEUTRE, p) for (s, w), ps in c.items() for p in ps]
noms = list(NEUTRE)
U = np.array([[(th.get(k, 0.0) - NEUTRE[k]) / ECH[k] for k in noms] for _, _, th, _ in d])
S, W = np.array([x[0] for x in d]), np.array([x[1] for x in d])
y = np.array([sum(x[3]["points"]) for x in d], float)


def base(U):
    """Zéro au champion : pente à gauche, pente à droite, courbure. Une politique vaut son écart avec lui."""
    return np.concatenate([np.minimum(U, 0), np.maximum(U, 0), U ** 2], 1)


def ajuster(m, frein):
    X, z = base(U)[m].copy(), y[m].copy()
    for s in np.unique(S[m]):
        for w in (0, 1):
            k = (S[m] == s) & (W[m] == w)
            X[k] -= X[k].mean(0)
            z[k] -= z[k].mean()
    return np.linalg.solve(X.T @ X + frein * np.eye(X.shape[1]), X.T @ z)


lo, hi = U.min(0), U.max(0)
r = np.random.default_rng(0)
Z = np.clip(r.uniform(-1, 1, (150000, len(noms))) * np.maximum(-lo, hi) * r.uniform(0, 1, (150000, 1)) * (r.random((150000, len(noms))) < .6), lo, hi)
print(len(d), "parties")
for frein in (30, 100, 300):
    g, table = [], {}
    for s in (*N.guichet.JOUABLES, ""):
        w = ajuster(S != s, frein)
        v = base(Z) @ w
        u = Z[np.argsort(-v)[:200]].mean(0)                    # moyenne des meilleures : un choix plus stable
        table[s] = {k: round(NEUTRE[k] + ECH[k] * float(x), 3) for k, x in zip(noms, u)}
        if s:
            g.append(float((base(u[None]) @ ajuster(S == s, 100))[0]))
    print("frein", frein, "gain prévu", round(float((base(u[None]) @ w)[0]), 1), "hors saison", np.round(g), "%.1f ± %.1f" % (np.mean(g), np.std(g, ddof=1) / 6 ** .5))
    if frein == 100:
        (N.D / "politique.json").write_text(json.dumps(table))
        for s in table:
            print(s or "toutes", table[s])
