# -*- coding: utf-8 -*-
"""Déroule une saison, journée par journée, et refuse toute décision illégale."""

from collections import Counter
from dataclasses import dataclass, field

from . import regles
from .regles import Fiche


class DecisionIllegale(ValueError):
    pass


@dataclass
class Decision:
    entrants: list
    sortants: list
    equipe: list               # 15 joueurs : onze, puis banc (gardien d'abord)
    capitaine: int
    vice: int
    joker: str = None


@dataclass
class Etat:
    effectif: dict             # {joueur: prix d'achat}
    banque: int
    libres: int
    jokers: set


@dataclass
class Journee:
    gw: int
    points: int
    cout: int
    banque: int
    decision: Decision


@dataclass
class Partie:
    saison: str
    methode: str
    journees: list = field(default_factory=list)
    etats: dict = field(default_factory=dict)      # avant chaque journée

    @property
    def total(self):
        return sum(j.points - j.cout for j in self.journees)


def etat_initial():
    return Etat({}, regles.BUDGET, regles.MAX_TRANSFERTS,
                {(f, j) for f in range(len(regles.FENETRES)) for j in regles.JOKERS})


def _exiger(condition, message):
    if not condition:
        raise DecisionIllegale(message)


def appliquer(etat, d, vue):
    """(nouvel état, coût des transferts, banque de la journée)."""
    premiere = not etat.effectif
    if d.joker:
        _exiger((regles.fenetre(vue.gw), d.joker) in etat.jokers,
                f"joker déjà utilisé : {d.joker}")
        _exiger(not (premiere and d.joker in ("wildcard", "freehit")),
                "joker inutile avant la première journée")
    _exiger(len(d.entrants) == len(set(d.entrants)) and
            len(d.sortants) == len(set(d.sortants)), "transfert en double")
    _exiger(set(d.sortants) <= set(etat.effectif) and
            not set(d.entrants) & set(etat.effectif), "transfert incohérent avec l'effectif")
    banque = (etat.banque
              + sum(regles.prix_vente(etat.effectif[i], vue.prix[i]) for i in d.sortants)
              - sum(vue.prix[i] for i in d.entrants))
    _exiger(banque >= 0, "budget dépassé")
    effectif = {i: a for i, a in etat.effectif.items() if i not in d.sortants}
    effectif.update({i: vue.prix[i] for i in d.entrants})
    _exiger(sorted(effectif) == sorted(d.equipe), "l'équipe n'est pas l'effectif")
    _exiger(Counter(vue.poste[i] for i in effectif) == regles.EFFECTIF,
            "l'effectif ne respecte pas les postes")
    _exiger(max(Counter(vue.club[i] for i in effectif).values()) <= regles.MAX_PAR_CLUB,
            "plus de trois joueurs du même club")
    onze = d.equipe[:11]
    _exiger(regles.onze_valide([vue.poste[i] for i in onze]), "onze illégal")
    _exiger(vue.poste[d.equipe[11]] == regles.GARDIEN, "gardien remplaçant mal placé")
    _exiger(d.capitaine in onze and d.vice in onze and d.capitaine != d.vice,
            "capitaine et vice doivent être deux titulaires")
    jokers = etat.jokers - {(regles.fenetre(vue.gw), d.joker)}
    if premiere:
        return Etat(effectif, banque, 1, jokers), 0, banque
    n = len(d.entrants)
    cout = regles.cout_transferts(n, etat.libres, d.joker)
    libres = regles.transferts_suivants(etat.libres, n, d.joker)
    if d.joker == "freehit":                       # l'effectif d'avant revient
        return Etat(dict(etat.effectif), etat.banque, libres, jokers), 0, banque
    return Etat(effectif, banque, libres, jokers), cout, banque


def jouer(saison, politique, gws=None):
    etat = etat_initial()
    p = Partie(saison.nom, politique.nom)
    politique.commencer(saison)
    for gw in gws or saison.gws:
        vue = saison.vue(gw)
        p.etats[gw] = etat
        d = politique.decider(vue, etat)
        etat, cout, banque = appliquer(etat, d, vue)
        fiches = {i: Fiche(saison.postes[i], l["points"], l["minutes"] + l["cartons"])
                  for i in d.equipe if (l := saison.lignes[gw].get(i))}
        # Un joueur dont le club ne joue pas reste sur la feuille, à zéro.
        for i in d.equipe:
            fiches.setdefault(i, Fiche(saison.postes[i], 0, 0))
        p.journees.append(Journee(gw, regles.points_equipe(
            d.equipe, d.capitaine, d.vice, fiches, d.joker), cout, banque, d))
    return p
