#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prépare une journée FPL : quel joker, quels transferts, quel onze.

    python3 scripts/preparer_gw.py --manager <numéro>

Le numéro est celui de l'adresse de la page Points (`/entry/<numéro>/`), ou la
variable d'environnement FPL_TEAM_ID. L'équipe, la banque, les transferts
gratuits, les jokers restants et les prix de vente sont lus dans l'API publique
à la dernière deadline. Après un Free Hit, l'équipe d'avant est reprise. Ce qui
a déjà été fait pour la journée à venir reste invisible.

La collecte prend environ une minute ; `--snapshot DOSSIER` la réutilise.
Exige numpy et scipy.

Les choix suivent le modèle des mails, jugé dans le simulateur. L'ancien moteur
(`moteur`) est affiché comme second avis."""

import argparse
import importlib.util
import os
import sys
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from fpl_advisor import envois, systeme, weekly                    # noqa: E402
from fpl_advisor.api import get_json                               # noqa: E402

JOKERS = {**envois.JOKERS, None: "aucun joker"}
ACTUALISATION = 0.85
VALEUR_TRANSFERT = 1.0         # points : ce que vaut un transfert gardé, comme dans les mails


def lire_noms(texte):
    """« Raya/ARS, O'Nien/SUN » → [(nom, club)]."""
    out = [tuple(x.strip().rsplit("/", 1)) for x in texte.split(",") if x.strip()]
    if any(len(x) != 2 for x in out):
        raise SystemExit("Écrire chaque joueur sous la forme Nom/CLUB, par exemple Raya/ARS.")
    return out


def lire_manager(numero, parsed):
    """Ajoute à `parsed` ce que l'API publique dit du manager."""
    derniere = parsed["last_closed_gw"]

    def lire(chemin):
        data, erreur = get_json(f"/entry/{numero}{chemin}")
        if data is None:
            raise SystemExit(f"Équipe illisible : {erreur}")
        return data
    picks = lire(f"/event/{derniere}/picks/")
    avant = lire(f"/event/{derniere - 1}/picks/") if picks.get("active_chip") == "freehit" else None
    return dict(parsed, my={"picks": picks, "picks_avant_freehit": avant,
                            "history": lire("/history/"), "transfers": lire("/transfers/")})


def situation(parsed):
    """Ce que le manager possède avant la prochaine deadline."""
    gw, picks = parsed["next_gw"], systeme.effectif_permanent(parsed)
    f = next(k for k, (a, b) in enumerate(systeme.FENETRES) if a <= gw <= b)
    return {"ids": [p["element"] for p in picks["picks"]],
            "banque": (picks.get("entry_history") or {}).get("bank") or 0,
            "libres": systeme.transferts_libres(parsed["my"]["history"]),
            "jokers": sorted(j for k, j in systeme.jokers_restants(parsed, gw) if k == f),
            "ventes": weekly.selling_prices(dict(parsed, my=dict(parsed["my"], picks=picks)))}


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


def choisir_joker(gw, jokers, plan, valeurs):
    """Autant de jokers que de journées : le meilleur part maintenant. Sinon, on
    suit le calendrier des mails, et il dit le plus souvent d'attendre."""
    fin = next(b for a, b in systeme.FENETRES if a <= gw <= b)
    if len(jokers) >= fin - gw + 1:
        return max(jokers, key=valeurs.get)
    return plan.get(gw)


def conseillee(options):
    """La plus forte valeur ; à égalité, le moins de transferts."""
    return max(options, key=lambda o: (o["valeur"], -len(o["paires"])))


