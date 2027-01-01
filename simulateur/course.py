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
from .modele import HORIZON, MODELES, _garde
from .partie import jouer
from .politique import Politique
from .strategies import STRATEGIES

METHODES = {**STRATEGIES, **MODELES}
# Façons de décider, à prévisions égales.
POLITIQUES = {
    "simple": (Politique, {}),
    # La règle des mails actuels : un échange au plus, seuil de +2 points sur
    # trois journées, jamais de transfert payant.
    "mails": (Politique, {"horizon": 3, "actualisation": 1.0, "valeur_transfert": 2.0,
                          "max_transferts": 1, "max_payants": 0}),
}

SORTIE = Path("data/simulateur")


class _UneFois:
    """Garde les prévisions d'une saison : seules les décisions sont rejouées."""

    def __init__(self, prevision, saison):
        self.prevision, self.deja = prevision, {}
        self.nom = getattr(prevision, "nom", getattr(prevision, "__name__", "?"))
        if self.nom in MODELES:          # longues à calculer, gardées sur disque
            cache = "" if saison.preavis is None else f"-p{saison.preavis}"
            self.deja = _garde(f"previsions-{self.nom}-{saison.nom}{cache}",
                               lambda: self._toutes(saison))
        elif hasattr(prevision, "commencer"):
            prevision.commencer(saison)

    def _toutes(self, saison):
        self.prevision.commencer(saison)
        out = {}
        for gw in saison.gws:
            vue = saison.vue(gw)
            gws = [g for g in range(gw, gw + HORIZON) if g in vue.calendrier]
            out[gw] = self.prevision(vue, gws)
        return out

    def __call__(self, vue, gws):
        if vue.gw not in self.deja:
            self.deja[vue.gw] = self.prevision(vue, gws)
        return {i: p[:len(gws)] for i, p in self.deja[vue.gw].items()}


def _une(x):
    """Une méthode, une saison, `parties` chemins possibles : on rend la moyenne."""
    saison, methode, politique, jokers, examen, parties, preavis = x
    classe, reglages = POLITIQUES[politique]
    s = donnees.charger(saison, examen)
    s.preavis = preavis
    prevision = _UneFois(METHODES[methode], s)
    ps = [jouer(s, classe(prevision, jokers=jokers, variation=v, **reglages))
          for v in range(parties)]
    points = np.mean([[j.points - j.cout for j in p.journees] for p in ps], axis=0)
    return {"saison": saison, "methode": methode + ("" if politique == "simple" else f"/{politique}"),
            "total": float(points.sum()),
            "totaux": [p.total for p in ps], "points": points.tolist(),
            "couts": float(np.mean([sum(j.cout for j in p.journees) for p in ps])),
            "gws": [j.gw for j in ps[0].journees]}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="simulateur", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--saisons", nargs="+", default=list(donnees.SAISONS))
    ap.add_argument("--methodes", nargs="+", default=list(METHODES), choices=list(METHODES))
    ap.add_argument("--politiques", nargs="+", default=["simple"], choices=list(POLITIQUES),
                    help="façons de décider à comparer")
    ap.add_argument("--reference", default="moteur", help="seconde méthode de référence")
    ap.add_argument("--sans-jokers", action="store_true")
    ap.add_argument("--examen-final", action="store_true",
                    help=f"autorise {donnees.EXAMEN}, à n'utiliser qu'une fois")
    ap.add_argument("--parties", type=int, default=6,
                    help="chemins rejoués par saison, pour lisser la chance (6)")
    ap.add_argument("--doubles-cachees", type=int, metavar="N",
                    help="n'afficher un match déplacé que N journées avant (réaliste : 4)")
    a = ap.parse_args(argv)
    donnees.telecharger(a.saisons, a.examen_final)
    taches = [(s, m, p, not a.sans_jokers, a.examen_final, a.parties, a.doubles_cachees)
              for m in a.methodes for p in a.politiques for s in a.saisons]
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
    noms = list(dict.fromkeys(r["methode"] for r in res))
    if a.reference in noms:
        print(f"\nÉcart par journée contre {a.reference} (IC 90 %) :")
        for m in noms:
            if m != a.reference:
                e, b, h, g, n = classement.comparer(res, m, a.reference)
                print(f"  {m:<28} {e:+.1f} ({b:+.1f} ; {h:+.1f}), {g}/{n} saisons")
    print(f"\n{len(res)} saisons jouées en {time.time() - t0:.0f} s.")
    return 0

