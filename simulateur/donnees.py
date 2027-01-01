# -*- coding: utf-8 -*-
"""Archives publiques des saisons passées, et la vue sans avenir.

Source : https://github.com/vaastav/Fantasy-Premier-League (données FPL
publiques). Rien n'est versé au dépôt : les fichiers vont dans `data/`, ignoré
par Git, et `empreintes.json` permet de voir si la source a changé."""

import csv
import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

SOURCE = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data"
FICHIERS = ("gws/merged_gw.csv", "players_raw.csv", "fixtures.csv", "teams.csv")
DOSSIER = Path("data/archives-fpl")
EMPREINTES = Path(__file__).with_name("empreintes.json")
SAISONS = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25")
EXAMEN = "2025-26"                       # réservée à l'examen final
POSTES = {"GK": 1, "GKP": 1, "DEF": 2, "MID": 3, "FWD": 4}


class Match(NamedTuple):
    gw: int
    domicile: int
    exterieur: int
    buts_dom: int
    buts_ext: int


@dataclass
class Vue:
    """Tout ce qu'une stratégie a le droit de savoir avant la deadline."""
    saison: str
    gw: int
    joueurs: list
    poste: dict
    noms: dict
    club: dict                 # club connu à cette date
    prix: dict
    selection: dict            # nombre de managers, connu à la deadline
    achats: dict               # transferts entrants avant cette deadline
    ventes: dict
    passe: dict                # {gw jouée: {joueur: ligne}}
    resultats: list            # matchs déjà joués
    calendrier: dict           # {gw à venir: [(domicile, extérieur)]}
    saison_precedente: dict    # {joueur: cumul}
    clubs: dict
    clubs_precedents: dict     # {club: (buts pour, contre, matchs)} ou absent

    def nombre_matchs(self, joueur, gw):
        c = self.club[joueur]
        return sum(c in m for m in self.calendrier.get(gw, ()))


@dataclass
class Saison:
    nom: str
    clubs: dict
    postes: dict = field(default_factory=dict)
    noms: dict = field(default_factory=dict)
    codes: dict = field(default_factory=dict)
    lignes: dict = field(default_factory=dict)     # {gw: {joueur: ligne}}
    matchs: list = field(default_factory=list)
    precedente: dict = field(default_factory=dict)
    clubs_precedents: dict = field(default_factory=dict)
    origines: dict = field(default_factory=dict)   # {(domicile, extérieur): journée d'août}
    preavis: int = None        # journées ; None : calendrier final, connu dès août

    @property
    def gws(self):
        return sorted(self.lignes)

    def _affichee(self, m, gw):
        """La journée où FPL affichait ce match avant la deadline de `gw`."""
        avant = self.origines.get((m.domicile, m.exterieur), m.gw)
        if self.preavis is None or avant == m.gw or m.gw - gw <= self.preavis:
            return m.gw
        # Déplacé plus tard : encore à son ancienne date, ou sans date.
        return avant if avant - gw > self.preavis and avant in self.lignes else None

    def vue(self, gw):
        """Le monde juste avant la deadline de `gw`."""
        club, prix, selection = {}, {}, {}
        jour = self.lignes.get(gw, {})
        for g in (g for g in self.gws if g <= gw):
            for i, l in self.lignes[g].items():
                club[i], prix[i], selection[i] = l["club"], l["prix"], l["selection"]
        cal = {}
        for m in self.matchs:
            if m.gw >= gw and (g := self._affichee(m, gw)):
                cal.setdefault(g, []).append((m.domicile, m.exterieur))
        return Vue(
            saison=self.nom, gw=gw, joueurs=sorted(prix), poste=self.postes,
            noms=self.noms, club=club, prix=prix, selection=selection,
            achats={i: l["achats"] for i, l in jour.items()},
            ventes={i: l["ventes"] for i, l in jour.items()},
            passe={g: self.lignes[g] for g in self.gws if g < gw},
            resultats=[m for m in self.matchs if m.gw < gw], calendrier=cal,
            saison_precedente=self.precedente, clubs=self.clubs,
            clubs_precedents=self.clubs_precedents)


def _chemin(saison, fichier):
    return DOSSIER / f"{saison}-{Path(fichier).name}"


def saison_avant(saison):
    a = int(saison[:4])
    return f"{a - 1}-{a % 100:02d}"


def _autoriser(saison, examen_final):
    if saison >= EXAMEN and not examen_final:
        raise PermissionError(
            f"{saison} est réservée à l'examen final. La regarder avant "
            "fausserait le verdict. Option : --examen-final.")


def telecharger(saisons=SAISONS, examen_final=False):
    """Télécharge ce qui manque et compare aux empreintes connues."""
    for s in saisons:
        _autoriser(s, examen_final)
    DOSSIER.mkdir(parents=True, exist_ok=True)
    voulues = sorted(set(saisons) | {saison_avant(s) for s in saisons})
    a_faire = [(s, f) for s in voulues for f in FICHIERS if not _chemin(s, f).exists()]

    def _un(x):
        s, f = x
        with urllib.request.urlopen(f"{SOURCE}/{s}/{f}", timeout=120) as r:
            _chemin(s, f).write_bytes(r.read())
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(_un, a_faire))
    connues = json.loads(EMPREINTES.read_text()) if EMPREINTES.exists() else {}
    vues = {_chemin(s, f).name: hashlib.sha256(_chemin(s, f).read_bytes()).hexdigest()
            for s in voulues for f in FICHIERS}
    changes = [n for n, h in vues.items() if connues.get(n, h) != h]
    if changes:
        raise RuntimeError("La source a changé, les scores ne sont plus "
                           "comparables : " + ", ".join(changes))
    EMPREINTES.write_text(json.dumps({**connues, **vues}, indent=1, sort_keys=True) + "\n")


