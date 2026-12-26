# -*- coding: utf-8 -*-
"""Cotes football-data.co.uk (Premier League) reliées au calendrier FPL.

    python -m recherche.collecte_cotes [--rafraichir]

Écrit dans data/recherche/cotes/ :
  avant-match-<saison>.csv : cotes relevées avant les matchs, heure probable du
                             relevé, drapeau `connue_avant_deadline`, buts attendus
  cloture-<saison>.csv     : cotes de clôture. ARRIVENT APRÈS LA DEADLINE :
                             aucune décision ne doit les lire.

Moment du relevé, selon le site (notes.txt : « Betting odds for weekend games are
collected Friday afternoons, and on Tuesday afternoons for midweek games » ;
matches.php : vendredi au plus tard 17 h, mardi au plus tard 13 h, heure anglaise).
"""

import math
import sys
from datetime import timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
from scipy.optimize import least_squares

from recherche.collecte_commun import (SAISONS, SORTIE, calendrier, club_id,
                                       ecrire, lire, telecharger)

URL = "https://www.football-data.co.uk/mmz4281/{}/E0.csv"
LONDRES = ZoneInfo("Europe/London")
ECART_MAX = timedelta(hours=48)      # au-delà de la deadline : cote supposée inconnue

COTES = [f"{b}{x}" for b in ("Avg", "B365", "PS", "Max") for x in "HDA"] + [
    "Avg>2.5", "Avg<2.5", "B365>2.5", "B365<2.5", "P>2.5", "P<2.5",
    "AHh", "AvgAHH", "AvgAHA", "B365AHH", "B365AHA", "PAHH", "PAHA"]
CLOTURE = [f"{b}C{x}" for b in ("Avg", "B365", "PS", "Max") for x in "HDA"] + [
    "AvgC>2.5", "AvgC<2.5", "B365C>2.5", "B365C<2.5", "PC>2.5", "PC<2.5",
    "AHCh", "AvgCAHH", "AvgCAHA", "B365CAHH", "B365CAHA", "PCAHH", "PCAHA"]


def releve_probable(coup_envoi):
    """Vendredi 17 h (matchs de vendredi à lundi) ou mardi 13 h (mardi à jeudi)."""
    local = coup_envoi.astimezone(LONDRES)
    jour = local.weekday()                      # lundi = 0
    if jour in (1, 2, 3):
        recul, heure = jour - 1, 13
    else:
        recul, heure = (jour - 4) % 7, 17
    r = (local - timedelta(days=recul)).replace(hour=heure, minute=0, second=0)
    return r.astimezone(timezone.utc)


def connue(coup_envoi, limite):
    return releve_probable(coup_envoi) < limite and coup_envoi - limite <= ECART_MAX


def limite_fonction(saison, matchs):
    try:
        from recherche.dates import deadline
        deadline(saison, 1)
        return lambda gw: deadline(saison, gw)
    except (ImportError, OSError, KeyError):
        premiers = {}
        for m in matchs.values():
            g = m["gw"]
            premiers[g] = min(premiers.get(g, m["coup_envoi"]), m["coup_envoi"])
        return lambda gw: premiers[gw] - timedelta(minutes=90)


def _f(ligne, cle):
    try:
        v = float(ligne.get(cle) or "")
        return v if v > 1 else None
    except ValueError:
        return None


def probabilites(ligne):
    """(p1, pN, p2, p_plus_de_2_5) sans marge, et la source de cotes utilisée."""
    for un, plus in (("Avg", "Avg"), ("B365", "B365"), ("PS", "P")):
        c = [_f(ligne, un + x) for x in "HDA"]
        o = [_f(ligne, f"{plus}>2.5"), _f(ligne, f"{plus}<2.5")]
        if all(c) and all(o):
            p = np.array([1 / v for v in c])
            q = np.array([1 / v for v in o])
            return (*(p / p.sum()), q[0] / q.sum()), un
    return None, None