def comparer(parsed, ids, banque, libres, jokers, marge=0, joker=None, ventes=None, absents=()):
    import numpy as np
    from simulateur import direct
    from simulateur.partie import Etat, appliquer
    from simulateur.politique import Politique, plan_jokers
    from simulateur.regles import transferts_suivants

    saison, gw, _ = direct.charger(parsed["run_dir"], garder=ids)
    vue = saison.vue(gw)
    gws, ep, present = systeme.previsions(parsed, vue)
    avis = {"modèle": ep}
    moteur = _moteur(parsed, gws)
    if moteur:
        avis["moteur"] = {i: moteur.get(i, np.zeros(len(gws))) for i in vue.joueurs}
    for a in avis.values():
        for i in absents:
            a[i] = np.concatenate([[0.0], a[i][1:]])
    off = {e["id"]: e for e in parsed["bootstrap"]["elements"]}
    ventes = {i: (ventes or {}).get(i, vente_prudente(off[i])) for i in ids}
    banque = max(0, banque - marge)
    f = next(k for k, (a, b) in enumerate(systeme.FENETRES) if a <= gw <= b)
    etat = Etat({i: systeme.achat_equivalent(ventes[i], vue.prix[i]) for i in ids},
                banque, libres, {(f, j) for j in jokers})
    ep0 = {i: e[:1] for i, e in ep.items()}

    def garder(j):
        """Aucun transfert. Sans solveur : 4 joueurs d'un même club restent
        permis tant qu'on ne touche à rien (un transfert réel en janvier)."""
        onze = Politique._onze(list(ids), {i: ep[i][0] for i in ids}, vue.poste)
        return Politique(None)._decision(vue, etat, list(ids), onze, ep0, j)

    def decider(j, n):
        p = Politique(lambda v, g: {i: x[:len(g)] for i, x in ep.items()}, horizon=len(gws),
                      actualisation=ACTUALISATION, valeur_transfert=VALEUR_TRANSFERT,
                      max_payants=0, max_transferts=n)
        p.plan = {gw: j} if j else {}
        try:
            d = p.decider(vue, etat)
        except RuntimeError:                 # aucune équipe légale avec si peu de transferts
            return None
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

    def options(j):
        gratuit = j in ("wildcard", "freehit")
        base, out = garder(None if gratuit else j), []
        for n in [None] if gratuit else range(libres + 1):
            d = decider(j, 15) if gratuit else garder(j) if n == 0 else decider(j, n)
            if d is None:
                continue
            cout = 0 if gratuit else VALEUR_TRANSFERT * len(d.entrants)
            out.append({
                "n_max": n, "d": d, "points": float(journee(d)), "suite": float(suite(d)),
                "valeur": float(journee(d) + suite(d) - cout),
                "gain": {a: float(journee(d, e) + suite(d, e) - journee(base, e) - suite(base, e))
                         for a, e in avis.items()},
                "paires": systeme._paires(d.sortants, d.entrants, vue.poste),
                "reste": banque + sum(ventes[i] for i in d.sortants)
                - sum(vue.prix[i] for i in d.entrants)})
        return out

    choix = {j: options(j) for j in [None, *jokers]}
    table = sorted(({"joker": j, **conseillee(o)} for j, o in choix.items()),
                   key=lambda x: -x["valeur"])
    plan = plan_jokers(vue.calendrier, gw, etat.jokers)
    retenu = joker or choisir_joker(gw, jokers, plan, {x["joker"]: x["valeur"] for x in table})
    return {"gw": gw, "deadline": next(e["deadline_time"] for e in parsed["events"]
                                       if e["id"] == gw),
            "jokers": table, "retenu": retenu, "plan": plan, "transferts": choix[retenu],
            "banque": banque, "libres": libres, "ids": ids, "vue": vue, "saison": saison,
            "ep": ep, "avis": list(avis), "off": off, "ventes": ventes, "present": present,
            "libres_apres": transferts_suivants(
                libres, len(conseillee(choix[retenu])["paires"]), retenu)}


def _alertes(r, equipe):
    vue, gw, out = r["vue"], r["gw"], []
    derniere = vue.passe[max(vue.passe)]
    for i in equipe:
        e, n = r["off"][i], []
        if r["present"][i][0] < 1:
            n.append(f"présence {r['present'][i][0]:.0%} ({e['news']})")
        if i in derniere and derniere[i]["minutes"] < 45:
            n.append(f"{derniere[i]['minutes']:.0f} min la dernière fois")
        if (e.get("yellow_cards"), gw <= 19) == (4, True) or (e.get("yellow_cards") == 9 and gw <= 32):
            n.append("à un jaune de la suspension")
        if n:
            out.append(f"- {vue.noms[i]} : {', '.join(n)}")
    return out or ["- aucune"]