def _csv(saison, fichier):
    with open(_chemin(saison, fichier), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _n(ligne, cle):
    try:
        return float(ligne.get(cle) or 0)
    except ValueError:
        return 0.0


def _matchs(saison):
    out = {}
    for f in _csv(saison, "fixtures.csv"):
        if f["event"] and f["team_h_score"]:
            out[int(f["id"])] = Match(int(float(f["event"])), int(f["team_h"]),
                                      int(f["team_a"]), int(float(f["team_h_score"])),
                                      int(float(f["team_a_score"])))
    return out


def _bilan_clubs(saison):
    """{nom du club: (buts pour, buts contre, matchs)}."""
    noms = {int(t["id"]): t["name"] for t in _csv(saison, "teams.csv")}
    b = {n: [0, 0, 0] for n in noms.values()}
    for m in _matchs(saison).values():
        for c, p, k in ((m.domicile, m.buts_dom, m.buts_ext),
                        (m.exterieur, m.buts_ext, m.buts_dom)):
            t = b[noms[c]]
            t[0], t[1], t[2] = t[0] + p, t[1] + k, t[2] + 1
    return {n: tuple(v) for n, v in b.items()}


def charger(saison, examen_final=False):
    _autoriser(saison, examen_final)
    telecharger((saison,), examen_final)
    clubs = {int(t["id"]): t["name"] for t in _csv(saison, "teams.csv")}
    matchs = _matchs(saison)
    s = Saison(nom=saison, clubs=clubs, matchs=sorted(matchs.values()),
               # Les matchs sont numérotés dans l'ordre du calendrier d'août.
               origines={(m.domicile, m.exterieur): (i - 1) // 10 + 1 for i, m in matchs.items()})
    for e in _csv(saison, "players_raw.csv"):
        i = int(e["id"])
        s.postes[i], s.noms[i] = int(e["element_type"]), e["web_name"]
        s.codes[i] = int(e["code"])
    lignes = _csv(saison, "gws/merged_gw.csv")
    a_xg = "expected_goals" in lignes[0]
    a_defense = "clearances_blocks_interceptions" in lignes[0]
    deja = set()
    for r in lignes:
        if r["position"] not in POSTES:      # managers « assistants » de 2024/25
            continue
        i, gw, m = int(r["element"]), int(r["GW"]), matchs[int(r["fixture"])]
        if (i, r["fixture"]) in deja:        # l'archive 2025/26 a des doublons
            continue
        deja.add((i, r["fixture"]))
        s.postes[i] = POSTES[r["position"]]
        l = s.lignes.setdefault(gw, {}).setdefault(i, {
            "club": m.domicile if r["was_home"] == "True" else m.exterieur,
            "matchs": 0, "minutes": 0, "points": 0, "cartons": 0,
            "prix": int(r["value"]), "selection": int(r["selected"]),
            "buts": 0, "passes": 0, "xg": 0.0, "xa": 0.0, "bonus": 0,
            "jaunes": 0, "arrets": 0, "titulaire": 0, "menace": 0.0,
            "creation": 0.0, "bps": 0, "a_xg": a_xg,
            # Achats et ventes entre les deux deadlines : la foule réagit aux
            # blessures avant le match.
            "achats": int(_n(r, "transfers_in")), "ventes": int(_n(r, "transfers_out"))})
        l["matchs"] += 1
        for cle, col in (("minutes", "minutes"), ("points", "total_points"),
                         ("buts", "goals_scored"), ("passes", "assists"),
                         ("bonus", "bonus"), ("jaunes", "yellow_cards"),
                         ("arrets", "saves"), ("bps", "bps")):
            l[cle] += int(_n(r, col))
        if a_defense:                        # compté par le jeu depuis 2025/26
            d = l.setdefault("defense", [0, 0, 0])
            for k, col in enumerate(("clearances_blocks_interceptions", "tackles",
                                     "recoveries")):
                d[k] += int(_n(r, col))
        l["cartons"] += int(_n(r, "yellow_cards") + _n(r, "red_cards"))
        l["menace"] += _n(r, "threat")
        l["creation"] += _n(r, "creativity")
        # Avant 2022/23, ni xG ni titularisations : buts et 60 minutes à la place.
        l["xg"] += _n(r, "expected_goals" if a_xg else "goals_scored")
        l["xa"] += _n(r, "expected_assists" if a_xg else "assists")
        l["titulaire"] += int(_n(r, "starts")) if a_xg else int(_n(r, "minutes") >= 60)

    par_code = {c: i for i, c in s.codes.items()}
    avant = saison_avant(saison)
    for e in _csv(avant, "players_raw.csv"):
        i = par_code.get(int(e["code"]))
        if i is None:
            continue
        xg = _n(e, "expected_goals") or _n(e, "goals_scored")
        xa = _n(e, "expected_assists") or _n(e, "assists")
        s.precedente[i] = {
            "minutes": _n(e, "minutes"), "points": _n(e, "total_points"),
            "bonus": _n(e, "bonus"), "xg": xg, "xa": xa,
            "titulaire": _n(e, "starts") or _n(e, "minutes") / 90}
    noms_avant = _bilan_clubs(avant)
    s.clubs_precedents = {c: noms_avant[n] for c, n in clubs.items() if n in noms_avant}
    return s
