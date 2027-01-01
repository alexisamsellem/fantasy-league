# -*- coding: utf-8 -*-
"""Le nouveau système : modèle entraîné, politique simple, plan de jokers.

C'est le candidat qui a réussi l'examen final (docs/superpowers/specs/
2026-12-25-examen-final.md) : +5,2 points par journée contre l'ancienne règle
des mails, sur six saisons. Une seule chose s'y ajoute, impossible à rejouer
sur les archives : les blessures et suspensions annoncées par FPL.

Il a besoin de numpy et scipy. S'ils manquent, ou si quoi que ce soit échoue,
`conseiller` rend l'erreur et le mail de l'ancien calcul part quand même."""

import re
from datetime import datetime, timezone

PREMIERE_GW = 18                 # avant, les mails ne changent pas
COMPARAISON_JUSQU_A = 20         # l'ancien calcul reste affiché à côté
HORIZON = 5
FENETRES = ((1, 19), (20, 38))
MOIS = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul",
                                    "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}


class Indisponible(RuntimeError):
    pass


# ------------------------------------------------ la situation du manager ----

def transferts_libres(historique):
    """Transferts gratuits pour la prochaine journée, recomptés depuis le début.

    Même règle que `simulateur/regles.py`, vérifiée sur 640 équipes réelles."""
    jokers = {c["event"]: c["name"] for c in historique.get("chips") or []}
    libres = None
    for r in sorted(historique.get("current") or [], key=lambda r: r["event"]):
        if libres is None:                          # première journée du manager
            libres = 1
        elif jokers.get(r["event"]) not in ("wildcard", "freehit"):
            libres = min(5, max(0, libres - r["event_transfers"]) + 1)
    if libres is None:
        raise Indisponible("historique du manager vide")
    return libres


def achat_equivalent(vente, actuel):
    """Un prix d'achat qui redonne exactement ce prix de vente."""
    return actuel if vente >= actuel else 2 * vente - actuel


def effectif_permanent(parsed):
    """Les picks de l'équipe qui sera là la semaine prochaine."""
    my = parsed.get("my") or {}
    picks = my.get("picks")
    if picks and picks.get("active_chip") == "freehit":
        picks = my.get("picks_avant_freehit")
    if not picks or not picks.get("picks"):
        raise Indisponible("équipe permanente illisible")
    return picks


def _jour(annee, mois, jour):
    """Minuit UTC ce jour-là. Le 29 février devient le 1er mars s'il n'existe pas."""
    try:
        return datetime(annee, mois, jour, tzinfo=timezone.utc)
    except ValueError:
        return datetime(annee, mois + 1, 1, tzinfo=timezone.utc)


def presence(joueur, deadlines):
    """P(disponible) pour chaque journée, d'après le statut officiel."""
    n = len(deadlines)
    statut, chance = joueur["status"], joueur.get("chance_of_playing_next_round")
    if statut == "a":
        return [1] * n
    p = (chance if chance is not None else 50 if statut == "d" else 0) / 100
    if statut == "d":                        # incertain : une journée
        return [p] + [1] * (n - 1)
    m = re.search(r"(?:Expected back|Suspended until) (\d{1,2}) (\w{3})", joueur.get("news") or "")
    if not m or m[2] not in MOIS:            # sans date : une suspension dure une journée
        return [p] + [int(statut == "s")] * (n - 1)
    out = [p]
    for d in list(deadlines.values())[1:]:
        d = datetime.fromisoformat(d.replace("Z", "+00:00"))
        # L'année n'est pas donnée : on prend le retour le plus proche.
        retours = [_jour(d.year + k, MOIS[m[2]], int(m[1])) for k in (-1, 0, 1)]
        out.append(int(min(retours, key=lambda r: abs(r - d)) <= d))
    return out


def jokers_restants(parsed, gw):
    """{(fenêtre, joker)} jouables. FPL refuse un free hit deux journées de suite."""
    joues = ((parsed.get("my") or {}).get("history") or {}).get("chips") or []
    f = lambda g: next(i for i, (a, b) in enumerate(FENETRES) if a <= g <= b)  # noqa: E731
    return {(i, j) for i in (0, 1) for j in ("wildcard", "freehit", "bboost", "3xc")
            if i >= f(gw)
            and not (j == "freehit" and i == f(gw)
                     and any(c["name"] == j and c["event"] == gw - 1 for c in joues))
            } - {(f(c["event"]), c["name"]) for c in joues}


# ------------------------------------------------------------- le conseil ----

def _ancien(rec):
    """Ce que l'ancien calcul aurait dit, en deux lignes."""
    tr = rec.get("transfer") or {}
    c = (tr.get("candidates") or [None])[0]
    band = ((rec.get("apres_transfert") or rec).get("armband") or {}).get("captain") or {}
    return {"transfert": (f"{c['out']['web_name']} → {c['in']['web_name']}"
                          if tr.get("decision") == "transférer" and c else "aucun"),
            "capitaine": band.get("web_name", "?")}


