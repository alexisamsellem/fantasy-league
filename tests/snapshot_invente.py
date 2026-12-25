# -*- coding: utf-8 -*-
"""Un snapshot complet mais entièrement inventé, à la veille de la GW18."""

import json
from collections import Counter

from simulateur.tests.fabrique import saison

GW = 18


def effectif(s):
    """15 joueurs peu chers, légaux, tirés de la saison inventée."""
    prix = s.vue(GW).prix
    out, clubs = [], Counter()
    for poste, n in ((1, 2), (2, 5), (3, 5), (4, 3)):
        for i in sorted((i for i in s.postes if s.postes[i] == poste), key=lambda i: prix[i]):
            if sum(s.postes[j] == poste for j in out) < n and clubs[i // 100] < 3:
                out.append(i)
                clubs[i // 100] += 1
    return out


def ecrire(d, chips=(), picks_chip=None):
    """Écrit les fichiers lus par `simulateur.direct` et rend le `parsed`."""
    s = saison(5, gws=22)
    ecr = lambda nom, x: (d / f"{nom}.json").write_text(json.dumps(x), encoding="utf-8")  # noqa: E731
    jour = s.lignes[GW]
    events = [{"id": g, "is_next": g == GW, "deadline_time": f"2026-12-{g:02d}T11:00:00Z"}
              for g in range(1, 23)]
    elements = [{
        "id": i, "element_type": s.postes[i], "web_name": s.noms[i], "code": i,
        "team": i // 100, "now_cost": l["prix"], "cost_change_start": 0,
        "selected_by_percent": f"{l['selection'] / 1000:.1f}",
        "transfers_in_event": l["achats"], "transfers_out_event": l["ventes"],
        "status": "a", "chance_of_playing_next_round": None, "news": ""}
        for i, l in jour.items()]
    boot = {"events": events, "elements": elements, "total_players": 100000,
            "teams": [{"id": c, "name": n, "short_name": n} for c, n in s.clubs.items()]}
    fixtures, historique = [], {i: [] for i in s.postes}
    for k, m in enumerate(s.matchs):
        passe = m.gw < GW
        fixtures.append({"id": k, "event": m.gw, "team_h": m.domicile, "team_a": m.exterieur,
                         "finished": passe, "team_h_score": m.buts_dom if passe else None,
                         "team_a_score": m.buts_ext if passe else None})
        for i in s.postes if passe else ():
            if i // 100 in (m.domicile, m.exterieur):
                l = s.lignes[m.gw][i]
                historique[i].append({
                    "fixture": k, "round": m.gw, "was_home": i // 100 == m.domicile,
                    "value": l["prix"], "selected": l["selection"],
                    "transfers_in": l["achats"], "transfers_out": l["ventes"],
                    "minutes": l["minutes"], "starts": l["titulaire"],
                    "total_points": l["points"], "goals_scored": 0, "assists": 0, "bonus": 0,
                    "yellow_cards": 0, "red_cards": 0, "saves": 0, "bps": l["bps"],
                    "threat": l["menace"], "creativity": l["creation"], "expected_goals": 0,
                    "expected_assists": 0, "defensive_contribution": 0})
    ecr("bootstrap-static", boot)
    ecr("fixtures", fixtures)
    for i, h in historique.items():
        ecr(f"element-summary-{i}", {"history": h, "history_past": []})
    picks = {"active_chip": picks_chip, "entry_history": {"bank": 30},
             "picks": [{"element": i} for i in effectif(s)]}
    return {"run_dir": str(d), "next_gw": GW, "last_closed_gw": GW - 1, "events": events,
            "bootstrap": boot, "my": {
                "picks": picks, "picks_avant_freehit": picks, "transfers": [],
                "history": {"chips": [{"event": g, "name": c} for g, c in chips],
                            "current": [{"event": g, "event_transfers": 0}
                                        for g in range(1, GW)]}}}
