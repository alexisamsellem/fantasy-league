#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prépare une journée FPL : quel joker, quels transferts, quel onze.

    python3 scripts/preparer_gw.py --audit GW19-audit-effectif-*.md --libres 5 \\
        --jokers bboost freehit

Collecte les données publiques du moment (environ 75 s), puis rend une page.
`--snapshot DOSSIER` réutilise la dernière collecte. Exige numpy et scipy.

Deux prévisions indépendantes sont affichées : le modèle des mails (`modèle`)
et l'ancien moteur (`moteur`). Les choix se font sur leur moyenne. Un écart de
moins de 2 points entre deux options est du bruit."""

import argparse
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from fpl_advisor import systeme                                    # noqa: E402

JOKERS = {"wildcard": "Wildcard", "freehit": "Free Hit", "bboost": "Bench Boost",
          "3xc": "Triple Captain", None: "aucun joker"}
ACTUALISATION = 0.85
BRUIT = 2.0                    # points : en dessous, deux options se valent


def lire_noms(texte):
    """« Raya/ARS, O'Nien/SUN » → [(nom, club)]."""
    out = [tuple(x.strip().rsplit("/", 1)) for x in texte.split(",") if x.strip()]
    if any(len(x) != 2 for x in out):
        raise SystemExit("Écrire chaque joueur sous la forme Nom/CLUB, par exemple Raya/ARS.")
    return out


def lire_audit(texte):
    """(équipe, banque en dixièmes) depuis l'audit du robot."""
    bloc = texte.split("### Effectif détenu", 1)[1].split("\n### ", 1)[0]
    equipe = [(c[1], c[3]) for l in bloc.splitlines()
              if l.startswith("| ") and len(c := [x.strip() for x in l.split("|")]) > 4
              and c[2] in ("GB", "DEF", "MIL", "ATT")]
    m = re.search(r"([\d.]+) M£ en banque", texte)
    return equipe, round(float(m[1]) * 10) if m else 0


def identifiants(noms, parsed):
    clubs = {t["id"]: t["short_name"] for t in parsed["bootstrap"]["teams"]}
    ids = []
    for nom, club in noms:
        t = [e["id"] for e in parsed["bootstrap"]["elements"]
             if e["web_name"] == nom and clubs[e["team"]] == club]
        if len(t) != 1:
            raise SystemExit(f"{nom}/{club} : {len(t)} joueur(s) trouvé(s) dans FPL.")
        ids += t
    return ids


def vente_prudente(e):
    """Prix de vente si le joueur a été acheté à son prix de début de saison."""
    return e["now_cost"] - (max(0, e.get("cost_change_start") or 0) + 1) // 2


def _moteur(parsed, gws):
    """Seconde opinion. None si le snapshot n'a pas ce que lit l'ancien moteur."""
    from fpl_advisor.forecasting import build_projection_set
    import numpy as np
    try:
        c = build_projection_set(parsed, gws)
    except Exception as e:                                         # noqa: BLE001
        print(f"Ancien moteur indisponible : {type(e).__name__} : {e}", file=sys.stderr)
        return None
    ep = {}
    for r in c.rows:
        ep.setdefault(r.player_id, np.zeros(len(gws)))[gws.index(r.gw)] = r.ep
    return ep


