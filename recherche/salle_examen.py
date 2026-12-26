# -*- coding: utf-8 -*-
"""La salle d'examen : UN processus joue UNE saison avec UN fichier, comme `recherche.bac`.

Lancé par `recherche/examen.py`. Les portes, la façade, le brouillage anti-fuite et le déroulé
sont ceux du juge (`bac.lancer`, `guichet.surveiller`), non modifiés. Seule change la source :

  cachee      une saison de l'examen, par `saisons_cachees.charger`. Une seule ligne du dépôt
              la charge pour de vrai, et seulement si l'examen a été ouvert dans les formes ;
  depouillee  une saison connue, privée de ce qui manque dans les saisons cachées.

Rien n'est noté ici. Une erreur ne sort que masquée : type, lignes de code, aucun chiffre."""

import calendar
import csv
import json
import re
import resource
import sys
import traceback
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from fpl_advisor import systeme
from recherche import bac, dates, donnees_examen, guichet, marche, saisons_cachees
from simulateur import donnees

RACINE = Path(__file__).resolve().parent.parent
TENTATIVES = RACINE / "recherche/examen_tentatives.jsonl"
PHRASE = "je passe l'examen, une seule fois, avec {}"
TIREURS = [dates.CHAMPS.index(c) for c in ("penalties_order", "corners_and_indirect_freekicks_order",
                                           "direct_freekicks_order")]


# ------------------------------------------------------ une saison connue, dépouillée ----

def _sans(chemin_lu, chemin_ecrit, fichier):
    """Ne garde que les colonnes que l'archive avait déjà en 2019-20."""
    modele = RACINE / donnees.DOSSIER / f"2019-20-{fichier}"
    with open(modele, newline="", encoding="utf-8") as fh:
        connues = set(next(csv.reader(fh)))
    lignes = saisons_cachees.lire(chemin_lu)
    garde = [c for c in lignes[0] if c in connues]
    saisons_cachees._ecrire(chemin_ecrit, [{c: l[c] for c in garde} for l in lignes])