def _modele(lh, la, n=15):
    k = np.arange(n)
    fact = np.array([math.factorial(i) for i in k], float)
    m = np.outer(np.exp(-lh) * lh ** k / fact, np.exp(-la) * la ** k / fact)
    m /= m.sum()
    total = k[:, None] + k[None, :]
    return np.array([np.tril(m, -1).sum(), np.trace(m), np.triu(m, 1).sum(),
                     m[total >= 3].sum()])


def buts_de(p):
    """Buts attendus (domicile, extérieur) : Poisson indépendant ajusté aux cotes."""
    cible = np.array(p)
    r = least_squares(lambda x: _modele(*x) - cible, (1.5, 1.2), bounds=(0.05, 7))
    return float(r.x[0]), float(r.x[1])


def traiter(saison, rafraichir=False):
    code = saison[2:4] + saison[5:]
    brut = telecharger(URL.format(code), SORTIE / f"brut/football-data/E0-{code}.csv",
                       rafraichir)
    clubs, matchs = calendrier(saison)
    limite = limite_fonction(saison, matchs)
    avant, cloture = [], []
    for r in lire(brut):
        if not r.get("HomeTeam"):
            continue
        dom, ext = club_id(clubs, r["HomeTeam"]), club_id(clubs, r["AwayTeam"])
        m = matchs.get((dom, ext))
        if m is None:
            print(f"  {saison} non relié : {r['HomeTeam']} - {r['AwayTeam']}")
            continue
        base = {"saison": saison, "gw": m["gw"], "fixture": m["fixture"],
                "club_dom": dom, "club_ext": ext,
                "coup_envoi": m["coup_envoi"].isoformat(),
                "date_source": r["Date"], "dom": r["HomeTeam"], "ext": r["AwayTeam"]}
        releve, lim = releve_probable(m["coup_envoi"]), limite(m["gw"])
        ligne = {**base, "releve_probable": releve.isoformat(),
                 "deadline": lim.isoformat(),
                 "connue_avant_deadline": int(connue(m["coup_envoi"], lim))}
        p, source = probabilites(r)
        champs = ("source_cotes", "p_dom", "p_nul", "p_ext", "p_plus25",
                  "buts_dom", "buts_ext", "cs_dom", "cs_ext")
        if p:
            lh, la = buts_de(p)
            ligne.update(zip(champs, (source, *(round(float(x), 4) for x in p),
                                      round(lh, 4), round(la, 4),
                                      round(math.exp(-la), 4), round(math.exp(-lh), 4))))
        else:
            ligne.update({c: "" for c in champs})
        ligne.update({c: r.get(c, "") for c in COTES})
        avant.append(ligne)
        cloture.append({**base, **{c: r.get(c, "") for c in CLOTURE}})
    ecrire(SORTIE / f"cotes/avant-match-{saison}.csv", avant)
    ecrire(SORTIE / f"cotes/cloture-{saison}.csv", cloture)
    return avant, matchs


def main():
    for s in SAISONS:
        avant, matchs = traiter(s, "--rafraichir" in sys.argv)
        ok = [l for l in avant if l["buts_dom"] != ""]
        x, y = [], []
        for l in ok:
            m = matchs[(l["club_dom"], l["club_ext"])]
            x += [l["buts_dom"], l["buts_ext"]]
            y += [m["buts_dom"], m["buts_ext"]]
        connues = sum(l["connue_avant_deadline"] for l in ok)
        print(f"{s} : {len(avant)} matchs reliés, {len(ok)} avec buts attendus, "
              f"corrélation {np.corrcoef(x, y)[0, 1]:.3f}, moyenne attendue "
              f"{np.mean(x):.3f} / réelle {np.mean(y):.3f}, "
              f"connues avant deadline {connues}/{len(avant)} "
              f"({connues / len(avant):.1%})")


if __name__ == "__main__":
    main()