def comparer(parsed, ids, banque, libres, jokers, marge=0, joker=None):
    import numpy as np
    from simulateur import direct
    from simulateur.partie import Etat, appliquer
    from simulateur.politique import Politique

    saison, gw, _ = direct.charger(parsed["run_dir"], garder=ids)
    vue = saison.vue(gw)
    gws, modele, present = systeme.previsions(parsed, vue)
    avis = {"modèle": modele}
    moteur = _moteur(parsed, gws)
    if moteur:
        avis["moteur"] = {i: moteur.get(i, np.zeros(len(gws))) for i in vue.joueurs}
    ep = {i: np.mean([a[i] for a in avis.values()], axis=0) for i in vue.joueurs}
    off = {e["id"]: e for e in parsed["bootstrap"]["elements"]}
    ventes = {i: vente_prudente(off[i]) for i in ids}
    banque = max(0, banque - marge)
    f = next(k for k, (a, b) in enumerate(systeme.FENETRES) if a <= gw <= b)
    etat = Etat({i: systeme.achat_equivalent(ventes[i], vue.prix[i]) for i in ids},
                banque, libres, {(f, j) for j in jokers})

    def decider(j, n):
        p = Politique(lambda v, g: {i: x[:len(g)] for i, x in ep.items()}, horizon=len(gws),
                      actualisation=ACTUALISATION, valeur_transfert=0.0,
                      max_payants=0, max_transferts=n)
        p.plan = {gw: j} if j else {}
        d = p.decider(vue, etat)
        appliquer(etat, d, vue)
        return d

    def onze(equipe, k, e=ep):
        pts = {i: e[i][k] for i in equipe}
        o = Politique._onze(list(equipe), pts, vue.poste)
        return sum(pts[i] for i in o) + max(pts.values())

    def journee(d, e=ep):
        if d.joker == "bboost":
            return sum(e[i][0] for i in d.equipe) + max(e[i][0] for i in d.equipe)
        return onze(d.equipe, 0, e) + (max(e[i][0] for i in d.equipe) if d.joker == "3xc" else 0)

    def suite(d, e=ep):
        equipe = ids if d.joker == "freehit" else d.equipe
        return sum(ACTUALISATION ** k * onze(equipe, k, e) for k in range(1, len(gws)))

    essais = [(j, decider(j, 0)) for j in [None, *jokers]]
    table = sorted(({"joker": j, "points": float(journee(d)), "suite": float(suite(d)),
                     "d": d} for j, d in essais), key=lambda x: -x["points"])
    retenu = joker or (max((x for x in table if x["joker"]),
                           key=lambda x: x["points"] + x["suite"])["joker"] if jokers else None)
    base = next(x["d"] for x in table if x["joker"] is None) if retenu in (
        None, "wildcard", "freehit") else next(x["d"] for x in table if x["joker"] == retenu)
    options = []
    for n in [0] if retenu in ("wildcard", "freehit") else range(libres + 1):
        d = decider(retenu, n)
        gain = {a: float(journee(d, e) + suite(d, e) - journee(base, e) - suite(base, e))
                for a, e in avis.items()}
        options.append({
            "n_max": n, "d": d, "points": float(journee(d)), "gain": gain,
            "paires": systeme._paires(d.sortants, d.entrants, vue.poste),
            "reste": banque + sum(ventes[i] for i in d.sortants)
            - sum(vue.prix[i] for i in d.entrants)})
    return {"gw": gw, "deadline": next(e["deadline_time"] for e in parsed["events"]
                                       if e["id"] == gw),
            "jokers": table, "retenu": retenu, "transferts": options, "banque": banque,
            "libres": libres, "ids": ids, "vue": vue, "saison": saison, "ep": ep,
            "avis": list(avis), "off": off, "ventes": ventes, "present": present}


def conseillee(options):
    """Le moins de transferts possible, à moins de `BRUIT` points du meilleur."""
    moyenne = lambda o: sum(o["gain"].values()) / len(o["gain"])   # noqa: E731
    seuil = max(map(moyenne, options)) - BRUIT
    return next(o for o in options if moyenne(o) >= seuil)


def _alertes(r, equipe):
    vue, gw, out = r["vue"], r["gw"], []
    derniere = vue.passe[max(vue.passe)]
    for i in equipe:
        e, n = r["off"][i], []
        if r["present"][i][0] < 1:
            n.append(f"présence {r['present'][i][0]:.0%} ({e['news']})")
        if i in derniere and derniere[i]["minutes"] < 45:
            n.append(f"{derniere[i]['minutes']:.0f} min la dernière fois")
        if e.get("yellow_cards") == 4 and gw <= 19:
            n.append("à un jaune de la suspension")
        if n:
            out.append(f"- {vue.noms[i]} : {', '.join(n)}")
    return out or ["- aucune"]


