# -*- coding: utf-8 -*-
"""Saison en cours : données publiques du FPL, pour la contribution défensive.

    python3 -m recherche.collecte_defense [--rafraichir]

Range dans data/recherche/defense/<saison>/ : bootstrap-static, fixtures, event-<gw>-live des
journées vérifiées par le FPL, et element-summary-<joueur>. Ce sont les noms qu'attend
`simulateur.direct.charger`. Aucun compte, aucune équipe : seulement des adresses publiques.
Affiche les journées obtenues et contrôle la règle : 2 points au-dessus du seuil, sinon 0."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor

from recherche.collecte_commun import SORTIE, telecharger

API = "https://fantasy.premierleague.com/api"
SEUILS = {2: 10, 3: 12, 4: 12}           # le gardien n'y a pas droit


def dossier(evenements):
    a = int(evenements[0]["deadline_time"][:4])
    return SORTIE / "defense" / f"{a}-{(a + 1) % 100:02d}"


def lire(chemin):
    return json.loads(chemin.read_text(encoding="utf-8"))


def collecter(rafraichir=False):
    """(dossier, journées vérifiées). Ce qui est déjà là n'est pas redemandé."""
    provisoire = telecharger(f"{API}/bootstrap-static/", SORTIE / "defense/bootstrap-dernier.json", True)
    boot = lire(provisoire)
    d = dossier(boot["events"])
    d.mkdir(parents=True, exist_ok=True)
    if rafraichir or not (d / "bootstrap-static.json").exists():
        (d / "bootstrap-static.json").write_bytes(provisoire.read_bytes())
    provisoire.unlink()
    boot = lire(d / "bootstrap-static.json")
    gws = [e["id"] for e in boot["events"] if e["finished"] and e["data_checked"]]
    voulus = [("fixtures/", "fixtures")]
    voulus += [(f"event/{g}/live/", f"event-{g}-live") for g in gws]
    voulus += [(f"element-summary/{e['id']}/", f"element-summary-{e['id']}") for e in boot["elements"]]
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda x: telecharger(f"{API}/{x[0]}", d / f"{x[1]}.json", rafraichir), voulus))
    return d, gws


def controler(d, gws):
    """(matchs récompensés, points, désaccords) entre les points donnés par le FPL et nos seuils.

    Dans les deux sens : aucun point sous le seuil, aucun match au-dessus oublié."""
    poste = {e["id"]: e["element_type"] for e in lire(d / "bootstrap-static.json")["elements"]}
    donnes = {}
    for g in gws:
        for e in lire(d / f"event-{g}-live.json")["elements"]:
            for m in e["explain"]:
                for x in m["stats"]:
                    if x["identifier"] == "defensive_contribution" and x["points"]:
                        donnes[e["id"], m["fixture"]] = x["points"]
    attendus = {(i, h["fixture"]): 2 for i, q in poste.items() if q in SEUILS
                for h in lire(d / f"element-summary-{i}.json")["history"]
                if h["round"] in gws and h["defensive_contribution"] >= SEUILS[q]}
    return len(donnes), sum(donnes.values()), len(set(donnes.items()) ^ set(attendus.items()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rafraichir", action="store_true", help="redemande tout, même ce qui est déjà là")
    d, gws = collecter(p.parse_args().rafraichir)
    n, points, faux = controler(d, gws)
    print(f"{d} : journées {gws[0]} à {gws[-1]}, {len(list(d.glob('element-summary-*')))} joueurs")
    print(f"{n} matchs récompensés, {points} points, {faux} désaccord(s) avec les seuils {SEUILS}")
