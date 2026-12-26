# -*- coding: utf-8 -*-
"""Understat (par joueur et par match, par équipe et par match) relié aux joueurs FPL.

    python -m recherche.collecte_understat        # demande git et pyarrow

understat.com ne répondait plus le 26/12/2026 (« We will come back soon »). Tout
vient donc de copies publiques, figées à un commit précis :
  - vaastav/Fantasy-Premier-League, data/*/understat : fiches joueur, saisons
    2020-21 à avril 2025 ;
  - TheodorUtvik/fpl-intelligence : toute la saison 2025-26 ;
  - ganendraditya/understat-data (Hugging Face) : xG par équipe 2020-21 à 2024-25 ;
  - ChrisMusson/FPL-ID-Map : code FPL -> identifiant Understat.
Fiabilité de ces copies : `recherche/verif_copies.py`.

Sorties dans data/recherche/understat/ : joueurs-<s>.csv, equipes-<s>.csv,
liens-<s>.csv. Une case vide = donnée absente, jamais devinée. Un joueur qui a
joué (FPL) sans ligne Understat a une ligne `donnee=0` aux chiffres vides.
"""

import collections
import difflib
import json
import re
import subprocess
import unicodedata
from datetime import timedelta

from recherche.collecte_commun import (ARCHIVES, SAISONS, SORTIE, calendrier, club_id,
                                       date_utc, ecrire, lire, telecharger)

BRUT = SORTIE / "brut/understat"
VAASTAV = ("https://github.com/vaastav/Fantasy-Premier-League",
           "7ca01d3821a68ced454cd1f2195be40ed697629b")
GH = "https://raw.githubusercontent.com/{}"
S2526 = GH.format("TheodorUtvik/fpl-intelligence/3179232f703eb06b19ad46b7063eac500e98346e"
                  "/data/archive/2025-26/raw/understat_{}.parquet")
CARTE = GH.format("ChrisMusson/FPL-ID-Map/3d2bacf840706444d6481aea3c4b50d5a5d03c4e/Master.csv")
EQUIPES = ("https://huggingface.co/datasets/ganendraditya/understat-data/resolve/"
           "a60e8ed9ac5b84b7ab0ddf8f3be5fcb783b76ef8/raw/EPL_{}.json")
SEUIL = 0.8          # part des matchs Understat où FPL confirme des minutes

CHAMPS = ("saison", "gw", "fixture", "coup_envoi", "club", "adversaire", "domicile",
          "joueur", "id_understat", "nom", "minutes", "source_minutes", "position",
          "tirs", "xg", "xa", "npxg", "passes_cles", "xgchain", "xgbuildup", "buts",
          "passes_dec", "source", "donnee")


def normaliser(nom):
    nom = str(nom).replace("&#039;", "'")
    for a, b in (("ø", "o"), ("Ø", "O"), ("ß", "ss"), ("đ", "d"), ("ł", "l"), ("æ", "ae")):
        nom = nom.replace(a, b)
    n = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z]+", " ", n.replace("'", "")).split())


def nombre(v):
    try:
        x = float(v)
        return "" if x != x else round(x, 5)
    except (TypeError, ValueError):
        return ""


def sources():
    depot = BRUT / "vaastav"
    if not depot.exists():
        url, sha = VAASTAV
        subprocess.run(["git", "init", "-q", str(depot)], check=True)
        g = ["git", "-C", str(depot)]
        subprocess.run(g + ["remote", "add", "origin", url], check=True)
        subprocess.run(g + ["sparse-checkout", "set", "--no-cone", "/data/*/understat/*"],
                       check=True)
        subprocess.run(g + ["fetch", "-q", "--depth", "1", "--filter=blob:none",
                            "origin", sha], check=True)
        subprocess.run(g + ["checkout", "-q", sha], check=True)
    telecharger(CARTE, BRUT / "carte-ids.csv")
    for n in ("matches", "players"):
        telecharger(S2526.format(n), BRUT / f"2025-26-{n}.parquet")
    for a in range(2020, 2025):
        telecharger(EQUIPES.format(a), BRUT / f"equipes-{a}.json")


class Calendriers:
    def __init__(self):
        self.c = {s: calendrier(s) for s in SAISONS}

    def match(self, saison, dom, ext, quand):
        """Le match FPL correspondant, à 4 jours près ; sinon None (autre ligue)."""
        if saison not in self.c:
            return None
        clubs, matchs = self.c[saison]
        d, e = club_id(clubs, dom), club_id(clubs, ext)
        m = matchs.get((d, e))
        if m is None or abs(m["coup_envoi"].date() - quand) > timedelta(days=4):
            return None
        return m, d, e


