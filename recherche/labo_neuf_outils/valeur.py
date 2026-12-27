"""Que vaut un effectif cinq à neuf journées plus tard ? Régression sur les parties du plan d'expérience (politiques très diverses)."""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_neuf as N, labo_decisions as L, guichet
from simulateur import partie, regles
import numpy as np
X, Y, Y2, G = [], [], [], []
NOMS = "onze_prevu_5_9 banc_prevu_5_9 popularite achats_nets valeur banque libres chers absents hausse_a_venir".split()
memo = {}
for f in sys.argv[1:]:
    for s, w, th, p in pickle.load(open(N.D / f, "rb")):
        if (s, w) not in memo:
            memo[s, w] = (L.Memo(L.saison(s, w)), {g: (ids, gws, L.moyenne(E)) for g, (ids, gws, E, _) in L.lire_previsions(s, w).items()})
        sa, P = memo[s, w]
        et, at, pt = partie.etat_initial(), np.array(p["attendu"]), np.array(p["points"])
        for k, (gw, (eq, cap, joker)) in enumerate(zip(sa.gws, p["equipes"])):
            v = sa.vue(gw)
            d = partie.Decision([i for i in eq if i not in et.effectif], [i for i in et.effectif if i not in eq], eq, cap,
                                eq[1] if eq[0] == cap else eq[0], joker)
            et, _, _ = partie.appliquer(et, d, v)
            if k + 10 > len(at) or joker == "freehit" or "wildcard" in [e[2] for e in p["equipes"][k + 1:k + 10]] or k % 2:
                continue
            ids, gws, M = P[gw]
            pos = {i: j for j, i in enumerate(ids)}
            c = [j for j, g in enumerate(gws) if 5 <= g - gw <= 9]
            e = np.sort([M[pos[i], c].mean() for i in et.effectif])[::-1]
            tot = sum(v.selection.values()) / 15
            t = max(1.0, float(sum(v.achats.values())))
            r = sum(np.sqrt(v.selection[i] / tot) for i in et.effectif)
            a = sum(np.sign(z) * np.sqrt(abs(z)) for z in ((v.achats.get(i, 0) - v.ventes.get(i, 0)) / t for i in et.effectif))
            val = sum(regles.prix_vente(b, v.prix[i]) for i, b in et.effectif.items()) / 10
            X.append([e[:11].sum() + e[0], e[11:].sum(), r, a, val + et.banque / 10, et.banque / 10, et.libres,
                      sum(v.prix[i] >= 100 for i in et.effectif), sum(M[pos[i], 0] < 1 for i in et.effectif), 0])
            fin = sa.vue(sa.gws[k + 5])
            X[-1][-1] = sum(fin.prix.get(i, v.prix[i]) - v.prix[i] for i in et.effectif) / 10
            Y.append(at[k + 5:k + 10].mean()), Y2.append(pt[k + 5:k + 10].mean()), G.append((s, gw, w))
X, Y, Y2 = np.array(X, float), np.array(Y), np.array(Y2)
S = np.array([g[0] for g in G])
u = np.unique([str(g) for g in G], return_inverse=True)[1]


def dem(z):
    n = np.bincount(u)
    z = z.astype(float).copy()
    if z.ndim == 1:
        return z - (np.bincount(u, z) / n)[u]
    return np.column_stack([dem(c) for c in z.T])


A = dem(X)
print(len(X), "situations")
for nom, jeu in (("tout ce qui se voit", range(9)), ("sans les prévisions", range(2, 9)), ("+ hausse future (triche, pour comprendre)", range(10))):
    jeu = list(jeu)
    for q, y in (("attendu", dem(Y)), ("réel", dem(Y2))):
        c = np.array([np.linalg.lstsq(A[S == s][:, jeu], y[S == s], rcond=None)[0] for s in guichet.JOUABLES])
        print(nom, q, "par écart-type :", "  ".join(f"{NOMS[j]} {(c[:, k] * A[:, j].std()).mean():+.2f}±{(c[:, k] * A[:, j].std()).std(ddof=1) / 6 ** .5:.2f}({max((c[:, k] > 0).sum(), (c[:, k] < 0).sum())})"
                                                    for k, j in enumerate(jeu)))
print("écarts-types", dict(zip(NOMS, A.std(0).round(2))))
# Table pour l'essai : points réels sur cinq journées, ramenés au bout du plan (0,85 par journée), frein léger.
import json
jeu, poids = [0, 1, 2, 8], float(sum(0.85 ** k for k in range(1, 6)))
table = {}
for s in (*guichet.JOUABLES, ""):
    m = S != s
    B = A[m][:, jeu]
    c = np.linalg.solve(B.T @ B + 0.02 * np.diag((B ** 2).sum(0)), B.T @ dem(Y2)[m])
    table[s] = [round(float(c[2] * poids), 2), round(float(c[3] * poids), 2)]
print(table)
(N.D / "valeur.json").write_text(json.dumps(table))
