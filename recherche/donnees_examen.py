# -*- coding: utf-8 -*-
"""Cotes et blessés datés des saisons cachées, pour l'examen final seulement.

    python3 -m recherche.donnees_examen          refait data/recherche/examen/

Mêmes sources, mêmes calculs et même prudence que pour 2020-26 (`collecte_cotes.py`,
`collecte_dates.py`), dans un dossier à part : rien de tout cela n'est lisible par un essai
hors de l'examen. Écrit :

  cotes/avant-match-<saison>.csv   les quatre saisons, sans cote de clôture
  dates/etats-<saison>.json.gz     statut et nouvelles des joueurs, 2018-19 et 2019-20
  dates/calendriers-2019-20.json.gz  le calendrier affiché à l'époque
  dates/deadlines.json             premier coup d'envoi moins 90 minutes

N'affiche que des comptes : aucun score, aucun point, aucun nom."""

import gzip
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from recherche import collecte_cotes, collecte_dates, saisons_cachees
from recherche.collecte_commun import club_id, date_utc, ecrire, lire
from recherche.dates import AVANCE_MAIL

DOSSIER = saisons_cachees.RACINE / "data/recherche/examen"
EMPREINTES = Path(__file__).with_name("donnees_examen_empreintes.json")
SAISONS = saisons_cachees.CACHEES
# La règle de l'examen nomme ces deux saisons. 2017-18 n'a qu'un relevé, 2016-17 aucun.
BLESSES = ("2018-19", "2019-20")
CALENDRIERS = ("2019-20",)
# Jusqu'en 2018-19, la moyenne du marché s'appelait « Betbrain average ».
ANCIENS_NOMS = {**{f"BbAv{x}": f"Avg{x}" for x in "HDA"}, "BbAv>2.5": "Avg>2.5", "BbAv<2.5": "Avg<2.5"}
MARGE_DEADLINE = timedelta(minutes=90)


def rencontres(saison, dossier=None):
    """({nom de club: id}, [(id, journée, domicile, extérieur, coup d'envoi)]). Aucun score."""
    d = Path(dossier or saisons_cachees.DOSSIER)
    clubs = {t["name"]: int(t["id"]) for t in lire(d / f"{saison}-teams.csv")}
    return clubs, [(int(f["id"]), int(float(f["event"])), int(f["team_h"]), int(f["team_a"]),
                    date_utc(f["kickoff_time"]))
                   for f in lire(d / f"{saison}-fixtures.csv") if f["event"] and f["kickoff_time"]]


def deadlines(matchs):
    """{journée: deadline}. Le jeu fermait alors une heure avant le premier match ; on garde les
    90 minutes de 2020-26, une demi-heure plus prudentes."""
    d = {}
    for _, gw, _, _, quand in matchs:
        d[gw] = min(d.get(gw, quand), quand)
    return {g: t - MARGE_DEADLINE for g, t in d.items()}


def cotes(saison, brut, dossier=None):
    """Les lignes de avant-match-<saison>.csv : seulement ce que lit `recherche.marche`."""
    clubs, matchs = rencontres(saison, dossier)
    limites = deadlines(matchs)
    par_paire = {(d, e): (f, gw, quand) for f, gw, d, e, quand in matchs}
    out, inconnus = [], 0
    for r in lire(brut):
        if not r.get("HomeTeam"):
            continue
        dom, ext = club_id(clubs, r["HomeTeam"]), club_id(clubs, r["AwayTeam"])
        if (dom, ext) not in par_paire:
            inconnus += 1
            continue
        fixture, gw, quand = par_paire[dom, ext]
        l = {"saison": saison, "gw": gw, "fixture": fixture, "club_dom": dom, "club_ext": ext,
             "coup_envoi": quand.isoformat(),
             "releve_probable": collecte_cotes.releve_probable(quand).isoformat(),
             "deadline": limites[gw].isoformat(),
             "connue_avant_deadline": int(collecte_cotes.connue(quand, limites[gw]))}
        p, source = collecte_cotes.probabilites({ANCIENS_NOMS.get(c, c): v for c, v in r.items()})
        champs = ("source_cotes", "buts_dom", "buts_ext", "cs_dom", "cs_ext")
        if p:                            # « buts » : ceux qu'attendait le marché, pas le score
            lh, la = collecte_cotes.buts_de(p)
            l.update(zip(champs, (source, round(lh, 4), round(la, 4),
                                  round(math.exp(-la), 4), round(math.exp(-lh), 4))))
        else:
            l.update(dict.fromkeys(champs, ""))
        out.append(l)
    return out, inconnus


def couverture(lignes, avance_h=AVANCE_MAIL):
    """Part des matchs dont la cote est connue `avance_h` heures avant la deadline."""
    return sum(bool(l["buts_dom"]) and l["connue_avant_deadline"] == 1
               and date_utc(l["releve_probable"]) < date_utc(l["deadline"]) - timedelta(hours=avance_h)
               for l in lignes) / len(lignes)


# ------------------------------------------------- l'historique Git de l'archive ----

def _csv(octets):
    try:
        return collecte_dates.lignes(octets)
    except UnicodeDecodeError:
        return collecte_dates.lignes(octets.decode("latin-1").encode())