def saison_de(annee):
    return f"{annee}-{(annee + 1) % 100:02d}"


def fiches(cal):
    """{(saison, fixture, id_understat): ligne} depuis les fiches vaastav et 2025-26."""
    out, noms = {}, {}

    def ajouter(r, uid, saison, source):
        quand = date_utc(str(r["date"])[:10]).date()
        t = cal.match(saison, r["h_team"], r["a_team"], quand)
        if t is None:
            return
        m, d, e = t
        out[(saison, m["fixture"], uid)] = {
            "saison": saison, "gw": m["gw"], "fixture": m["fixture"],
            "coup_envoi": m["coup_envoi"].isoformat(), "_dom": d, "_ext": e,
            "id_understat": uid, "nom": noms[uid], "minutes": int(float(r["time"])),
            "source_minutes": "understat", "position": r["position"],
            "tirs": nombre(r["shots"]), "xg": nombre(r["xG"]), "xa": nombre(r["xA"]),
            "npxg": nombre(r["npxG"]), "passes_cles": nombre(r["key_passes"]),
            "xgchain": nombre(r["xGChain"]), "xgbuildup": nombre(r["xGBuildup"]),
            "buts": nombre(r["goals"]), "passes_dec": nombre(r["assists"]),
            "source": source}

    # dossiers dans l'ordre : la photo la plus récente écrase les anciennes
    for f in sorted((BRUT / "vaastav/data").glob("*/understat/*_*.csv")):
        nom, _, uid = f.stem.rpartition("_")
        if f.stem.startswith("understat_") or not uid.isdigit():
            continue
        uid = int(uid)
        noms[uid] = nom.replace("_", " ").replace("&#039;", "'")
        for r in lire(f):
            if r.get("season"):
                ajouter(r, uid, saison_de(int(r["season"])), "fiche")

    import pandas as pd
    j = pd.read_parquet(BRUT / "2025-26-players.parquet")
    for r in j.itertuples():
        noms[int(r.id)] = str(r.player_name).replace("&#039;", "'")
    for r in pd.read_parquet(BRUT / "2025-26-matches.parquet").to_dict("records"):
        uid = int(r["understat_id"])
        noms.setdefault(uid, str(uid))
        ajouter(r, uid, saison_de(int(r["season"])), "2025-26")
    equipes_de = {int(r.id): str(r.team_title).split(",") for r in j.itertuples()}
    return out, noms, equipes_de


def fpl():
    """{saison: {joueur: {code, noms, matchs: {fixture: (minutes, club_dom?)}}}}."""
    out = {}
    for s in SAISONS:
        joueurs = {}
        for e in lire(ARCHIVES / f"{s}-players_raw.csv"):
            joueurs[int(e["id"])] = {
                "code": int(e["code"]), "web": e["web_name"],
                "nom": f"{e['first_name']} {e['second_name']}", "matchs": {}}
        for r in lire(ARCHIVES / f"{s}-merged_gw.csv"):
            if r["position"] not in ("GK", "GKP", "DEF", "MID", "FWD"):
                continue
            joueurs[int(r["element"])]["matchs"][int(r["fixture"])] = (
                int(float(r["minutes"])), r["was_home"] == "True")
        out[s] = joueurs
    return out


def ressemble(joueur, nom_u):
    u = set(normaliser(nom_u).split())
    f = set(normaliser(joueur["nom"]).split())
    w = set(normaliser(joueur["web"]).split())
    if not u or not f:
        return False
    if u <= f or f <= u or (w and len("".join(w)) > 2 and w <= u):
        return True
    a, b = normaliser(joueur["nom"]), normaliser(nom_u)
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.85


