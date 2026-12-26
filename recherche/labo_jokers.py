# -*- coding: utf-8 -*-
"""Atelier de la famille jokers : mesures HORS juge. Ne donne aucun verdict.

    OMP_NUM_THREADS=1 python3 -m recherche.labo_jokers        prépare les prévisions

Garde sur disque les prévisions du champion pour toutes les journées à venir (au-delà de
cinq, la variable « horizon » est bloquée à 4), en calendrier normal et caché."""

import importlib.util
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from recherche import dates, guichet
from recherche.calendrier_cache import SaisonVoilee, calendriers

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "data/recherche/labo-jokers"


def module(chemin, nom="essai_labo"):
    spec = importlib.util.spec_from_file_location(nom, chemin)
    m = importlib.util.module_from_spec(spec)
    sys.modules[nom] = m
    spec.loader.exec_module(m)
    return m


def saison(nom, voile):
    s = guichet.charger(nom)
    return SaisonVoilee(s, calendriers(s)[0]) if voile else s


def preparer(nom):
    C = module(RACINE / "recherche/champion.py", "champion_labo")
    s = saison(nom, False)
    p = C.Previsions(s)
    for voile in (False, True):
        x = saison(nom, voile)
        out = {}
        for gw in x.gws:
            vue = x.vue(gw)
            gws = [g for g in range(gw, 39) if g in vue.calendrier]
            cles, X = C.variables(vue, gws)
            X[:, C.NOMS.index("horizon")] = np.minimum(X[:, C.NOMS.index("horizon")], 4)
            X = np.asfortranarray(X)
            y = np.mean([m.predict(X) for m in p.modeles], axis=0)
            pos, col = {i: k for k, i in enumerate(vue.joueurs)}, {g: k for k, g in enumerate(gws)}
            E = np.zeros((len(pos), len(gws)))
            for (i, g), v in zip(cles, y):
                E[pos[i], col[g]] = v * vue.nombre_matchs(i, g)
            pr = dates.presence(nom, gw, gws)
            E *= np.array([pr[i] for i in vue.joueurs], float)
            out[gw] = (list(vue.joueurs), gws, E)
        with open(DOSSIER / f"prev-{nom}-{int(voile)}.pkl", "wb") as f:
            pickle.dump(out, f)
    return nom


def previsions(nom, voile):
    with open(DOSSIER / f"prev-{nom}-{int(voile)}.pkl", "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex:
        for n in ex.map(preparer, guichet.JOUABLES):
            print(n, flush=True)
