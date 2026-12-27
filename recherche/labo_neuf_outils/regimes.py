"""Régimes de saison : le reste (réel sans chance - prévu) et les minutes suivent-ils le repos, l'enjeu, l'Europe ?"""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_vague2 as V, dates, guichet
import numpy as np
C, F = V.C, "/home/user/fantasy-league/data/recherche/labo-neuf/regimes.pkl"


def signes(s):
    """{(gw, club): (repos, journées en 21 jours, europe, sans enjeu, relégué ou presque, match à enjeu)}, connus à la deadline de gw."""
    sa, out = guichet.charger(s), {}
    prec = sorted(sa.clubs_precedents, key=lambda c: -(sa.clubs_precedents[c][0] - sa.clubs_precedents[c][1]))[:6]
    for gw in sa.gws:
        d = {g: dates.deadline(s, g) for g in sa.gws if g <= gw}
        j = lambda g: (d[gw] - d[g]).total_seconds() / 86400                              # noqa: E731
        av = [g for g in d if g < gw]
        repos, charge = (j(max(av)) if av else 14), sum(j(g) <= 21 for g in av)
        pts, joues = {c: 0 for c in sa.clubs}, {c: 0 for c in sa.clubs}
        for m in sa.matchs:
            if m.gw < gw:
                a, b = m.buts_dom, m.buts_ext
                pts[m.domicile] += 3 * (a > b) + (a == b)
                pts[m.exterieur] += 3 * (b > a) + (a == b)
                joues[m.domicile] += 1
                joues[m.exterieur] += 1
        t = sorted(pts, key=lambda c: -pts[c])
        for c in sa.clubs:
            r = 38 - joues[c]
            portee = 1.7 * r                     # points qu'on peut encore reprendre, en pratique
            autres = sorted((pts[x] for x in sa.clubs if x != c), reverse=True)
            places = [abs(pts[c] - autres[k]) <= portee for k in (0, 3, 4, 5, 6, 16)]
            out[gw, c] = (repos, charge, float(c in prec), float(not any(places)), float(t.index(c) >= 17 and pts[t[16]] - pts[c] > portee), float(places[0] or places[1]))
    return out


NOMS = "repos charge europe sans_enjeu condamne vise_haut".split()
if __name__ == "__main__":
    P, D = np.load(V.D / "pred-base_v.npz"), {}
    for s in V.S:
        K, c = V.reponses(s), np.load(V.D / f"compv-{s}.npz")
        sc, nm = V.sans_chance(s), K[:, C["matchs"]]
        z = np.array([sc.get((int(g + h), int(i)), 0) for g, h, i in K[:, :3]])
        sg = signes(s)
        X = np.array([sg[int(g), int(k)] for g, k in zip(K[:, 0], K[:, C["club"]])])
        D[s] = (K, P[s] / nm, z / nm, c["p60"], (K[:, 4] >= 60 * nm) * 1., X)
    pickle.dump(D, open(F, "wb"))
    t = lambda x: "  ".join(f"{v:+.2f}" for v in x) + f"   moy {np.nanmean(x):+.3f} ± {np.nanstd(x, ddof=1) / len(x) ** .5:.3f}"   # noqa: E731
    cas = {
        "milieu de semaine (repos < 5 j)": lambda K, X: X[:, 0] < 5, "… club d'Europe": lambda K, X: (X[:, 0] < 5) & (X[:, 2] > 0),
        "charge >= 5 en 21 j": lambda K, X: X[:, 1] >= 5, "… club d'Europe": lambda K, X: (X[:, 1] >= 5) & (X[:, 2] > 0),
        "repos > 12 j": lambda K, X: X[:, 0] > 12, "Europe, automne J5-J15": lambda K, X: (X[:, 2] > 0) & (K[:, 0] >= 5) & (K[:, 0] <= 15),
        "Europe, J24 et plus": lambda K, X: (X[:, 2] > 0) & (K[:, 0] >= 24),
        "sans enjeu": lambda K, X: X[:, 3] > 0, "sans enjeu, 5 dernières": lambda K, X: (X[:, 3] > 0) & (K[:, 0] >= 34),
        "condamné": lambda K, X: X[:, 4] > 0, "enjeu, 5 dernières": lambda K, X: (X[:, 3] == 0) & (K[:, 0] >= 34),
        "J1": lambda K, X: K[:, 0] == 1, "J2 à J6": lambda K, X: (K[:, 0] >= 2) & (K[:, 0] <= 6), "J34 et plus": lambda K, X: K[:, 0] >= 34}
    for h, lim in ((0, "journée même"), (1, "J+1 à J+4")):
        print("==", lim, "(titulaires probables : p60 > 0,6 et prévu > 2,5)")
        for nom, f in cas.items():
            a, b, n = [], [], 0
            for K, p, z, q, y, X in D.values():
                base = (p > 2.5) & (q > .6) & ((K[:, 1] == 0) if h == 0 else (K[:, 1] > 0))
                m = base & f(K, X)
                n += m.sum()
                a.append((z - p)[m].mean() - (z - p)[base].mean() if m.sum() > 15 else np.nan)
                b.append((y - q)[m].mean() - (y - q)[base].mean() if m.sum() > 15 else np.nan)
            print(f"{nom[:34]:34s} n={n:6d} points {t(a)} | 60 min {t(b)}")
