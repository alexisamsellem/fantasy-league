# -*- coding: utf-8 -*-
"""    python3 -m simulateur                          classement complet
    python3 -m simulateur --saisons 2023-24 --methodes moyenne moteur
    python3 -m simulateur --sans-jokers
"""

import argparse
import json
import multiprocessing
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import classement, donnees
from .modele import MODELES
from .partie import jouer
from .politique import Politique
from .strategies import STRATEGIES

METHODES = {**STRATEGIES, **MODELES}

SORTIE = Path("data/simulateur")


class _UneFois:
    """Garde les prévisions d'une saison : seules les décisions sont rejouées."""

    def __init__(self, prevision, saison):
        self.prevision, self.deja = prevision, {}
        self.nom = getattr(prevision, "nom", getattr(prevision, "__name__", "?"))
        if hasattr(prevision, "commencer"):
            prevision.commencer(saison)

    def __call__(self, vue, gws):
        if vue.gw not in self.deja:
            self.deja[vue.gw] = self.prevision(vue, gws)
        return self.deja[vue.gw]


def _une(x):
    """Une méthode, une saison, `parties` chemins possibles : on rend la moyenne."""
    saison, methode, jokers, examen, parties = x
    s = donnees.charger(saison, examen)
    prevision = _UneFois(METHODES[methode], s)
    ps = [jouer(s, Politique(prevision, jokers=jokers, variation=v))
          for v in range(parties)]
    points = np.mean([[j.points - j.cout for j in p.journees] for p in ps], axis=0)
    return {"saison": saison, "methode": methode, "total": float(points.sum()),
            "totaux": [p.total for p in ps], "points": points.tolist(),
            "couts": float(np.mean([sum(j.cout for j in p.journees) for p in ps])),
            "gws": [j.gw for j in ps[0].journees]}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="simulateur", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--saisons", nargs="+", default=list(donnees.SAISONS))
    ap.add_argument("--methodes", nargs="+", default=list(METHODES), choices=list(METHODES))
    ap.add_argument("--sans-jokers", action="store_true")
    ap.add_argument("--examen-final", action="store_true",
                    help=f"autorise {donnees.EXAMEN}, à n'utiliser qu'une fois")
    ap.add_argument("--parties", type=int, default=6,
                    help="chemins rejoués par saison, pour lisser la chance (6)")
    a = ap.parse_args(argv)
    donnees.telecharger(a.saisons, a.examen_final)
    taches = [(s, m, not a.sans_jokers, a.examen_final, a.parties)
              for m in a.methodes for s in a.saisons]
    t0 = time.time()
    # Un seul fil par processus, et des processus neufs : les bibliothèques de
    # calcul se bloquent quand on copie un processus qui a déjà des fils.
    os.environ["OMP_NUM_THREADS"] = "1"
    with ProcessPoolExecutor(os.cpu_count(), multiprocessing.get_context("spawn")) as ex:
        res = list(ex.map(_une, taches))
    SORTIE.mkdir(parents=True, exist_ok=True)
    nom = "sans-jokers" if a.sans_jokers else "avec-jokers"
    (SORTIE / f"resultats-{nom}.json").write_text(json.dumps(res))
    print(classement.tableau(res))
    if "moteur" in a.methodes:
        print("\nÉcart par journée contre le moteur (IC 90 %) :")
        for m in a.methodes:
            if m != "moteur":
                e, b, h, g, n = classement.comparer(res, m, "moteur")
                print(f"  {m:<20} {e:+.1f} ({b:+.1f} ; {h:+.1f}), {g}/{n} saisons")
    print(f"\n{len(res)} saisons jouées en {time.time() - t0:.0f} s.")
    return 0