def _paires(sortants, entrants, poste):
    """Associe chaque vente à un achat du même poste, pour l'affichage."""
    reste, out = list(entrants), []
    for s in sorted(sortants, key=lambda i: poste[i]):
        e = next(i for i in reste if poste[i] == poste[s])
        reste.remove(e)
        out.append((s, e))
    return out


def previsions(parsed, vue):
    """(journées, points prévus, présence) du modèle embarqué, blessures comprises."""
    import numpy as np

    from simulateur import export

    gws = [g for g in range(vue.gw, vue.gw + HORIZON) if g in vue.calendrier]
    dates = {e["id"]: e["deadline_time"] for e in parsed["events"]}
    officiels = {e["id"]: e for e in parsed["bootstrap"]["elements"]}
    present = {i: np.array(presence(officiels[i], {g: dates[g] for g in gws}), float)
               for i in vue.joueurs}
    brut = export.charger()(vue, gws)
    return gws, {i: brut[i] * present[i] for i in vue.joueurs}, present


def _calculer(parsed, rec):
    from simulateur import direct
    from simulateur.partie import Etat, appliquer
    from simulateur.politique import Politique, plan_jokers

    from . import weekly

    gw = parsed["next_gw"]
    picks = effectif_permanent(parsed)
    ids = [p["element"] for p in picks["picks"]]
    saison, _, _ = direct.charger(parsed["run_dir"], garder=ids)
    vue = saison.vue(gw)
    manquants = [i for i in ids if i not in vue.prix]
    if manquants:
        raise Indisponible(f"{len(manquants)} joueur(s) détenu(s) introuvable(s)")
    ventes = weekly.selling_prices(dict(parsed, my=dict(parsed["my"], picks=picks)))
    etat = Etat({i: achat_equivalent(ventes.get(i, vue.prix[i]), vue.prix[i]) for i in ids},
                (picks.get("entry_history") or {}).get("bank") or 0,
                transferts_libres(parsed["my"]["history"] or {}),
                jokers_restants(parsed, gw))

    gws, ep, present = previsions(parsed, vue)
    plan = plan_jokers(vue.calendrier, gw, etat.jokers)

    def decider(**k):
        p = Politique(lambda v, g: {i: x[:len(g)] for i, x in ep.items()}, horizon=HORIZON, **k)
        p.plan = plan
        d = p.decider(vue, etat)
        appliquer(etat, d, vue)              # refuse toute décision illégale
        return d

    def points(d):
        """Points attendus : le onze et le brassard de la journée."""
        joueurs = d.equipe if d.joker == "bboost" else d.equipe[:11]
        return sum(ep[i][0] for i in joueurs) + ep[d.capitaine][0] * (2 if d.joker == "3xc" else 1)

    def valeur(effectif):
        """Meilleur onze et capitaine de chaque journée de l'horizon."""
        total = 0.0
        for k in range(len(gws)):
            e = {i: ep[i][k] for i in effectif}
            total += sum(e[i] for i in Politique._onze(list(effectif), e, vue.poste))
            total += max(e.values())
        return total

    d = decider()
    cout = appliquer(etat, d, vue)[1]
    ligne = lambda i: {"id": i, "web_name": vue.noms[i],                       # noqa: E731
                       "element_type": vue.poste[i], "ep": float(ep[i][0])}
    if d.joker == "freehit":                 # l'équipe ne sert qu'une journée
        garde = Politique._onze(ids, {i: ep[i][0] for i in ids}, vue.poste)
        gain = points(d) - sum(ep[i][0] for i in garde) - max(ep[i][0] for i in garde)
    else:
        gain = valeur(d.equipe) - valeur(ids)
    fin = next(b for a, b in FENETRES if a <= gw <= b)
    return {
        "gw": gw, "joker": d.joker, "libres": etat.libres, "cout": cout,
        "transferts": [(ligne(s), ligne(e))
                       for s, e in _paires(d.sortants, d.entrants, vue.poste)],
        "xi": [ligne(i) for i in d.equipe[:11]], "bench": [ligne(i) for i in d.equipe[11:]],
        "armband": {"captain": ligne(d.capitaine), "vice": ligne(d.vice)},
        "attendu": float(points(d)), "gain": float(gain),
        "jokers_restants": {g: j for g, j in sorted(plan.items()) if gw <= g <= fin},
        # Au rappel, seuls ces joueurs peuvent faire changer le conseil.
        "surveiller": {str(i): float(present[i][0]) for i in d.equipe},
        "presences": {str(i): float(p[0]) for i, p in present.items() if p[0] < 1},
        "ancien": _ancien(rec)}


def conseiller(parsed, rec):
    """(conseil, erreur). (None, None) tant que le système n'est pas en service."""
    if parsed["next_gw"] < PREMIERE_GW or parsed.get("synthetic"):
        return None, None
    try:
        return _calculer(parsed, rec), None
    except Exception as e:                   # noqa: BLE001 — jamais bloquer un mail
        return None, f"{type(e).__name__} : {e}"