def texte(r):
    vue, nom = r["vue"], lambda i: r["vue"].noms[i]                # noqa: E731
    prix = lambda x: f"{x / 10:.1f}"                               # noqa: E731
    out = [f"# GW{r['gw']} — deadline {r['deadline']} (UTC)", "",
           f"Transferts gratuits {r['libres']}, banque {prix(r['banque'])} M£, ventes estimées "
           f"prudemment. Prévisions : moyenne de {' et '.join(r['avis'])}.", "",
           "## Joker (équipe actuelle, sans transfert)", "",
           "| Joker | Points GW | Journées suivantes |", "|---|---|---|"]
    out += [f"| {JOKERS[j['joker']]} | {j['points']:.1f} | {j['suite']:.1f} |" for j in r["jokers"]]
    out += ["", f"## Transferts avec : {JOKERS[r['retenu']]}", "",
            f"| Max | Ventes → achats | Points GW | Gain total ({' / '.join(r['avis'])}) | Reste |",
            "|---|---|---|---|---|"]
    for o in r["transferts"]:
        t = ", ".join(f"{nom(a)} ({prix(r['ventes'][a])}) → {nom(b)} ({prix(vue.prix[b])})"
                      for a, b in o["paires"]) or "aucun"
        g = " / ".join(f"{x:+.1f}" for x in o["gain"].values())
        marque = " ★" if o is conseillee(r["transferts"]) else ""
        out.append(f"| {o['n_max']}{marque} | {t} | {o['points']:.1f} | {g} | {prix(o['reste'])} |")
    d = conseillee(r["transferts"])["d"]
    out += ["", f"## Équipe ★ (C {nom(d.capitaine)}, V {nom(d.vice)})", "",
            "Onze : " + ", ".join(f"{nom(i)} {r['ep'][i][0]:.1f}" for i in
                                  sorted(d.equipe[:11], key=lambda i: vue.poste[i])),
            "Banc : " + ", ".join(f"{nom(i)} {r['ep'][i][0]:.1f}" for i in d.equipe[11:]),
            "", "## Alertes", ""]
    return "\n".join(out + _alertes(r, sorted(set(r["ids"]) | set(d.equipe)))[:25])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--audit", help="GW<n>-audit-effectif-*.md du robot : équipe et banque")
    src.add_argument("--equipe", help='"Raya/ARS, Tzolakis/HUL, …", 15 joueurs')
    ap.add_argument("--banque", type=float, help="M£, si différente de l'audit")
    ap.add_argument("--libres", type=int, required=True, help="transferts gratuits affichés par l'app")
    ap.add_argument("--jokers", nargs="*", default=[], choices=[j for j in JOKERS if j],
                    help="jokers encore jouables cette journée")
    ap.add_argument("--joker", choices=[j for j in JOKERS if j], help="impose le joker")
    ap.add_argument("--marge", type=float, default=0.0,
                    help="M£ gardés de côté si l'app affiche un budget plus bas")
    ap.add_argument("--snapshot", help="réutilise une collecte")
    a = ap.parse_args(argv)
    from fpl_advisor.collect import collect_public, load_public_snapshot
    dossier = a.snapshot or collect_public(RACINE / "data", with_history=True)
    parsed = load_public_snapshot(dossier, RACINE / "reference" / "team_priors.csv")
    noms, banque = lire_audit(Path(a.audit).read_text("utf-8")) if a.audit else (
        lire_noms(a.equipe), 0)
    if a.banque is not None:
        banque = round(a.banque * 10)
    if len(noms) != 15:
        raise SystemExit(f"{len(noms)} joueurs lus, il en faut 15.")
    print(texte(comparer(parsed, identifiants(noms, parsed), banque, a.libres, a.jokers,
                         round(a.marge * 10), a.joker)))
    print(f"\nCollecte : {dossier} (à repasser avec --snapshot)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
