"""Balayage du reste : absents du club, absents d'en face, cartons rouges, sortie avant la mi-temps, retour, double confrontation."""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_vague2 as V, guichet
import numpy as np
R = pickle.load(open("/home/user/fantasy-league/data/recherche/labo-neuf/susp.pkl", "rb"))
res = {}
for s, (K, p, z, q, y, j, mc, u, jo) in R.items():
    _, T, _, noms = V.monde(s, entrainement=False)
    sa = guichet.charger(s)
    f = lambda c: np.nan_to_num(T[:, noms.index(c)].astype(float))                          # noqa: E731
    pres = np.nan_to_num(T[:, noms.index("presence")].astype(float), nan=1.0)
    poids = np.where(np.isfinite(f("part_xg")) & (f("part_xg") > 0), f("part_xg"), f("part_menace"))
    # part du club absente, par (gw, h, club) ; les absents de longue date sont déjà dans la force du club
    recent = np.clip(f("minutes_0.8") / 90, 0, 1)
    man = {}
    for g, h, c, w, a, r, po in zip(K[:, 0], K[:, 1], K[:, 7], poids, 1 - pres, recent, K[:, 6]):
        k = (g, h, c)
        m = man.setdefault(k, [0.0, 0.0])
        m[0] += w * a * min(1, 1.5 * r)
        m[1] += (po <= 2) * a * r
    adv = {}
    for m in sa.matchs:
        adv.setdefault((m.gw, m.domicile), []).append(m.exterieur)
        adv.setdefault((m.gw, m.exterieur), []).append(m.domicile)
    deja = {}
    for m in sa.matchs:
        deja[m.domicile, m.exterieur] = min(m.gw, deja.get((m.domicile, m.exterieur), 99))
    nous = np.array([man[g, h, c] for g, h, c in zip(K[:, 0], K[:, 1], K[:, 7])])
    ad = [adv.get((int(g + h), int(c)), [None])[0] for g, h, c in zip(K[:, 0], K[:, 1], K[:, 7])]
    eux = np.array([man.get((g, h, a), (0, 0)) for g, h, a in zip(K[:, 0], K[:, 1], ad)])
    rouge = np.array([(lambda l: 0 if not l else l["cartons"] - l["jaunes"])(sa.lignes.get(int(g) - 1, {}).get(int(i))) for g, i in zip(K[:, 0], K[:, 2])])
    der = np.array([(lambda l: -1 if not l or not l["matchs"] else l["minutes"])(sa.lignes.get(int(g) - 1, {}).get(int(i))) for g, i in zip(K[:, 0], K[:, 2])])
    tit = np.array([(lambda l: 0 if not l else l["titulaire"])(sa.lignes.get(int(g) - 1, {}).get(int(i))) for g, i in zip(K[:, 0], K[:, 2])])
    retour = (f("absence") >= 3)
    simple = (K[:, 10] == 1) & (p > 2) & (q > .4)
    A = np.column_stack([nous, eux])
    for nom, h, sel in (("J", 0, simple), ("J+1..4", 1, simple)):
        k0 = sel & ((K[:, 1] == 0) if h == 0 else (K[:, 1] > 0))
        for pn, po in (("GK+DEF", (1, 2)), ("MIL+ATT", (3, 4))):
            k = k0 & np.isin(K[:, 6], po)
            X = np.column_stack([A[k], p[k], np.ones(k.sum())])
            w = np.linalg.lstsq(X, (z - p)[k], rcond=None)[0][:4]
            for n, v in zip(("attaque absente chez nous", "défense absente chez nous", "attaque absente en face", "défense absente en face"), w):
                res.setdefault((nom, pn, n), []).append(v)
            for n, v in zip(("attaque absente chez nous", "défense absente chez nous", "attaque absente en face", "défense absente en face"), A[k].std(0)):
                res.setdefault((nom, pn, "ecart-type " + n), []).append(v)
        for n, m in (("rouge la veille", rouge > 0), ("titulaire sorti avant 45 min", (tit > 0) & (der < 45) & (der > 0)), ("retour après 3 absences", retour)):
            m = m & (K[:, 10] == 1) & (p > 1) & ((K[:, 1] == 0) if h == 0 else (K[:, 1] > 0))
            b = (K[:, 10] == 1) & (p > 1) & ((K[:, 1] == 0) if h == 0 else (K[:, 1] > 0))
            res.setdefault((nom, "tous", n + f" (n~{m.sum()})"), []).append((z - p)[m].mean() - (z - p)[b].mean() if m.sum() > 9 else np.nan)
vu = set()
for k, v in res.items():
    c = (k[0], k[1], k[2].split(" (n~")[0])
    if c in vu or k[2].startswith("ecart"):
        continue
    vu.add(c)
    v = np.concatenate([w for a, w in res.items() if (a[0], a[1], a[2].split(" (n~")[0]) == c])
    e = res.get((k[0], k[1], "ecart-type " + k[2]))
    print(f"{k[0]:7s} {k[1]:8s} {c[2]:32s} {np.round(v, 2)} moy {np.nanmean(v):+.2f} ± {np.nanstd(v, ddof=1) / len(v) ** .5:.2f}", f"x écart-type {np.mean(e):.2f}" if e else k[2][-9:])
