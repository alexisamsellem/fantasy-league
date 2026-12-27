"""Balayage, suite : héritier des penaltys, retour de l'attaquant vedette, place du match, rythme du club, buteur en série."""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_vague2 as V, guichet, dates
import numpy as np
R = pickle.load(open("/home/user/fantasy-league/data/recherche/labo-neuf/susp.pkl", "rb"))
O = {}
for s, (K, p, z, q, y, j, mc, u, jo) in R.items():
    _, T, _, noms = V.monde(s, entrainement=False)
    nt, sa = len(noms), guichet.charger(s)
    f = lambda c: np.nan_to_num(T[:, noms.index(c)].astype(float))                          # noqa: E731
    pres = np.nan_to_num(T[:, noms.index("presence")].astype(float), nan=1.0)
    att, c60 = T[:, nt + 3].astype(float), q
    po = K[:, 6]
    cle = K[:, 0] * 1e5 + K[:, 1] * 1e3 + K[:, 7]
    _, g = np.unique(cle, return_inverse=True)
    # tireur : premier de l'ordre officiel parmi les présents ; héritier s'il n'est pas le numéro 1
    o = np.where(np.isnan(T[:, noms.index("penalty")]), 9, f("penalty"))
    oo = np.where((pres > .5) & (q > .3), o, 9)
    prem = np.full(g.max() + 1, 9.0)
    np.minimum.at(prem, g, oo)
    tireur = (oo == prem[g]) & (oo < 9)
    # offre de buts : ce que l'effectif attendu ce jour marque, contre ce que l'effectif récent marquait
    xg = T[:, nt].astype(float)
    maint, recent = np.bincount(g, xg * q * 85 / 90)[g], np.bincount(g, xg * f("minutes_0.8") / 90)[g]
    offre = np.clip(recent / np.maximum(maint, .2) - 1, -.5, .8)
    simple = (K[:, 10] == 1) & (p > 2) & (q > .4)
    for h, hs in (("J", K[:, 1] == 0), ("J+1..4", K[:, 1] > 0)):
        k = simple & hs
        C = {"tireur n° 1": tireur & (o == 1), "héritier du penalty": tireur & (o > 1), "n° 1 écarté": ~tireur & (o == 1),
             "offre de buts x attaque (MIL+ATT)": offre * att * (po >= 3), "offre x attaque (DEF)": offre * att * (po == 2),
             "domicile": f("domicile"), "J-1 : 10 points et plus": np.array([(sa.lignes.get(int(a) - 1, {}).get(int(i)) or {}).get("points", 0) >= 10 for a, i in zip(K[:, 0], K[:, 2])]),
             "xG sans but (90r)": np.clip(f("xg90r") - f("buts90"), -.5, .5) * (po >= 3), "change de club": f("change_club"),
             "promu en face": 0, "tous présents": 0}
        for n, c in C.items():
            if np.isscalar(c):
                continue
            c = np.asarray(c, float)
            X = np.column_stack([c[k], p[k], np.ones(k.sum())] + [po[k] == a for a in (1, 2, 3)])
            O.setdefault((h, n), []).append(np.linalg.lstsq(X, (z - p)[k], rcond=None)[0][0] if c[k].std() > 0 else np.nan)
for (h, n), v in O.items():
    v = np.array(v)
    print(f"{h:7s} {n:36s} {np.round(v, 2)} moy {np.nanmean(v):+.2f} ± {np.nanstd(v, ddof=1) / 6 ** .5:.2f}")
