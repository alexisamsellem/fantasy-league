# -*- coding: utf-8 -*-
"""Que vaut un candidat quand les données des saisons cachées manquent ? Sur 2020-21 à 2025-26.

    python3 -m recherche.robustesse --candidat recherche/champion.py [--coeurs 1]

La saison jouée perd ses données ; les cinq autres, qui servent à apprendre, gardent tout :
c'est la situation exacte de l'examen. Le système en service est privé des mêmes choses.
Même salle, mêmes 12 parties et même calcul que l'examen (`recherche/examen.py`).

  tout       rien ne manque (les parties déjà jouées par le juge sont relues)
  sans       ni xG, xA, titularisations, tireurs, ni blessés ; avec les cotes
  sans-cotes la même chose sans cotes
  2018-20    comme « sans », mais avec les relevés de l'archive, environ un par semaine

Chaque saison jouée est gardée dans data/recherche/examen/robustesse/ : une commande coupée
reprend où elle en était."""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

from recherche import examen, juge, salle_examen
from recherche.guichet import JOUABLES
from simulateur.classement import comparer

SORTIE = examen.TRAVAIL / "robustesse"
_sans = {"genre": "depouillee", "calendrier": False}
CONDITIONS = {"tout": {"genre": "intacte"},
              "sans": {**_sans, "blesses": False, "cotes": True},
              "sans-cotes": {**_sans, "blesses": False, "cotes": False},
              "2018-20": {**_sans, "blesses": True, "cotes": True}}


def _du_juge(fichier):
    """Les parties du juge pour ce fichier exact, s'il les a déjà jouées ; ne joue rien."""
    cle = hashlib.sha256(json.dumps([juge.sha(fichier), examen.PARTIES, False, list(JOUABLES),
                                     juge._empreinte_du_banc()]).encode()).hexdigest()[:24]
    f = juge.TRAVAIL / f"resultats/{cle}.json"
    return json.loads(f.read_text()) if f.exists() else None


def _place(systeme, fichier, condition, saison):
    if systeme == "service" and condition == "sans-cotes":
        condition = "sans"                         # le système en service ne lit aucune cote
    return SORTIE / f"{juge.sha(fichier)[:8]}-{condition}-{saison}.json"


def jouer(fichiers, conditions, saisons, coeurs, dire=examen._dire):
    SORTIE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SORTIE, prefix="tmp-") as tmp:
        taches, places = [], []
        for systeme, fichier in fichiers.items():
            copie = Path(tmp) / f"{systeme}.py"
            copie.write_bytes(Path(fichier).read_bytes())
            for nom in conditions:
                for s in saisons:
                    f = _place(systeme, fichier, nom, s)
                    if f.exists() or f in places:
                        continue
                    source = dict(CONDITIONS[nom])
                    if source["genre"] == "depouillee":
                        source["dossier"] = f"{tmp}/saisons/{s}"
                        if not Path(source["dossier"]).exists():
                            salle_examen.depouiller(s, source["dossier"])
                    places.append(f)
                    taches.append({"essai": str(copie), "saison": s, "source": source, "apprendre": list(JOUABLES),
                                   "parties": list(range(examen.PARTIES)), "nom": f"{systeme}, {nom}, {s}",
                                   "cache": f"{tmp}/cache-{systeme}", "sortie": f"{tmp}/{len(taches)}.json"})
        # Par petits lots : ce qui est joué est gardé même si la suite est coupée.
        for k in range(0, len(taches), coeurs):
            for t, f, d in zip(taches[k:k + coeurs], places[k:k + coeurs],
                               examen._calculer(taches[k:k + coeurs], coeurs, dire)):
                n = examen._compter((t["saison"], t["source"], None, d["parties"]))
                if "erreur" in n:
                    raise examen.Echec(n["erreur"], n["trace"])
                juge._ecrire(f, json.dumps({**n, "decisions": d["parties"], "cpu": d["cpu"]}))


def lire(systeme, fichier, condition, saisons):
    if condition == "tout" and (r := _du_juge(fichier)):
        return {"saisons": {s: r["saisons"][s] for s in saisons}}
    return {"saisons": {s: json.loads(_place(systeme, fichier, condition, s).read_text()) for s in saisons}}


def comparaison(a, b):
    """{écart par journée et par saison, avec leurs intervalles}"""
    e, bas, haut, g, n = comparer(juge.lignes(a, "a") + juge.lignes(b, "b"), "a", "b")
    jours = sum(len(d["gws"]) for d in a["saisons"].values()) / n
    return {"journee": (e, bas, haut), "saison": (e * jours, bas * jours, haut * jours), "gagnees": g, "saisons": n}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="recherche.robustesse", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--candidat", type=Path, required=True)
    ap.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    ap.add_argument("--saisons", nargs="+", choices=JOUABLES, default=list(JOUABLES))
    ap.add_argument("--coeurs", type=int, default=1)
    a = ap.parse_args(argv)
    fichiers = {"candidat": a.candidat, "service": examen.SERVICE}
    try:
        for systeme, f in fichiers.items():
            restent = [c for c in a.conditions if not (c == "tout" and _du_juge(f))]
            jouer({systeme: f}, restent, a.saisons, a.coeurs)
    except examen.Echec as e:
        print(f"{e}\n{e.trace}")
        return 1
    r = {(m, c): lire(m, f, c, a.saisons) for m, f in fichiers.items() for c in a.conditions}
    v = lambda x, n: f"{x:+.{n}f}"                                                # noqa: E731
    ic = lambda t, n: f"{v(t[0], n)} ({v(t[1], n)} ; {v(t[2], n)})"               # noqa: E731
    for c in a.conditions:
        x, y = r["candidat", c], r["service", c]
        k, tx, ty = comparaison(x, y), juge.totaux(x), juge.totaux(y)
        print(f"\n{c} : candidat {sum(tx.values()) / len(tx):.0f}, service {sum(ty.values()) / len(ty):.0f}, "
              f"par saison {ic(k['saison'], 0)}, par journée {ic(k['journee'], 2)}, {k['gagnees']}/{k['saisons']}")
        print("   " + "  ".join(f"{s} {tx[s]:.0f}/{ty[s]:.0f} ({v(tx[s] - ty[s], 0)})" for s in tx))
        if c != "tout" and "tout" in a.conditions:
            for m in fichiers:
                k = comparaison(r[m, c], r[m, "tout"])
                print(f"   {m}, « {c} » moins « tout » : par saison {ic(k['saison'], 0)}, par journée {ic(k['journee'], 2)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