def relier(fpl_, apparitions, noms):
    """Liens code FPL -> id Understat, les mêmes pour toutes les saisons."""
    carte = {}
    for r in lire(BRUT / "carte-ids.csv"):
        if r["understat"].strip():
            carte[int(r["code"])] = int(float(r["understat"]))

    joues = {s: {j: {f for f, (mn, _) in p["matchs"].items() if mn > 0}
                 for j, p in fpl_[s].items()} for s in SAISONS}

    def accord(code, uid):
        """Part des matchs Understat de `uid` que FPL confirme pour ce code."""
        total = communs = 0
        for s in SAISONS:
            j = par_code[s].get(code)
            u = apparitions[s].get(uid, set())
            if j is not None and u:
                total += len(u)
                communs += len(u & joues[s][j])
        return (communs / total, communs) if total else (None, 0)

    par_code = {s: {p["code"]: j for j, p in fpl_[s].items()} for s in SAISONS}
    codes = sorted({c for s in SAISONS for c in par_code[s]})
    liens, douteux, pris = {}, {}, {}
    for c in codes:
        uid = carte.get(c)
        if uid is None:
            continue
        taux, _ = accord(c, uid)
        if taux is None:
            continue
        if taux < SEUIL:
            douteux[c] = f"table d'identifiants contredite par les matchs ({taux:.0%})"
        elif uid in pris:
            douteux[c] = "identifiant Understat revendiqué deux fois"
        else:
            liens[c] = (uid, "table d'identifiants", taux)
            pris[uid] = c

    # Nom + mêmes matchs : un seul candidat dans les deux sens.
    candidats = collections.defaultdict(set)
    for s in SAISONS:
        par_fixture = collections.defaultdict(set)
        for uid, fx in apparitions[s].items():
            if uid not in pris:
                for f in fx:
                    par_fixture[f].add(uid)
        for j, p in fpl_[s].items():
            if p["code"] in liens or not joues[s][j]:
                continue
            for uid in set().union(*(par_fixture[f] for f in joues[s][j])):
                if ressemble(p, noms[uid]):
                    taux, communs = accord(p["code"], uid)
                    if taux >= SEUIL and (communs >= 2 or
                                          normaliser(noms[uid]) == normaliser(p["nom"])):
                        candidats[p["code"]].add(uid)
    revendique = collections.Counter(u for us in candidats.values() for u in us)
    for c, us in candidats.items():
        if len(us) == 1 and revendique[next(iter(us))] == 1:
            uid = next(iter(us))
            liens[c] = (uid, "nom et matchs", accord(c, uid)[0])
            pris[uid] = c
            douteux.pop(c, None)
        else:
            douteux[c] = "plusieurs candidats possibles"
    for c in codes:
        uid = carte.get(c)
        if (uid is not None and c not in liens and c not in douteux and uid not in pris
                and accord(c, uid)[0] is None):
            liens[c] = (uid, "table, sans match pour vérifier", None)
            pris[uid] = c
    return liens, douteux


def equipes(cal, saison, lignes, equipes_de, club_fpl):
    """xG pour/contre par équipe et par match."""
    clubs, matchs = cal.c[saison]
    out = []

    def ligne(m, club, adv, dom, xg, xga, npx, npxa, source):
        out.append({"saison": saison, "gw": m["gw"], "fixture": m["fixture"],
                    "coup_envoi": m["coup_envoi"].isoformat(), "club": club,
                    "adversaire": adv, "domicile": int(dom), "xg_pour": nombre(xg),
                    "xg_contre": nombre(xga), "npxg_pour": nombre(npx),
                    "npxg_contre": nombre(npxa), "source": source})

    if saison <= "2024-25":
        brut = json.loads((BRUT / f"equipes-{saison[:4]}.json").read_text())
        par_club = {}
        for t in brut["teams"].values():
            c = club_id(clubs, t["title"])
            for h in t["history"]:
                par_club[(c, date_utc(h["date"][:10]).date(), h["h_a"])] = h
        for (d, e), m in matchs.items():
            for club, adv, cote in ((d, e, "h"), (e, d, "a")):
                for j in (0, 1, -1, 2, -2):
                    h = par_club.get((club, m["coup_envoi"].date() + timedelta(j), cote))
                    if h:
                        ligne(m, club, adv, cote == "h", h["xG"], h["xGA"], h["npxG"],
                              h["npxGA"], "equipe")
                        break
        return out

    # 2025-26 : somme des joueurs (les buts contre son camp ne portent pas de xG)
    som = collections.defaultdict(lambda: [0.0, 0.0])
    doutes = set()
    par_nom_club = {v: k for k, v in clubs.items()}
    for l in lignes:
        d, e = l["_dom"], l["_ext"]
        cotes = {club_id(clubs, t) for t in equipes_de.get(l["id_understat"], ())} & {d, e}
        club = next(iter(cotes)) if len(cotes) == 1 else club_fpl.get(
            (l["fixture"], l["id_understat"]))
        if club not in par_nom_club:
            doutes.add(l["fixture"])
            continue
        som[(l["fixture"], club)][0] += l["xg"]
        som[(l["fixture"], club)][1] += l["npxg"]
    for (d, e), m in matchs.items():
        f = m["fixture"]
        if (f, d) in som and (f, e) in som:
            for club, adv, dom in ((d, e, True), (e, d, False)):
                ligne(m, club, adv, dom, som[(f, club)][0], som[(f, adv)][0],
                      som[(f, club)][1], som[(f, adv)][1], "somme_joueurs")
    if doutes:
        print(f"  {saison} : {len(doutes)} matchs avec un joueur sans camp connu")
    return out


