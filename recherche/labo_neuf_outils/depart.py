"""Un modèle à part pour la première équipe (J1) : appris sur les lignes de J1 et sur des lignes de J2 à J8 dont on cache la saison en cours."""
import sys
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
B = np.load(V.D / "pred-base_v.npz")
AVANT = ("poste", "prix", "rang_prix", "prec_minutes", "prec_points90", "prec_xg90", "prec_xa90", "prec_bonus90", "part", "rang_part",
         "club_att", "club_def", "buts_pour", "buts_contre", "sans_encaisser", "domicile", "horizon", "concurrence", "presence", "nb_matchs")


def grille(X, noms):
    f = lambda c: np.nan_to_num(X[:, noms.index(c)].astype(float))                          # noqa: E731
    po, base = f("poste").astype(int), np.array([1, 47, 47, 62, 68.])
    lp, pt, connu = np.log(f("prix") / base[po]), np.sqrt(f("part")), f("prec_minutes") > 450
    d = f("sans_encaisser")
    atq = f("buts_pour")
    c = [np.ones(len(X)), lp, lp ** 2, pt, connu, connu * f("prec_minutes") / 3420, connu * f("prec_points90"), connu * lp, connu * f("prec_xg90"),
         connu * f("prec_xa90"), atq, atq * lp, atq * pt, d, f("domicile"), pt * lp, f("rang_prix") == 0, f("horizon") > 0]
    Z = np.column_stack(c)
    return np.concatenate([Z * (po == p)[:, None] * 1.0 for p in (1, 2, 3, 4)] + [Z], 1)


def ridge(Z, y, w, l=30.0):
    m = (w[:, None] * Z).sum(0) / w.sum()
    e = np.sqrt((w[:, None] * (Z - m) ** 2).sum(0) / w.sum()) + 1e-9
    U, b = (Z - m) / e, (w * y).sum() / w.sum()
    k = np.linalg.solve((U * w[:, None]).T @ U + l * np.eye(Z.shape[1]), U.T @ (w * (y - b)))
    return lambda A: b + ((A - m) / e) @ k


res = {}
for s in V.S:
    (X, y, z, s60, jo), T, K, noms = V.monde(s)
    g = X[:, noms.index("journee")]
    K1 = K[:, 0] == 1
    sc = V.sans_chance(s)
    zt = np.array([sc.get((int(a + h), int(i)), 0) for a, h, i in K[K1, :3]]) / K[K1, 10]
    b = B[s][K1] / K[K1, 10]
    out = {}
    for nom, jours, poids in (("J1 seul", 1, 0), ("J1 + J2-3", 3, .5), ("J1 + J2-8", 8, .25)):
        m = g <= jours
        w = np.where(g[m] == 1, 1.0, poids)
        pr = np.nan_to_num(T[K1][:, noms.index("presence")], nan=1.0)
        out[nom] = ridge(grille(X[m], noms), z[m], w)(grille(T[K1], noms)) * pr
    for sel_nom, sel in (("prévu > 2", b > 2), ("à 15 % près", b > 2.5)):
        for nom, p in out.items():
            for a in (0.3, 0.5, 1.0):
                q = (1 - a) * b + a * p
                res.setdefault((sel_nom, nom, a), []).append((((q - zt)[sel] ** 2).mean() - ((b - zt)[sel] ** 2).mean(), np.corrcoef(q[sel], zt[sel])[0, 1] - np.corrcoef(b[sel], zt[sel])[0, 1],
                                                              np.polyfit(q[sel], zt[sel], 1)[0], np.polyfit(b[sel], zt[sel], 1)[0]))
for k, v in res.items():
    v = np.array(v)
    print(k, "erreur %+.3f (%d/6)" % (v[:, 0].mean(), (v[:, 0] < 0).sum()), "corr %+.3f (%d/6)" % (v[:, 1].mean(), (v[:, 1] > 0).sum()), "pente %.2f / base %.2f" % (v[:, 2].mean(), v[:, 3].mean()))