def _versions(depot, saison, fichier, fin):
    """[(instant, commit, contenu)] : chaque contenu une fois, à sa première date."""
    chemin, vus, out = f"data/{saison}/{fichier}.csv", set(), []
    for t, h in depot.historique(chemin):
        o = depot.objets(h, chemin).get(chemin)
        if o and o not in vus and t < fin:
            vus.add(o)
            out.append((t, h, o))
    contenus = depot.lire([o for _, _, o in out])
    return [(t, h, contenus[o]) for t, h, o in out]


def etats(depot, saison, fin):
    """Statut et nouvelles à chaque version de players_raw.csv. Les colonnes de points sont
    laissées sur place : `collecte_dates.CHAMPS` ne les connaît pas."""
    return [collecte_dates.etat(t, "vaastav", h, _csv(b))
            for t, h, b in _versions(depot, saison, "players_raw", fin)]


def calendriers(depot, saison, fin):
    """Les journées 39 à 47 d'après l'arrêt de 2020 redeviennent 30 à 38, comme dans les lignes."""
    out = []
    for t, h, b in _versions(depot, saison, "fixtures", fin):
        cal, sans = collecte_dates.calendrier(b)
        neuf = {}
        for g, ms in cal.items():
            neuf.setdefault(g - 9 if g > 38 else g, []).extend(ms)
        out.append({"instant": collecte_dates.iso(t), "source": "vaastav", "ref": h,
                    "matchs": neuf, "sans_date": sans})
    return out


def _gz(chemin, objet):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, "wb") as fh, gzip.GzipFile(fileobj=fh, mode="wb", mtime=0) as z:
        z.write(json.dumps(objet, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())


def lire_gz(chemin):
    with gzip.open(chemin, "rt", encoding="utf-8") as fh:
        return json.load(fh)


# ------------------------------------------------------------------- entrées ----

def empreintes():
    return {str(p.relative_to(DOSSIER)): hashlib.sha256(p.read_bytes()).hexdigest()
            for d in ("cotes", "dates") for p in sorted((DOSSIER / d).glob("*")) if p.is_file()}


def verifier():
    """Refuse des données différentes de celles contrôlées avant l'examen."""
    vues = empreintes()
    connues = json.loads(EMPREINTES.read_text()) if EMPREINTES.exists() else {}
    if not vues or vues != connues:
        raise RuntimeError("Données d'examen absentes ou changées : "
                           + (", ".join(sorted(n for n in set(vues) | set(connues)
                                               if vues.get(n) != connues.get(n))) or "aucune")
                           + ". Relancer python3 -m recherche.donnees_examen.")


def preparer():
    toutes = {}
    for s in SAISONS:
        lignes, inconnus = cotes(s, saisons_cachees.BRUT / f"{s}-resultats.csv")
        ecrire(DOSSIER / f"cotes/avant-match-{s}.csv", lignes)
        toutes[s] = {g: t.strftime("%Y-%m-%dT%H:%M:%SZ")
                     for g, t in sorted(deadlines(rencontres(s)[1]).items())}
        print(f"{s} : {len(lignes)} matchs reliés, {inconnus} non reliés, "
              f"{sum(bool(l['buts_dom']) for l in lignes)} avec cote "
              f"({dict(Counter(l['source_cotes'] for l in lignes))}), "
              f"connue à 16 h {couverture(lignes):.1%}, à 0 h {couverture(lignes, 0):.1%}", flush=True)
    (DOSSIER / "dates").mkdir(parents=True, exist_ok=True)
    (DOSSIER / "dates/deadlines.json").write_text(json.dumps(toutes, indent=1, sort_keys=True) + "\n")
    depot = collecte_dates.Depot("vaastav", DOSSIER / "clones")
    for s in BLESSES:
        # Après la dernière deadline, un relevé ne sert plus à rien.
        fin = max(collecte_dates.secondes(t) for t in toutes[s].values())
        e = etats(depot, s, fin)
        _gz(DOSSIER / f"dates/etats-{s}.json.gz", e)
        print(f"{s} : {len(e)} relevés de joueurs. " + ages(toutes[s], [x["instant"] for x in e]), flush=True)
        if s in CALENDRIERS:
            c = calendriers(depot, s, fin)
            _gz(DOSSIER / f"dates/calendriers-{s}.json.gz", c)
            print(f"{s} : {len(c)} calendriers", flush=True)
    if EMPREINTES.exists():
        verifier()
    else:
        EMPREINTES.write_text(json.dumps(empreintes(), indent=1, sort_keys=True) + "\n")


def ages(limites, instants, avance_h=AVANCE_MAIL):
    """Âge des relevés à chaque deadline, avance comprise. Des dates seulement."""
    lire_date = lambda t: datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(timezone.utc)  # noqa: E731
    instants, d = sorted(map(lire_date, instants)), {int(g): lire_date(t) for g, t in limites.items()}
    age, vieux, aucun = [], [], []
    for g, t in sorted(d.items()):
        avant = [i for i in instants if i < t - timedelta(hours=avance_h)]
        if not avant:
            aucun.append(g)
            continue
        age.append((t - avant[-1]).total_seconds() / 86400)
        if g - 1 in d and avant[-1] < d[g - 1]:
            vieux.append(g)
    age.sort()
    return (f"Âge médian {age[len(age) // 2]:.1f} j, maximum {age[-1]:.1f} j ; "
            f"d'avant la deadline précédente : {vieux} ; aucun relevé : {aucun}")


if __name__ == "__main__":
    preparer()
