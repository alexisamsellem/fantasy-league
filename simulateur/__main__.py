# -*- coding: utf-8 -*-
"""    python3 -m simulateur                          classement complet
    python3 -m simulateur --saisons 2023-24 --methodes moyenne moteur
    python3 -m simulateur --sans-jokers
"""

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import classement, donnees
from .partie import jouer
from .politique import Politique
from .strategies import STRATEGIES

SORTIE = Path("data/simulateur")


def _une(x):
    saison, methode, jokers, examen = x
    p = jouer(donnees.charger(saison, examen),
              Politique(STRATEGIES[methode], jokers=jokers))
    return {"saison": saison, "methode": methode, "total": p.total,
            "couts": sum(j.cout for j in p.journees),
            "transferts": sum(len(j.decision.entrants) for j in p.journees[1:]
                              if j.decision.joker not in ("wildcard", "freehit")),
            "gws": [j.gw for j in p.journees],
            "points": [j.points - j.cout for j in p.journees],
            "jokers": {j.decision.joker: j.gw for j in p.journees if j.decision.joker}}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="simulateur", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--saisons", nargs="+", default=list(donnees.SAISONS))
    ap.add_argument("--methodes", nargs="+", default=list(STRATEGIES), choices=list(STRATEGIES))
    ap.add_argument("--sans-jokers", action="store_true")
    ap.add_argument("--examen-final", action="store_true",
                    help=f"autorise {donnees.EXAMEN}, à n'utiliser qu'une fois")
    a = ap.parse_args(argv)
    donnees.telecharger(a.saisons, a.examen_final)
    taches = [(s, m, not a.sans_jokers, a.examen_final)
              for m in a.methodes for s in a.saisons]
    t0 = time.time()
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        res = list(ex.map(_une, taches))
    SORTIE.mkdir(parents=True, exist_ok=True)
    nom = "sans-jokers" if a.sans_jokers else "avec-jokers"
    (SORTIE / f"resultats-{nom}.json").write_text(json.dumps(res))
    print(classement.tableau(res))
    print(f"\n{len(res)} saisons jouées en {time.time() - t0:.0f} s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
