# -*- coding: utf-8 -*-
"""Peut-on faire confiance aux copies d'Understat faites par des tiers ?

    python -m recherche.verif_copies     # après recherche.collecte_understat

(A) xG équipe de Hugging Face contre fiches d'équipe vaastav ; (B) copie 2025-26
contre fiches vaastav ; (C) cumuls par joueur contre une collecte indépendante
(ade-olu/footyseasons) ; (D) chaque joueur-match contre l'archive et le xG de
l'API FPL ; (E) table d'identifiants contre celle de vaastav.
"""

import collections
import json
import sqlite3

import numpy as np

from recherche.collecte_commun import (ARCHIVES, SAISONS, SORTIE, calendrier, club_id,
                                       lire, telecharger)
from recherche.collecte_understat import BRUT, VAASTAV

FOOTY = ("https://raw.githubusercontent.com/ade-olu/footyseasons/"
         "b314baa7dc9f45c6c7766f903c541e1f7d2b1244/backend/football.db")


def bilan(nom, paires, tol=1e-4):
    if not paires:
        print(f"{nom} : 0 ligne commune")
        return
    a = np.array(paires, float)
    d = np.abs(a[:, 0] - a[:, 1])
    print(f"{nom} : n={len(d)}, identiques {np.mean(d <= tol):.2%}, écart max {d.max():.4f}, "
          f"écart moyen {d.mean():.5f}")


def equipes():
    """A. xG équipe : Hugging Face contre vaastav."""
    for s in SAISONS[:5]:
        hf = {}
        for t in json.loads((BRUT / f"equipes-{s[:4]}.json").read_text())["teams"].values():
            for h in t["history"]:
                hf[(t["title"], h["date"], h["h_a"])] = h
        paires = collections.defaultdict(list)
        clubs = calendrier(s)[0]
        total = 0
        for f in (BRUT / "vaastav/data" / s / "understat").glob("understat_*.csv"):
            titre = f.stem[len("understat_"):].replace("_", " ")
            if titre in ("player", "team") or club_id(clubs, titre) is None:
                continue
            for r in lire(f):
                total += 1
                h = hf.get((titre, r["date"], r["h_a"]))
                if h:
                    for c in ("xG", "xGA", "npxG"):
                        paires[c].append((float(r[c]), float(h[c])))
        print(f"A {s} : {total} lignes vaastav, {len(paires['xG'])} retrouvées")
        for c, p in paires.items():
            bilan(f"A {s} équipe {c}", p)


def joueurs_communs():
    """B. Copie 2025-26 contre fiches vaastav."""
    import pandas as pd
    copie = {(int(r.understat_id), str(r.date)[:10]): r for r in
             pd.read_parquet(BRUT / "2025-26-matches.parquet").itertuples()}
    paires = collections.defaultdict(list)
    for f in (BRUT / "vaastav/data").glob("*/understat/*_*.csv"):
        uid = f.stem.rpartition("_")[2]
        if not uid.isdigit():
            continue
        for r in lire(f):
            c = copie.get((int(uid), str(r.get("date"))[:10]))
            if c is not None:
                for k in ("xG", "xA", "time"):
                    paires[k].append((float(r[k]), float(getattr(c, k))))
    for k in ("xG", "xA", "time"):
        bilan(f"B joueur-match 2025-26 {k}", paires[k])


