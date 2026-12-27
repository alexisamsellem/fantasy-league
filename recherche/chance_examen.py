# -*- coding: utf-8 -*-
"""Quelle chance de réussir l'examen ? Une simulation, pas une promesse.

    python3 -m recherche.chance_examen --candidat VARIANTE.py [--part 1 0.75 0.5 0] [--sans-doute]

À lancer après `recherche.robustesse` : ne joue rien, relit les écarts par journée contre le système
en service sur 2020-26, en situation « sans » (2016-18) et « 2018-20 ». Un examen tiré au sort = deux
saisons de chaque, avec la règle entière et le même intervalle que `simulateur.classement`.

  - l'avantage moyen lui-même est mal connu : il est retiré à chaque examen (six saisons, c'est peu) ;
  - chaque saison s'en écarte autant que les six saisons mesurées diffèrent entre elles ;
  - dans la saison, on rejoue des blocs de quatre journées voisines.

`--part` : fraction de l'avantage mesuré qui est vraie. Le candidat a été choisi sur ces mêmes saisons :
son avance mesurée est en partie de la chance. `--sans-doute` avec `--part 0` : ce que l'examen
laisse passer si le candidat ne vaut pas mieux que le système en service."""

import argparse
from pathlib import Path

import numpy as np

from recherche import examen, robustesse
from recherche.guichet import JOUABLES
from simulateur.classement import moyennes_tirees

SITUATIONS = ("sans", "sans", "2018-20", "2018-20")


def ecarts(candidat, condition):
    """{saison: écart par journée, moyenne des douze parties}"""
    a, b = (robustesse.lire(m, f, condition, JOUABLES)["saisons"]
            for m, f in (("candidat", candidat), ("service", examen.SERVICE)))
    return [np.mean(a[s]["points"], 0) - np.mean(b[s]["points"], 0) for s in JOUABLES]


def simuler(mesures, part, tirages, r, douter=True):
    """[(réussi, plus de points, trois saisons, bas > 0)] ; `mesures` : écarts par situation."""
    # Un même candidat : le doute sur l'avantage et l'écart entre saisons sont mis en commun.
    moyennes = {c: np.array([e.mean() for e in v]) for c, v in mesures.items()}
    centre = {c: m.mean() for c, m in moyennes.items()}
    ecart = np.mean([m.std(ddof=1) for m in moyennes.values()])
    out = []
    for _ in range(tirages):
        doute = r.normal(0, ecart / np.sqrt(len(JOUABLES))) if douter else 0.0
        saisons = []
        for c in SITUATIONS:
            e = mesures[c][r.integers(len(JOUABLES))]
            debuts = r.integers(0, len(e), 10)
            bruit = (e - e.mean())[(debuts[:, None] + np.arange(4)).ravel()[:38] % len(e)]
            # Le hasard des blocs fait déjà varier la moyenne de la saison : on le retire du reste.
            seul = np.sqrt(max(ecart ** 2 - e.var() / 38, 0))
            saisons.append(bruit + part * centre[c] + doute + r.normal(0, seul))
        bas = np.quantile(moyennes_tirees(saisons, 1000), 0.05)
        t = [np.sum(s) for s in saisons]
        regles = (np.mean(t) > 0, sum(x > 0 for x in t) >= examen.SAISONS_A_GAGNER, bas > 0)
        out.append((all(regles), *regles))
    return np.mean(out, 0)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="recherche.chance_examen", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--candidat", type=Path, required=True)
    ap.add_argument("--part", type=float, nargs="+", default=[1.0, 0.75, 0.5, 0.0])
    ap.add_argument("--sans-doute", action="store_true", help="avantage moyen supposé connu exactement")
    ap.add_argument("--tirages", type=int, default=4000)
    a = ap.parse_args(argv)
    mesures = {c: ecarts(a.candidat, c) for c in dict.fromkeys(SITUATIONS)}
    for c, v in mesures.items():
        print(f"{c:<8} avantage par saison : " + "  ".join(f"{e.sum():+.0f}" for e in v)
              + f"   moyenne {np.mean([e.sum() for e in v]):+.0f}")
    print("\npart vraie   réussi   plus de points   3 saisons sur 4   bas > 0")
    for part in a.part:
        x = simuler(mesures, part, a.tirages, np.random.default_rng(0), not a.sans_doute)
        print(f"{part:>9.0%}  {x[0]:>7.0%}  {x[1]:>14.0%}  {x[2]:>16.0%}  {x[3]:>8.0%}")


if __name__ == "__main__":
    main()
