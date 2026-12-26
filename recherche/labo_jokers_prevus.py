# -*- coding: utf-8 -*-
"""Compare des essais SANS regarder les points marqués : total des points PRÉVUS, semaine par semaine.

    OMP_NUM_THREADS=1 python3 -m recherche.labo_jokers_prevus essai1.py essai2.py ... [n=2]

Le prévu de la semaine même est bien calibré (pente 1,0 pour le capitaine et 1,1 pour le
banc) et n'a pas le bruit des matchs. Il gonfle un peu les équipes toutes neuves (0,7)."""

import collections
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from recherche.labo_jokers import dates, guichet, module, previsions, saison
from simulateur import regles
from simulateur.partie import jouer


def un(x):
    chemin, nom, voile, n = x
    m, s, P = module(chemin), saison(nom, voile), previsions(nom, voile)

    class Pre(m.Previsions):
        def __init__(self, saison):
            self.deja, self.reves = {}, {}
            if hasattr(m, "doubles_cachees"):
                self.doubles = [m.doubles_cachees(x) for x in dates.SAISONS if x != saison.nom]

        def _calculer(self, vue, gws):
            ids, g0, E = P[vue.gw]
            return dict(zip(ids, E[:, [g0.index(g) for g in gws]]))
    m.Previsions = Pre
    tot, det, quand = [], collections.defaultdict(list), []
    for v in range(n):
        p, t, q = jouer(s, m.Politique(variation=v)), 0, []
        for j in p.journees:
            ids, _, E = P[j.gw]
            e = dict(zip(ids, E[:, 0]))
            x = np.array([e[i] for i in j.decision.equipe])
            c, jk = e[j.decision.capitaine], j.decision.joker
            y = x[:11].sum() + c + (1.0 if jk == "bboost" else 0.08) * x[11:].sum() + c * (jk == "3xc") - j.cout
            t += y
            if jk:
                f = regles.fenetre(j.gw) + 1
                det[jk[:2] + str(f)].append({"bb": x[11:].sum(), "3x": c}.get(jk[:2], y))
                q.append(f"{jk[:2]}{j.gw}")
        tot.append(t)
        quand.append(" ".join(q))
    return chemin, nom, voile, np.mean(tot), dict(det), quand


if __name__ == "__main__":
    MODES = (True,) if "cache" in sys.argv else (False,) if "normal" in sys.argv else (False, True)
    n = next((int(a[2:]) for a in sys.argv if a.startswith("n=")), 2)
    fs = [a for a in sys.argv[1:] if a.endswith(".py")]
    R = {}
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(un, [(f, s, v, n) for f in fs for v in MODES for s in guichet.JOUABLES]):
            R[r[:3]] = r[3:]
    for f in fs:
        for v in MODES:
            t = [R[f, s, v][0] for s in guichet.JOUABLES]
            d = collections.defaultdict(list)
            for s in guichet.JOUABLES:
                for k, x in R[f, s, v][1].items():
                    d[k] += x
            print(f.split("/")[-1], "CACHÉ " if v else "normal", round(np.mean(t)), [round(x) for x in t],
                  {k: round(float(np.mean(x)), 1) for k, x in sorted(d.items())}, flush=True)
            if "-v" in sys.argv:
                for s in guichet.JOUABLES:
                    print("    ", s, R[f, s, v][2])
