"""Triple capitaine : la semaine choisie, contre un seuil sur la prévision du capitaine (arrêt optimal), sur les mêmes parties."""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import relire_sans_chance as X, labo_neuf as N, labo_decisions as L
import numpy as np
F = X.lignes()
c = pickle.load(open(max(N.D.glob("parties-champion28*.pkl"), key=lambda f: f.stat().st_size), "rb"))
D = {}
for (s, w), ps in c.items():
    P = {g: dict(zip(ids, L.moyenne(E)[:, 0])) for g, (ids, _, E, _) in L.lire_previsions(s, w).items()}
    for p in ps:
        for f, (a, b) in enumerate(((1, 19), (20, 38))):
            l = []
            for g, (eq, cap, jo) in zip(sorted(F[s]), p["equipes"]):
                if a <= g <= b:
                    k = F[s][g].get(cap)
                    l.append((g, P[g].get(cap, 0), k[1].points if k else 0, k[0].points if k else 0, jo))
            D.setdefault((s, w, f), []).append(l)
S = X.S


def seuil(l, t0, t1):
    """Joue dès que la prévision dépasse un seuil qui descend de t0 à t1 ; sinon la dernière semaine libre."""
    libres = [x for x in l if x[4] in (None, "3xc")]
    for g, e, z, r, j in libres:
        u = (g - l[0][0]) / (l[-1][0] - l[0][0])
        if e >= t0 + (t1 - t0) * u ** 2:
            return e, z, r
    return libres[-1][1:4]


grille = [(a, b) for a in np.arange(5, 14, .75) for b in np.arange(4, 10, 1.0) if b <= a]
for w in (1, 0):
    for f in (0, 1):
        act = {s: np.mean([[x[1:4] for x in l if x[4] == "3xc"][0] for l in D[s, w, f] if any(x[4] == "3xc" for x in l)], 0) for s in S}
        best = {s: np.mean([max((x for x in l if x[4] in (None, "3xc")), key=lambda x: x[1])[1:4] for l in D[s, w, f]], 0) for s in S}
        moy = {s: np.mean([np.mean([x[1:4] for x in l], 0) for l in D[s, w, f]], 0) for s in S}
        G = {q: {s: np.mean([seuil(l, *q) for l in D[s, w, f]], 0) for s in S} for q in grille}
        loso = {}
        for s in S:
            q = max(grille, key=lambda q: np.mean([G[q][t][0] for t in S if t != s]))
            loso[s] = G[q][s]
        t = lambda d: np.round(np.mean([d[s] for s in S], 0), 2)                        # noqa: E731
        e = np.array([loso[s][1] - act[s][1] for s in S])
        print("caché " if w else "normal", "fenêtre", f + 1, "(prévu, sans chance, réel) choisi", t(act), "| semaine moyenne", t(moy), "| meilleure prévue, su d'avance", t(best),
              "| seuil appris", t(loso), "écart sans chance", e.round(1), "%.2f ± %.2f" % (e.mean(), e.std(ddof=1) / 6 ** .5))