def texte(r):
    vue, nom = r["vue"], lambda i: r["vue"].noms[i]                # noqa: E731
    prix = lambda x: f"{x / 10:.1f}"                               # noqa: E731
    paris = datetime.fromisoformat(r["deadline"].replace("Z", "+00:00")).astimezone(envois.PARIS)
    suite = ", ".join(f"{JOKERS[j]} GW{g}" for g, j in sorted(r["plan"].items())
                      if g > r["gw"] and j != r["retenu"])
    out = [f"# GW{r['gw']} — deadline {paris:%d/%m à %H h %M} (Paris)", "",
           f"Transferts gratuits {r['libres']}, banque {prix(r['banque'])} M£. Ensuite, "
           f"{r['libres_apres']} gratuit(s) pour la journée suivante si tu suis la ligne ★.", "",
           f"## Joker conseillé : {JOKERS[r['retenu']]}", "",
           "Chaque ligne compte les meilleurs transferts gratuits. Hors dernière limite, un "
           "joker se garde pour sa date, même s'il rapporte aujourd'hui."
           + (f" Ensuite : {suite}." if suite else ""), "",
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
        n = "illimité" if o["n_max"] is None else o["n_max"]
        out.append(f"| {n}{marque} | {t} | {o['points']:.1f} | {g} | {prix(o['reste'])} |")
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
    ap.add_argument("--manager", type=int, default=os.environ.get("FPL_TEAM_ID") or None,
                    help="numéro de l'équipe ; par défaut FPL_TEAM_ID")
    ap.add_argument("--equipe", help='à défaut de numéro : "Raya/ARS, Tzolakis/HUL, …", 15 joueurs')
    ap.add_argument("--banque", type=float, help="M£, si différente")
    ap.add_argument("--libres", type=int, help="transferts gratuits, si différents dans l'app")
    ap.add_argument("--jokers", nargs="*", choices=[j for j in JOKERS if j],
                    help="jokers encore jouables, si différents")
    ap.add_argument("--joker", choices=[j for j in JOKERS if j], help="impose le joker")
    ap.add_argument("--absents", default="", help='"Nom/CLUB, …" : comptés absents cette journée')
    ap.add_argument("--marge", type=float, default=0.0,
                    help="M£ gardés de côté si l'app affiche un budget plus bas")
    ap.add_argument("--snapshot", help="réutilise une collecte")
    a = ap.parse_args(argv)
    if not a.manager and not (a.equipe and a.libres is not None):
        ap.error("donner --manager, ou --equipe avec --libres")
    if not all(importlib.util.find_spec(m) for m in ("numpy", "scipy")):
        raise SystemExit("Il manque numpy ou scipy : python3 -m pip install numpy scipy")
    from fpl_advisor.collect import collect_public, load_public_snapshot
    dossier = a.snapshot or collect_public(RACINE / "data", with_history=True)
    parsed = load_public_snapshot(dossier, RACINE / "reference" / "team_priors.csv")
    s = (situation(lire_manager(a.manager, parsed)) if a.manager
         else {"banque": 0, "jokers": [], "ventes": {}})
    if a.equipe:
        s["ids"] = identifiants(lire_noms(a.equipe), parsed)
    for cle, v in (("libres", a.libres), ("jokers", a.jokers),
                   ("banque", None if a.banque is None else round(a.banque * 10))):
        if v is not None:
            s[cle] = v
    if len(s["ids"]) != 15:
        raise SystemExit(f"{len(s['ids'])} joueurs lus, il en faut 15.")
    print(texte(comparer(parsed, **s, marge=round(a.marge * 10), joker=a.joker,
                         absents=identifiants(lire_noms(a.absents), parsed))))
    print(f"\nCollecte : {dossier} (à repasser avec --snapshot)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
