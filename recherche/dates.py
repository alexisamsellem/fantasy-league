# -*- coding: utf-8 -*-
"""Ce qu'on savait vraiment avant chaque deadline, de 2020-21 à 2025-26.

Données refaites par `python -m recherche.collecte_dates`. Règle unique : un
instantané ne sert que s'il est STRICTEMENT antérieur à la deadline moins `avance_h`
heures, 16 par défaut, l'ouverture du mail principal (fpl_advisor/envois.py). Les
numéros de joueurs et de clubs sont ceux de `simulateur.donnees`."""

import gzip
import json
from bisect import bisect_left
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from fpl_advisor import systeme

DOSSIER = Path(__file__).resolve().parent.parent / "data/recherche/dates"
SAISONS = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26")
AVANCE_MAIL = 16                         # heures entre le mail principal et la deadline
CHAMPS = ("id", "code", "web_name", "team", "element_type", "status",
          "chance_of_playing_next_round", "chance_of_playing_this_round",
          "news", "news_added", "now_cost", "selected_by_percent",
          "transfers_in_event", "transfers_out_event", "ep_next", "ep_this",
          "penalties_order", "corners_and_indirect_freekicks_order",
          "direct_freekicks_order")


def _date(texte):
    d = datetime.fromisoformat(texte.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


@lru_cache(None)
def _deadlines():
    return {s: {int(g): _date(t) for g, t in d.items()}
            for s, d in json.loads((DOSSIER / "deadlines.json").read_text()).items()}


@lru_cache(None)
def _versions(genre, saison):
    """(instants, versions) triés, sans les convertir plus que nécessaire."""
    with gzip.open(DOSSIER / f"{genre}-{saison}.json.gz", "rt", encoding="utf-8") as fh:
        v = json.load(fh)
    return [_date(e["instant"]) for e in v], v


def _derniere(genre, saison, gw, avance_h):
    if not avance_h >= 0:
        raise ValueError("avance_h négatif : ce serait lire après la deadline")
    limite = deadline(saison, gw) - timedelta(hours=avance_h)
    instants, versions = _versions(genre, saison)
    k = bisect_left(instants, limite)        # tout ce qui précède k est < limite
    return (instants[k - 1], versions[k - 1]) if k else (None, None)


def deadline(saison, gw):
    """Heure limite officielle de la journée (UTC)."""
    return _deadlines()[saison][gw]


def etat_joueurs(saison, gw, avance_h=AVANCE_MAIL):
    """Dernier instantané avant deadline − avance_h, ou None s'il n'y en a pas.

    {"age_jours", "instant", "source", "perime", "joueurs": {id: {champ: valeur}}}.
    `age_jours` se compte jusqu'à la deadline, avance comprise.
    `perime` : pris avant la deadline précédente ; `chance_of_playing_next_round`
    y parle donc d'une journée antérieure à `gw`."""
    quand, v = _derniere("etats", saison, gw, avance_h)
    if v is None:
        return None
    limite = deadline(saison, gw)
    precedente = _deadlines()[saison].get(gw - 1)
    return {"age_jours": (limite - quand).total_seconds() / 86400,
            "instant": quand, "source": v["source"],
            "perime": bool(precedente and quand < precedente),
            "joueurs": {j[0]: dict(zip(CHAMPS, j)) for j in v["joueurs"]}}


def calendrier_connu(saison, gw, avance_h=AVANCE_MAIL):
    """{journée >= gw: [(domicile, extérieur)]} tel qu'affiché avant deadline − avance_h."""
    _, v = _derniere("calendriers", saison, gw, avance_h)
    if v is None:
        return None
    return {int(g): [tuple(m) for m in ms]
            for g, ms in sorted(v["matchs"].items(), key=lambda x: int(x[0])) if int(g) >= gw}


def matchs_sans_date(saison, gw, avance_h=AVANCE_MAIL):
    """Matchs reportés, sans journée à cette date : les futures journées doubles."""
    _, v = _derniere("calendriers", saison, gw, avance_h)
    return None if v is None else [tuple(m) for m in v["sans_date"]]


def age_calendrier(saison, gw, avance_h=AVANCE_MAIL):
    """Âge en jours du calendrier rendu par `calendrier_connu`."""
    quand, v = _derniere("calendriers", saison, gw, avance_h)
    return None if v is None else (deadline(saison, gw) - quand).total_seconds() / 86400


class _Presences(dict):
    """{joueur: [probabilité par journée]} ; un joueur sans fiche vaut 1 partout."""

    def __init__(self, n):
        super().__init__()
        self.n = n

    def __missing__(self, joueur):
        return [1] * self.n

    def get(self, joueur, defaut=None):
        return self[joueur] if joueur in self or defaut is None else defaut


def presence(saison, gw, gws, avance_h=AVANCE_MAIL):
    """Probabilité d'être disponible à chaque journée de `gws`, selon la règle des mails.

    `gws` commence par `gw`. Les deadlines à venir sont celles affichées dans
    l'instantané ; quand la source ne les donne pas (2020-21), les définitives."""
    gws = list(gws)
    if not gws or gws[0] != gw:
        raise ValueError("gws doit commencer par gw : la chance annoncée parle de gw")
    out = _Presences(len(gws))
    _, v = _derniere("etats", saison, gw, avance_h)
    if v is None:
        return out
    connues = v.get("deadlines") or {}
    dates = {g: connues.get(str(g)) or deadline(saison, g).isoformat() for g in gws}
    for j in v["joueurs"]:
        out[j[0]] = systeme.presence(dict(zip(CHAMPS, j)), dates)
    return out