def cumuls():
    """C. Cumuls par joueur contre une collecte indépendante d'Understat."""
    chemin = telecharger(FOOTY, BRUT / "footyseasons.db")
    base = sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)
    for s in SAISONS:
        if s == "2024-25":
            print("C 2024-25 : non comparable (saison incomplète chez nous)")
            continue
        autre = {u: (mn, xg, xa) for u, mn, xg, xa in base.execute(
            "select understat_player_id, minutes, xg, xa from understat_player_stats p "
            "join seasons s using (season_id) where s.league_id = 2021 and "
            "s.start_year = ?", (int(s[:4]),))}
        nous = collections.defaultdict(lambda: [0, 0.0, 0.0])
        for r in lire(SORTIE / f"understat/joueurs-{s}.csv"):
            if r["donnee"] != "1":
                continue
            t = nous[int(r["id_understat"])]
            t[0] += int(r["minutes"])
            t[1] += float(r["xg"])
            t[2] += float(r["xa"])
        communs = sorted(set(autre) & set(nous))
        print(f"C {s} : {len(communs)} joueurs communs, {len(nous)} chez nous, "
              f"{len(autre)} chez eux")
        for k, nom in enumerate(("minutes", "xG", "xA")):
            bilan(f"C {s} cumul {nom}", [(nous[u][k], autre[u][k]) for u in communs], 0.01)


def contre_fpl():
    """D. Chaque joueur-match contre l'archive FPL (xG d'Opta à partir de 2022-23)."""
    for s in SAISONS:
        f = {(int(r["element"]), int(r["fixture"])): r
             for r in lire(ARCHIVES / f"{s}-merged_gw.csv")}
        p = collections.defaultdict(list)
        for r in lire(SORTIE / f"understat/joueurs-{s}.csv"):
            if r["donnee"] != "1" or not r["joueur"]:
                continue
            x = f.get((int(r["joueur"]), int(r["fixture"])))
            if x is None:
                continue
            p["minutes"].append((int(r["minutes"]), int(x["minutes"])))
            p["buts"].append((float(r["buts"]), float(x["goals_scored"])))
            if x.get("expected_goals"):
                p["xg"].append((float(r["xg"]), float(x["expected_goals"])))
                p["xa"].append((float(r["xa"]), float(x["expected_assists"])))
        mn = np.array(p["minutes"])
        buts = np.array(p["buts"])
        txt = (f"D {s} : n={len(mn)}, minutes à 5 près "
               f"{np.mean(np.abs(mn[:, 0] - mn[:, 1]) <= 5):.2%}, buts identiques "
               f"{np.mean(buts[:, 0] == buts[:, 1]):.3%}")
        for c in ("xg", "xa"):
            a = np.array(p[c])
            if len(a) and a[:, 1].any():
                txt += f", corr {c} {np.corrcoef(a[:, 0], a[:, 1])[0, 1]:.3f}"
        print(txt)


def table_ids():
    """E. FPL-ID-Map contre les id_dict de vaastav."""
    carte = {int(r["code"]): int(float(r["understat"]))
             for r in lire(BRUT / "carte-ids.csv") if r["understat"].strip()}
    url = VAASTAV[0].replace("github.com", "raw.githubusercontent.com")
    for s in ("2021-22", "2022-23"):
        d = telecharger(f"{url}/{VAASTAV[1]}/data/{s}/id_dict.csv", BRUT / f"id_dict-{s}.csv")
        code = {int(e["id"]): int(e["code"])
                for e in lire(ARCHIVES / f"{s}-players_raw.csv")}
        ok = tot = 0
        for r in lire(d):
            r = {k.strip(): v.strip() for k, v in r.items()}
            u, j = int(r["Understat_ID"]), int(r["FPL_ID"])
            if u > 0 and j in code and code[j] in carte:
                tot += 1
                ok += carte[code[j]] == u
        print(f"E {s} identifiants : {ok}/{tot} d'accord")


def couverture_cotes():
    """Part des matchs avec cote exploitable, 16 h et 0 h avant la deadline."""
    from recherche import marche
    for s in SAISONS:
        n = [sum(len(marche.buts_attendus(s, g, h)) for g in range(1, 39))
             for h in (16, 0)]
        print(f"cotes {s} : à 16 h {n[0]}/380 ({n[0] / 380:.1%}), "
              f"à 0 h {n[1]}/380 ({n[1] / 380:.1%})")


if __name__ == "__main__":
    equipes()
    joueurs_communs()
    cumuls()
    contre_fpl()
    table_ids()
    couverture_cotes()
