# -*- coding: utf-8 -*-
"""Le marché (cotes) et Understat, vus depuis la deadline.

Données refaites par `python -m recherche.collecte_cotes` et
`python -m recherche.collecte_understat`. Identifiants de clubs et de joueurs :
ceux de `simulateur.donnees`. Les cotes de clôture ne sont jamais lues ici."""

from datetime import timedelta
from functools import lru_cache

from recherche.collecte_commun import SORTIE, calendrier, date_utc, lire

# Coup d'envoi + 3 h : match fini et chiffres publiés.
PUBLICATION = timedelta(hours=3)
ENTIERS = ("gw", "fixture", "club", "adversaire", "domicile", "joueur", "id_understat",
           "minutes", "donnee")
REELS = ("tirs", "xg", "xa", "npxg", "passes_cles", "xgchain", "xgbuildup", "buts",
         "passes_dec", "xg_pour", "xg_contre", "npxg_pour", "npxg_contre")


@lru_cache(None)
def _cotes(saison):
    return lire(SORTIE / f"cotes/avant-match-{saison}.csv")


def _a_temps(saison, gw, avance_h):
    """Lignes de cotes de la journée relevées `avance_h` heures avant la deadline.

    Le drapeau `connue_avant_deadline` porte la prudence des 48 h ; l'avance
    s'ajoute par-dessus."""
    lignes = [l for l in _cotes(saison)
              if int(l["gw"]) == gw and l["connue_avant_deadline"] == "1" and l["buts_dom"]]
    if not lignes:
        return []
    limite = _deadline(saison, gw) - timedelta(hours=avance_h)
    return [l for l in lignes if date_utc(l["releve_probable"]) < limite]


def buts_attendus(saison, gw, avance_h=16):
    """{(club_dom, club_ext): (buts dom, buts ext)} pour les cotes connues à temps.

    `avance_h` : heures entre la décision et la deadline (mail principal : 16)."""
    return {(int(l["club_dom"]), int(l["club_ext"])):
            (float(l["buts_dom"]), float(l["buts_ext"]))
            for l in _a_temps(saison, gw, avance_h)}


def proba_sans_but_encaisse(saison, gw, avance_h=16):
    """{(club_dom, club_ext): (P(dom n'encaisse pas), P(ext n'encaisse pas))}."""
    return {(int(l["club_dom"]), int(l["club_ext"])):
            (float(l["cs_dom"]), float(l["cs_ext"]))
            for l in _a_temps(saison, gw, avance_h)}


def _deadline(saison, gw):
    try:
        from recherche.dates import deadline
        return deadline(saison, gw)
    except (ImportError, OSError):
        departs = [m["coup_envoi"] for m in calendrier(saison)[1].values() if m["gw"] == gw]
        return min(departs) - timedelta(minutes=90) if departs else None
    except KeyError:
        return None                                  # journée hors saison


def _convertir(l):
    for c in ENTIERS:
        if c in l:
            l[c] = int(float(l[c])) if l[c] != "" else None
    for c in REELS:
        if c in l:
            l[c] = float(l[c]) if l[c] != "" else None
    l["coup_envoi"] = date_utc(l["coup_envoi"])
    return l


@lru_cache(None)
def _table(genre, saison):
    return tuple(_convertir(l) for l in lire(SORTIE / f"understat/{genre}-{saison}.csv"))


def _avant(genre, saison, jusqua_gw):
    limite = None if jusqua_gw is None else _deadline(saison, jusqua_gw)
    if limite is None and jusqua_gw is not None and jusqua_gw <= 1:
        return []
    return [dict(l) for l in _table(genre, saison)
            if limite is None or l["coup_envoi"] + PUBLICATION < limite]


def understat(saison, jusqua_gw):
    """Lignes joueur-match jouées avant la deadline de `jusqua_gw`.

    `jusqua_gw=None` (ou au-delà de la dernière journée) : toute la saison.
    `joueur` vaut None si l'Understat n'est pas relié. Valeur absente : None.
    `donnee == 0` : le joueur a joué mais Understat manque (2024-25 après le
    7 avril surtout) ; tous les chiffres, minutes comprises, valent None. Un
    zéro, lui, est un vrai zéro. Écarter ces lignes d'une moyenne."""
    return _avant("joueurs", saison, jusqua_gw)


def understat_equipes(saison, jusqua_gw):
    """xG pour/contre par équipe et par match, mêmes règles que `understat`."""
    return _avant("equipes", saison, jusqua_gw)
