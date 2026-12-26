# -*- coding: utf-8 -*-
"""Outils communs aux collectes de cotes et d'Understat (lecture de l'archive FPL)."""

import csv
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
ARCHIVES = RACINE / "data/archives-fpl"
SORTIE = RACINE / "data/recherche"
SAISONS = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26")
AGENT = {"User-Agent": "Mozilla/5.0 (collecte-recherche)"}

# nom chez la source -> nom FPL (les autres noms sont identiques)
CLUBS = {
    "Man United": "Man Utd", "Tottenham": "Spurs", "Sheffield United": "Sheffield Utd",
    "Manchester City": "Man City", "Manchester United": "Man Utd",
    "Newcastle United": "Newcastle", "Nottingham Forest": "Nott'm Forest",
    "Wolverhampton Wanderers": "Wolves", "West Bromwich Albion": "West Brom",
}


def telecharger(url, chemin, rafraichir=False):
    chemin = Path(chemin)
    if rafraichir or not chemin.exists():
        chemin.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers=AGENT)
        with urllib.request.urlopen(req, timeout=180) as r:
            chemin.write_bytes(r.read())
    return chemin


def lire(chemin):
    with open(chemin, newline="", encoding="utf-8-sig", errors="replace") as fh:
        return list(csv.DictReader(fh))


def ecrire(chemin, lignes, champs=None):
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    champs = champs or list(lignes[0])
    with open(chemin, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, champs, extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)


def date_utc(texte):
    d = datetime.fromisoformat(texte.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def calendrier(saison):
    """(clubs {nom: id}, {(dom, ext): match}) d'après l'archive FPL."""
    clubs = {t["name"]: int(t["id"]) for t in lire(ARCHIVES / f"{saison}-teams.csv")}
    matchs = {}
    for f in lire(ARCHIVES / f"{saison}-fixtures.csv"):
        if not f["event"] or not f["kickoff_time"]:
            continue
        joue = f["team_h_score"] != ""
        matchs[(int(f["team_h"]), int(f["team_a"]))] = {
            "fixture": int(f["id"]), "gw": int(float(f["event"])),
            "coup_envoi": date_utc(f["kickoff_time"]),
            "buts_dom": int(float(f["team_h_score"])) if joue else None,
            "buts_ext": int(float(f["team_a_score"])) if joue else None}
    return clubs, matchs


def club_id(clubs, nom):
    return clubs.get(CLUBS.get(nom, nom))
