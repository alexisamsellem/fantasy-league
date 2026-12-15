# -*- coding: utf-8 -*-
"""Décisions de la semaine, à partir de points DÉJÀ prévus.

Même contrat que les autres modules d'optimisation : on reçoit les lignes du
contrat de projections sous un scénario donné, on applique les règles FPL, on
ne juge jamais si les prévisions sont crédibles — c'est le rôle de
`evaluation`. Aucune donnée brute, aucun snapshot, aucun accès réseau.

Une seule fonction publique, `weekly_decision`, parce que l'évaluation doit
pouvoir rejouer TOUTE la décision de la semaine sous chaque scénario en un
appel : capitaine et arbitrage de transfert changent ensemble, les mesurer
séparément donnerait une stabilité fausse.
"""

from .squad import armband, pick_xi
from .transfers import transfer_scan


def _at_gw(row, gw):
    """Ligne de contrat vue à une GW : `ep` devient l'EP de cette GW seule."""
    return dict(row, ep=row["eps"][gw])


def shortlist(rows, squad_ids, gw, per_position=None):
    """Présélection du marché : meilleurs EP de la GW de décision, par poste.

    Sans limite explicite, tout le marché participe au scan un-pour-un.
    Le tri sur la première GW ne sert alors qu’à départager les égalités."""
    ranked = sorted((_at_gw(r, gw) for r in rows if r["id"] not in squad_ids),
                    key=lambda r: -r["ep"])
    out = []
    for et in (1, 2, 3, 4):
        out.extend([r for r in ranked if r["element_type"] == et][:per_position])
    return out


def weekly_decision(rows, squad_ids, bank, gws, per_position=None,
                    selling_prices=None):
    """XI, banc, brassard et arbitrage de transfert pour la GW `gws[0]`.

    `rows` : lignes du contrat sous UN scénario (`ProjectionSet.rows_for`).
    `squad_ids` : les 15 joueurs réellement détenus, dans l'ordre d'entrée.

    `missing_ids` remonte les joueurs de l'effectif absents du contrat — radiés
    du championnat, ou identifiants inconnus. Ils ne sont pas projetables ; le
    fait est retourné tel quel, jamais absorbé en silence.
    """
    gw = gws[0]
    by_id = {r["id"]: r for r in rows}
    squad_ids = list(squad_ids)
    missing = [pid for pid in squad_ids if pid not in by_id]
    squad = [_at_gw(by_id[pid], gw) for pid in squad_ids if pid in by_id]

    for player in squad:
        if selling_prices and player["id"] in selling_prices:
            player["selling_price"] = selling_prices[player["id"]]
    xi, bench = pick_xi(squad)
    band = armband(xi)

    market = shortlist(rows, set(squad_ids), gw, per_position)
    horizon_eps = {r["id"]: {g: by_id[r["id"]]["eps"][g] for g in gws}
                   for r in squad + market}
    transfer = transfer_scan(squad, market, horizon_eps, bank)

    top = transfer["candidates"][0] if transfer["candidates"] else None

    # Le XI d'AVANT n'est pas celui d'APRÈS. Un entrant meilleur que le sortant
    # entre presque toujours dans le onze, et il en déplace un autre — parfois
    # en changeant la formation. Afficher le seul XI d'avant à côté d'un
    # transfert recommandé donne une feuille de match fausse, et laisse le
    # joueur vendu sur le banc affiché. Le second XI est donc calculé ici, là
    # où l'échange est décidé.
    apres = None
    if top and transfer["decision"] == "transférer":
        squad_apres = [top["in"] if p["id"] == top["out"]["id"] else p
                       for p in squad]
        xi_a, bench_a = pick_xi(squad_apres)
        band_a = armband(xi_a)
        apres = {"squad": squad_apres, "xi": xi_a, "bench": bench_a,
                 "armband": band_a, "out": top["out"], "in": top["in"],
                 "captain_change": band_a["captain"]["id"] != band["captain"]["id"],
                 "vice_change": band_a["vice"]["id"] != band["vice"]["id"],
                 "xi_in": [p["id"] for p in xi_a
                           if p["id"] not in {x["id"] for x in xi}],
                 "xi_out": [p["id"] for p in xi
                            if p["id"] not in {x["id"] for x in xi_a}]}

    final_band = apres["armband"] if apres else band
    final_xi = apres["xi"] if apres else xi
    return {
        "gw": gw, "horizon": list(gws),
        "squad": squad, "xi": xi, "bench": bench, "armband": band,
        "apres_transfert": apres,
        "transfer": transfer, "horizon_eps": horizon_eps,
        "market_size": len(market), "missing_ids": missing,
        # Empreinte comparable d'un scénario à l'autre (voir evaluation).
        "captain_id": final_band["captain"]["id"],
        "xi_ids": {p["id"] for p in final_xi},
        "decision": transfer["decision"],
        # Le couple n'est comparable entre scénarios que s'il est RECOMMANDÉ :
        # sous « conserver », deux meilleurs candidats sous le seuil qui
        # diffèrent décrivent la même action — ne rien faire.
        "swap": ((top["out"]["id"], top["in"]["id"])
                 if top and transfer["decision"] == "transférer" else None),
    }
