# -*- coding: utf-8 -*-
"""La saison en cours, lue dans un snapshot du conseiller, au format du simulateur.

Exige un snapshot collecté avec l'historique des joueurs (`--with-history`)."""

import json
import re
from pathlib import Path

from fpl_advisor.forecasting.priors import load_team_reference
from fpl_advisor.scoring import DEFCON_POINTS, DEFCON_THRESHOLD

from .donnees import Match, Saison

REFERENCE = Path("reference/team_priors.csv")


def disponibilite(statut, chance=None, nouvelles=""):
    """P(disponible) d'après le statut officiel. 1 si rien n'est signalé."""
    if statut == "a":
        return 1.0
    if chance is None:
        m = re.search(r"(\d+)% chance", nouvelles or "")
        chance = int(m[1]) if m else (50 if statut == "d" else 0)
    return chance / 100


def charger(dossier, reference=REFERENCE, garder=()):
    """(Saison, prochaine journée, {joueur: disponibilité}).

    Les joueurs partis du championnat sont écartés, sauf ceux de `garder` : il
    faut bien pouvoir vendre un joueur détenu qui vient de partir."""
    dossier = Path(dossier)
    lire = lambda n: json.loads((dossier / f"{n}.json").read_text(encoding="utf-8"))  # noqa: E731
    boot, calendrier = lire("bootstrap-static"), lire("fixtures")
    gw = next(e["id"] for e in boot["events"] if e["is_next"])
    s = Saison(nom="en-cours", clubs={t["id"]: t["name"] for t in boot["teams"]})
    matchs = {f["id"]: f for f in calendrier if f["event"]}
    s.matchs = [Match(f["event"], f["team_h"], f["team_a"],
                      f["team_h_score"] or 0, f["team_a_score"] or 0)
                for f in matchs.values()]
    ref = load_team_reference(reference, boot["teams"]) or {}
    s.clubs_precedents = {c: (r["gf90"], r["ga90"], 1) for c, r in ref.items()
                          if not r["promoted"]}
    managers = boot.get("total_players") or 1
    # Le modèle a appris avec la saison juste avant, jamais une plus ancienne.
    an = int((boot["events"][0].get("deadline_time") or "0000")[:4])
    derniere = f"{an - 1}/{an % 100:02d}"
    dispo = {}
    for e in boot["elements"]:
        i, poste = e["id"], e["element_type"]
        if poste not in (1, 2, 3, 4) or (e["status"] == "u" and i not in garder):
            continue
        s.postes[i], s.noms[i], s.codes[i] = poste, e["web_name"], e["code"]
        dispo[i] = disponibilite(e["status"], e["chance_of_playing_next_round"], e["news"])
        fiche = lire(f"element-summary-{i}")
        for h in fiche["history"]:
            f = matchs[h["fixture"]]
            l = s.lignes.setdefault(h["round"], {}).setdefault(
                i, _ligne(f["team_h"] if h["was_home"] else f["team_a"], h["value"],
                          h["selected"], h["transfers_in"], h["transfers_out"]))
            l["matchs"] += 1
            for cle, col in (("minutes", "minutes"), ("points", "total_points"),
                             ("buts", "goals_scored"), ("passes", "assists"),
                             ("bonus", "bonus"), ("jaunes", "yellow_cards"),
                             ("arrets", "saves"), ("bps", "bps"), ("titulaire", "starts"),
                             ("menace", "threat"), ("creation", "creativity"),
                             ("xg", "expected_goals"), ("xa", "expected_assists")):
                l[cle] += float(h[col] or 0)
            l["cartons"] += h["yellow_cards"] + h["red_cards"]
            seuil = DEFCON_THRESHOLD.get(poste)
            if seuil and h.get("defensive_contribution", 0) >= seuil:
                l["defcon"] += DEFCON_POINTS
        s.lignes.setdefault(gw, {})[i] = _ligne(
            e["team"], e["now_cost"], float(e["selected_by_percent"]) / 100 * managers,
            e["transfers_in_event"], e["transfers_out_event"])
        p = next((p for p in fiche["history_past"] if p["season_name"] == derniere), None)
        if p:
            s.precedente[i] = {
                "minutes": float(p["minutes"]), "points": float(p["total_points"]),
                "bonus": float(p["bonus"]), "xg": float(p.get("expected_goals") or 0),
                "xa": float(p.get("expected_assists") or 0),
                "titulaire": float(p.get("starts") or 0)}
    return s, gw, dispo


def _ligne(club, prix, selection, achats, ventes):
    return {"club": club, "matchs": 0, "prix": prix, "selection": selection,
            "achats": achats, "ventes": ventes, "a_xg": True, "minutes": 0, "points": 0,
            "cartons": 0, "buts": 0, "passes": 0, "xg": 0.0, "xa": 0.0, "bonus": 0,
            "jaunes": 0, "arrets": 0, "titulaire": 0, "menace": 0.0, "creation": 0.0,
            "bps": 0, "defcon": 0}
