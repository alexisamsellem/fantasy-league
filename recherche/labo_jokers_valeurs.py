# -*- coding: utf-8 -*-
"""Vu de chaque journée t, ce que vaudrait une équipe libre à chaque journée g qui reste.

{(saison, voile): {t: {g: (capitaine, onze + capitaine, quinze + capitaine, vrais mêmes points)}}}"""

import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from recherche.labo_jokers import DOSSIER, guichet, previsions, saison
from simulateur import regles


def equipe(e, prix, poste, club, banc, budget=1000):
    """(effectif, onze) qui maximisent onze + capitaine + banc × remplaçants."""
    k = set()
    for p in regles.EFFECTIF:
        m = np.flatnonzero(poste == p)
        k |= set(m[np.argsort(-e[m], kind="stable")[:16]]) | set(m[np.argsort(-e[m] / prix[m], kind="stable")[:10]])
        k |= set(m[np.lexsort((-e[m], prix[m]))[:4]])
    k = np.array(sorted(k))
    e, prix, poste, club, n = e[k], prix[k], poste[k], club[k], len(k)
    Z, I = np.zeros(n), np.ones(n)
    c = -np.concatenate([banc * e, (1 - banc) * e, e])
    L = [np.concatenate(z) for z in
         [((poste == p) * 1., Z, Z) for p in regles.EFFECTIF]
         + [(Z, (poste == p) * 1., Z) for p in regles.EFFECTIF]
         + [((club == q) * 1., Z, Z) for q in np.unique(club)]
         + [(prix * 1., Z, Z), (Z, I, Z), (Z, Z, I)]]
    bas = [*regles.EFFECTIF.values(), *regles.MINIMUM_ONZE.values(), *[0] * len(np.unique(club)), 0, 11, 1]
    haut = [*regles.EFFECTIF.values(), *regles.MAXIMUM_ONZE.values(), *[3] * len(np.unique(club)), budget, 11, 1]
    A = np.vstack([np.array(L), np.hstack([-np.eye(n), np.eye(n), 0 * np.eye(n)]),
                   np.hstack([0 * np.eye(n), -np.eye(n), np.eye(n)])])
    r = milp(c, constraints=LinearConstraint(A, bas + [-1] * 2 * n, haut + [0] * 2 * n),
             integrality=np.ones(3 * n), bounds=Bounds(0, 1), options={"mip_rel_gap": 1e-3})
    x = r.x > 0.5
    return k[x[:n]], k[x[n:2 * n]], -r.fun


def valeurs(x):
    nom, voile = x
    s, P, out = saison(nom, voile), previsions(nom, voile), {}
    for t in s.gws:
        vue = s.vue(t)
        ids, gws, E = P[t]
        prix = np.array([vue.prix[i] for i in ids], float)
        poste = np.array([vue.poste[i] for i in ids])
        club = np.array([vue.club[i] for i in ids])
        fin = regles.FENETRES[regles.fenetre(t)][1]
        out[t] = {}
        for h, g in enumerate(gws):
            if g > fin:
                break
            e = E[:, h]
            _, _, onze = equipe(e, prix, poste, club, 0.08)
            _, _, quinze = equipe(e, prix, poste, club, 1.0)
            out[t][g] = (e.max(), onze, quinze)
    return x, out


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex:
        r = dict(ex.map(valeurs, [(n, v) for v in (True, False) for n in guichet.JOUABLES]))
    pickle.dump(r, open(DOSSIER / "valeurs.pkl", "wb"))