def main():
    sources()
    cal = Calendriers()
    lignes, noms, equipes_de = fiches(cal)
    f = fpl()

    apparitions = {s: collections.defaultdict(set) for s in SAISONS}
    for (s, fixture, uid), l in lignes.items():
        if l["minutes"] > 0:
            apparitions[s][uid].add(fixture)

    liens, douteux = relier(f, apparitions, noms)

    for s in SAISONS:
        joueur_de = {liens[p["code"]][0]: j for j, p in f[s].items() if p["code"] in liens}
        fixtures = {m["fixture"]: (d, e, m) for (d, e), m in cal.c[s][1].items()}
        club_fpl = {}
        for uid, j in joueur_de.items():
            for fx, (mn, chez_lui) in f[s][j]["matchs"].items():
                d, e, m = fixtures[fx]
                club = d if chez_lui else e
                club_fpl[(fx, uid)] = club
        sortie = []
        for (saison, fx, uid), l in lignes.items():
            if saison != s:
                continue
            j = joueur_de.get(uid)
            club = club_fpl.get((fx, uid))
            sortie.append({**l, "joueur": "" if j is None else j,
                           "club": "" if club is None else club,
                           "adversaire": "" if club is None else
                           (l["_ext"] if club == l["_dom"] else l["_dom"]),
                           "domicile": "" if club is None else int(club == l["_dom"])})
        for l in sortie:
            l["donnee"] = 1
        # a joué mais absent d'Understat : ligne vide, pour ne pas la lire comme un zéro
        presents = {(l["joueur"], l["fixture"]) for l in sortie}
        uid_de = {j: u for u, j in joueur_de.items()}
        for j, p in f[s].items():
            for fx, (mn, chez_lui) in p["matchs"].items():
                if mn > 0 and (j, fx) not in presents:
                    d, e, m = fixtures[fx]
                    sortie.append({
                        "saison": s, "gw": m["gw"], "fixture": fx,
                        "coup_envoi": m["coup_envoi"].isoformat(),
                        "club": d if chez_lui else e, "adversaire": e if chez_lui else d,
                        "domicile": int(chez_lui), "joueur": j,
                        "id_understat": uid_de.get(j, ""), "nom": p["nom"],
                        "source": "manquant", "donnee": 0})
        sortie.sort(key=lambda l: (l["coup_envoi"], l["fixture"], str(l["id_understat"]),
                                   str(l["joueur"])))
        ecrire(SORTIE / f"understat/joueurs-{s}.csv", sortie, CHAMPS)
        eq = equipes(cal, s, [l for l in sortie if l["source"] == "2025-26"],
                     equipes_de, club_fpl)
        eq.sort(key=lambda l: (l["coup_envoi"], l["fixture"], l["club"]))
        ecrire(SORTIE / f"understat/equipes-{s}.csv", eq)

        avec = {(l["joueur"], l["fixture"]) for l in sortie if l["joueur"] != "" and l["donnee"]}
        total = relies = donnees = 0
        journal = []
        for j, p in f[s].items():
            mn_total = sum(mn for mn, _ in p["matchs"].values())
            total += mn_total
            lien = liens.get(p["code"])
            if lien:
                relies += mn_total
                for fx, (mn, _) in p["matchs"].items():
                    donnees += mn * ((j, fx) in avec)
            journal.append({"joueur": j, "code": p["code"], "nom": p["nom"],
                            "minutes_fpl": mn_total,
                            "id_understat": lien[0] if lien else "",
                            "methode": lien[1] if lien else
                            douteux.get(p["code"], "aucun candidat"),
                            "accord": "" if not lien or lien[2] is None
                            else round(lien[2], 3)})
        ecrire(SORTIE / f"understat/liens-{s}.csv", journal)
        non = [x for x in journal if x["id_understat"] == "" and x["minutes_fpl"] > 0]
        vraies = [l for l in sortie if l["donnee"]]
        print(f"{s} : {len(vraies)} lignes joueur, {len({l['fixture'] for l in vraies})} "
              f"matchs, {len(sortie) - len(vraies)} lignes sans donnée, {len(eq) // 2} matchs équipe ; minutes FPL : relié {relies / total:.2%}, "
              f"avec ligne {donnees / total:.2%} ; "
              f"joueurs ayant joué non reliés {len(non)} "
              f"(dont douteux {sum(x['methode'] != 'aucun candidat' for x in non)})")


if __name__ == "__main__":
    main()
