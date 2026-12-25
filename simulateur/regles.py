# -*- coding: utf-8 -*-
"""Règles FPL 2026/27 : remplacements, brassard, jokers, capital, transferts.

Fonctions pures, sans dépendance. Validées sur 640 équipes réelles
(`tests/test_regles.py`)."""

from typing import NamedTuple

GARDIEN, DEFENSEUR, MILIEU, ATTAQUANT = 1, 2, 3, 4
EFFECTIF = {GARDIEN: 2, DEFENSEUR: 5, MILIEU: 5, ATTAQUANT: 3}
MINIMUM_ONZE = {GARDIEN: 1, DEFENSEUR: 3, MILIEU: 2, ATTAQUANT: 1}
MAXIMUM_ONZE = {GARDIEN: 1, DEFENSEUR: 5, MILIEU: 5, ATTAQUANT: 3}
BUDGET = 1000                 # en dixièmes de million
MAX_PAR_CLUB = 3
MAX_TRANSFERTS = 5
COUT_TRANSFERT = 4
JOKERS = ("wildcard", "freehit", "bboost", "3xc")
FENETRES = ((1, 19), (20, 38))        # un jeu de quatre jokers par fenêtre


class Fiche(NamedTuple):
    """Ce qu'un joueur a fait dans une journée. `presence` > 0 s'il a joué
    (ou pris un carton depuis le banc, ce que FPL compte comme joué)."""
    poste: int
    points: int
    presence: int


ABSENT = Fiche(0, 0, 0)


def onze_valide(postes):
    return len(postes) == 11 and all(
        MINIMUM_ONZE[p] <= postes.count(p) <= MAXIMUM_ONZE[p] for p in EFFECTIF)


def onze_final(equipe, fiches):
    """Les onze après remplacements automatiques.

    `equipe` : 15 joueurs dans l'ordre, titulaires puis banc (gardien d'abord)."""
    onze, banc = list(equipe[:11]), list(equipe[11:])
    poste = {i: fiches[i].poste for i in equipe if i in fiches}
    joue = {i: i in fiches and fiches[i].presence > 0 for i in equipe}
    for rang, sortant in enumerate(onze):
        if joue[sortant]:
            continue
        for entrant in banc:
            if not joue[entrant]:
                continue
            essai = onze[:rang] + [entrant] + onze[rang + 1:]
            if onze_valide([poste.get(i, 0) for i in essai]):
                onze = essai
                banc.remove(entrant)
                break
    return onze


def points_equipe(equipe, capitaine, vice, fiches, joker=None):
    """Points de la journée, avant le coût des transferts."""
    onze = list(equipe) if joker == "bboost" else onze_final(equipe, fiches)
    f = lambda i: fiches.get(i, ABSENT)                       # noqa: E731
    porteur = capitaine if f(capitaine).presence > 0 else vice
    extra = f(porteur).points * (2 if joker == "3xc" else 1)
    return sum(f(i).points for i in onze) + extra


def prix_vente(achat, actuel):
    """On ne récupère que la moitié d'une hausse, arrondie vers le bas."""
    return achat + (actuel - achat) // 2 if actuel > achat else actuel


def cout_transferts(nombre, libres, joker=None):
    if joker in ("wildcard", "freehit"):
        return 0
    return COUT_TRANSFERT * max(0, nombre - libres)


def transferts_suivants(libres, nombre, joker=None):
    """Transferts gratuits de la journée suivante."""
    if joker in ("wildcard", "freehit"):
        return libres
    return min(MAX_TRANSFERTS, max(0, libres - nombre) + 1)


def fenetre(gw):
    return next(i for i, (a, b) in enumerate(FENETRES) if a <= gw <= b)
