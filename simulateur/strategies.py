# -*- coding: utf-8 -*-
"""Les méthodes à comparer. Chacune rend {joueur: [points prévus par journée]}.

Les méthodes simples sont volontairement bêtes : un modèle qui ne les bat pas
ne mérite pas d'exister."""

import random

import numpy as np

APPARITIONS_PRIOR = 6          # la saison passée vaut 6 journées


def _etaler(vue, gws, par_match):
    """Même note à chaque match : 0 si le club se repose, double s'il joue deux fois."""
    return {i: [v * vue.nombre_matchs(i, g) for g in gws] for i, v in par_match.items()}


def _precedente(vue, i):
    """Points par match de la saison passée (0 si le joueur est nouveau)."""
    return vue.saison_precedente.get(i, {}).get("points", 0) / 38


def hasard(vue, gws):
    """Au hasard parmi ceux qui ont joué la journée d'avant."""
    r = random.Random(f"{vue.saison}-{vue.gw}")
    avant = vue.passe[max(vue.passe)] if vue.passe else {}
    return _etaler(vue, gws, {
        i: r.random() * (1 if not avant or avant.get(i, {}).get("minutes") else .1)
        for i in vue.joueurs})


def prix(vue, gws):
    return _etaler(vue, gws, {i: vue.prix[i] / 20 for i in vue.joueurs})


def popularite(vue, gws):
    """Suivre la foule : les joueurs les plus possédés."""
    total = sum(vue.selection.values()) / 15 or 1
    return _etaler(vue, gws, {i: 1 + 6 * (vue.selection[i] / total) ** .5
                              for i in vue.joueurs})


def _moyenne(vue, i, gws_passees, prior):
    pts = n = 0
    for g in gws_passees:
        l = vue.passe[g].get(i)
        if l:
            pts, n = pts + l["points"], n + l["matchs"]
    return (pts + prior * _precedente(vue, i)) / (n + prior) if n + prior else 0.0


def forme(vue, gws):
    """Moyenne des 5 dernières journées."""
    dernieres = sorted(vue.passe)[-5:]
    return _etaler(vue, gws, {i: _moyenne(vue, i, dernieres, 0 if vue.passe else 1)
                              for i in vue.joueurs})


def moyenne(vue, gws):
    """Moyenne de la saison, mélangée à la saison passée."""
    return _etaler(vue, gws, {i: _moyenne(vue, i, vue.passe, APPARITIONS_PRIOR)
                              for i in vue.joueurs})


class Devin:
    """TRICHEUR : lit les vrais points à venir. Mesure le plafond du simulateur."""
    nom = "devin"

    def commencer(self, saison):
        self.lignes = saison.lignes

    def __call__(self, vue, gws):
        return {i: np.array([self.lignes.get(g, {}).get(i, {}).get("points", 0)
                             for g in gws], float) for i in vue.joueurs}


def _moteurs():
    from .moteur_actuel import MoteurActuel
    return {"moteur": MoteurActuel(), "moteur-avant-A14": MoteurActuel(saison_en_cours=False)}


STRATEGIES = {"hasard": hasard, "prix": prix, "popularite": popularite,
              "forme": forme, "moyenne": moyenne, "devin": Devin(), **_moteurs()}