def depouiller(saison, sortie):
    """Écrit dans `sortie` les fichiers d'une saison connue, tels que l'archive les aurait
    laissés en 2016-20 : le calendrier et les clubs sont refaits par `saisons_cachees`."""
    if saison not in guichet.JOUABLES:
        raise ValueError(f"{saison} : la répétition ne prend que des saisons connues")
    sortie = Path(sortie)
    brut = sortie / "brut"
    brut.mkdir(parents=True, exist_ok=True)
    archives, avant = RACINE / donnees.DOSSIER, donnees.saison_avant(saison)
    for f in ("merged_gw.csv", "players_raw.csv"):
        _sans(archives / f"{saison}-{f}", brut / f"{saison}-{f}", f)
    # `reconstruire` tire les postes de l'archive des joueurs et refuse les lignes sans joueur.
    joueurs = {r["id"]: r for r in saisons_cachees.lire(brut / f"{saison}-players_raw.csv")
               if r["element_type"] in saisons_cachees.POSTES}
    for f, cle in (("merged_gw.csv", "element"), ("players_raw.csv", "id")):
        lignes = [r for r in saisons_cachees.lire(brut / f"{saison}-{f}") if r[cle] in joueurs]
        saisons_cachees._ecrire(brut / f"{saison}-{f}", lignes)
    with open(brut / "master_team_list.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(("season", "team", "team_name"))
        w.writerows((saison, t["id"], t["name"]) for t in saisons_cachees.lire(archives / f"{saison}-teams.csv"))
    saisons_cachees.reconstruire(saison, brut, sortie)
    _sans(archives / f"{avant}-players_raw.csv", sortie / f"{avant}-players_raw.csv", "players_raw.csv")
    for f in ("fixtures.csv", "teams.csv"):       # le bilan des clubs de la saison d'avant
        (sortie / f"{avant}-{f}").write_bytes((archives / f"{avant}-{f}").read_bytes())


# ------------------------------------------------------------------- charger ----

def ouvert(permis):
    """L'examen a-t-il été ouvert dans les formes, avec ce candidat, et pas encore fermé ?"""
    if not isinstance(permis, dict) or not TENTATIVES.exists():
        return False
    derniere = json.loads(TENTATIVES.read_text(encoding="utf-8").splitlines()[-1])
    return (derniere.get("etape") == "ouvert" and derniere.get("candidat") == permis.get("candidat")
            and permis.get("phrase") == PHRASE.format(str(permis.get("candidat"))[:12]))


def charger(saison, source, permis=None):
    """La saison à jouer ou à noter."""
    genre = source["genre"]
    if genre == "depouillee":
        donnees._autoriser = lambda *a: None      # 2025-26 est ouverte à la recherche
        return saisons_cachees.charger_depuis(source["dossier"], saison)
    if genre == "intacte" and saison in guichet.JOUABLES:
        return guichet._charger(saison, True)
    if genre != "cachee":
        raise ValueError(f"source inconnue pour {saison} : {genre}")
    if not ouvert(permis):
        raise PermissionError(f"{saison} : l'examen n'est pas ouvert")
    return saisons_cachees.charger(saison, examen=True)


# ------------------------------------------------------- blessés, calendriers, cotes ----

class _Datetime(datetime):
    """« Expected back 29 Feb » (2020) arrête la règle des mails, qui essaie aussi 2019 et 2021.
    Ces années-là, le 29 février devient le 1er mars ; l'année retenue, la plus proche, est juste."""

    def __new__(cls, an, mois, jour, *reste, **k):
        if (mois, jour) == (2, 29) and not calendar.isleap(an):
            mois, jour = 3, 1
        return super().__new__(cls, an, mois, jour, *reste, **k)


def _sans_tireurs(releve):
    joueurs = [[None if k in TIREURS else x for k, x in enumerate(j)] for j in releve["joueurs"]]
    return {**{k: v for k, v in releve.items() if k != "deadlines"}, "joueurs": joueurs}


def brancher(saison, source):
    """Dit à `dates` et `marche` ce qui existait pour `saison`. Les autres saisons ne changent
    pas. À appeler avant `guichet.surveiller`, qui pose ses gardes par-dessus."""
    if source["genre"] == "intacte":
        return
    systeme.datetime = _Datetime
    versions, cotes, limites = dates._versions, marche._cotes, dates._deadlines
    cachee = source["genre"] == "cachee"
    avec = {"blesses": saison in donnees_examen.BLESSES, "calendrier": saison in donnees_examen.CALENDRIERS,
            "cotes": True} if cachee else source
    if cachee:
        dossier, dossier_cotes = donnees_examen.DOSSIER / "dates", donnees_examen.DOSSIER / "cotes"
        propres = {int(g): dates._date(t)
                   for g, t in json.loads((dossier / "deadlines.json").read_text())[saison].items()}

        def _deadlines():
            return {**limites(), saison: propres}
        dates._deadlines = _deadlines
        lire_cotes = lambda: marche.lire(dossier_cotes / f"avant-match-{saison}.csv")   # noqa: E731
    else:
        lire_cotes = lambda: cotes(saison)                                              # noqa: E731

    @lru_cache(None)
    def _versions(genre, s):
        if s != saison:
            return versions(genre, s)
        if not avec["blesses" if genre == "etats" else "calendrier"]:
            return [], []
        if cachee:
            v = donnees_examen.lire_gz(dossier / f"{genre}-{saison}.json.gz")
        else:                            # la seule source d'avant 2020 : l'archive, une fois par semaine
            v = [e for e in versions(genre, s)[1] if e["source"] == "vaastav"]
        if genre == "etats":
            v = [_sans_tireurs(e) for e in v]
        return [dates._date(e["instant"]) for e in v], v

    @lru_cache(None)
    def _cotes(s):
        return cotes(s) if s != saison else lire_cotes() if avec["cotes"] else []
    dates._versions, marche._cotes = _versions, _cotes
    autres = tuple(s for s in dates.SAISONS if s != saison)
    dates.SAISONS = autres + (saison,) if avec["blesses"] else autres


# ------------------------------------------------------------------ les erreurs ----

def masquer(texte):
    """Une erreur peut citer une donnée : plus aucun chiffre, et pas de roman."""
    return re.sub(r"\d", "#", str(texte))[:300]


def decrire(e):
    """(résumé, trace) sans donnée : le nom de l'erreur et les lignes de code traversées."""
    lignes = [f"  {Path(c.filename).name}:{c.lineno} {c.name} : {(c.line or '').strip()}"
              for c in traceback.extract_tb(e.__traceback__)]
    return f"{type(e).__name__} : {masquer(e)}", "\n".join(lignes[-12:])


# ---------------------------------------------------------------------- le jeu ----

def lancer(c):
    """`c` : comme `bac.lancer`, plus `source`, `permis` et `apprendre` (saisons permises)."""
    # Donnée une fois, puis oubliée : le test anti-fuite fausse la saison, et la vraie ne doit
    # pas rester en mémoire, où un fichier pourrait la retrouver.
    boite = [charger(c["saison"], c["source"], c.get("permis"))]
    guichet.charger_jouee = lambda saison: boite.pop()
    brancher(c["saison"], c["source"])
    # Entraînement : les saisons annoncées, jamais la jouée (refus du guichet) ni une autre cachée.
    guichet.JOUABLES = tuple(dict.fromkeys((*c["apprendre"], c["saison"])))
    return bac.lancer(c)


def main(argv=None):
    c = json.loads((argv or sys.argv[1:])[0])
    try:
        out = lancer(c)
    except BaseException as e:                     # noqa: BLE001 — masquée, puis rendue
        with guichet._confiance():
            erreur, trace = decrire(e)
        out = {"erreur": erreur, "fuite": isinstance(e, guichet.Fuite), "trace": trace}
    u = resource.getrusage(resource.RUSAGE_SELF)
    out.update(cpu=u.ru_utime + u.ru_stime, memoire=u.ru_maxrss * 1024)
    with guichet._confiance():
        Path(c["sortie"]).write_text(json.dumps(out))
    return 1 if "erreur" in out else 0


if __name__ == "__main__":
    # Par le module importé et non `__main__` : le guichet referme aussi ses fonctions.
    from recherche import salle_examen
    sys.exit(salle_examen.main())
