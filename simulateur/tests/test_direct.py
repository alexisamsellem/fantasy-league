# -*- coding: utf-8 -*-
"""Lecture de la saison en cours depuis un snapshot (inventé ici)."""

import json
import tempfile
import unittest
from pathlib import Path

from simulateur import direct


SAISON = "2025/26"


def _snapshot(d):
    def ecrire(nom, x):
        (Path(d) / f"{nom}.json").write_text(json.dumps(x), encoding="utf-8")
    joueur = {"id": 7, "element_type": 2, "web_name": "Def", "code": 70, "team": 2,
              "now_cost": 51, "selected_by_percent": "10.0", "transfers_in_event": 30,
              "transfers_out_event": 5, "status": "d", "chance_of_playing_next_round": 75,
              "news": ""}
    ecrire("bootstrap-static", {
        "events": [{"id": 1, "is_next": False, "deadline_time": "2026-08-21T17:30:00Z"},
                   {"id": 2, "is_next": True}],
        "teams": [{"id": 1, "name": "A", "short_name": "A"},
                  {"id": 2, "name": "B", "short_name": "B"}],
        "elements": [joueur, dict(joueur, id=8, status="u")], "total_players": 1000})
    f = {"team_h": 1, "team_a": 2}
    ecrire("fixtures", [dict(f, id=1, event=1, team_h_score=0, team_a_score=2),
                        dict(f, id=2, event=2, team_h_score=None, team_a_score=None)])
    h = dict.fromkeys(("goals_scored", "assists", "bonus", "yellow_cards", "red_cards",
                       "saves", "bps", "threat", "creativity", "expected_goals",
                       "expected_assists"), 0)
    passe = {"minutes": 900, "total_points": 40, "bonus": 2}
    ecrire("element-summary-7", {"history_past": [
        dict(passe, season_name="2024/25"), dict(passe, season_name=SAISON, minutes=1800)],
        "history": [dict(
        h, fixture=1, round=1, was_home=False, value=50, selected=90, transfers_in=1,
        transfers_out=2, minutes=90, starts=1, total_points=8,
        defensive_contribution=11)]})


class DirectTests(unittest.TestCase):
    def test_passe_connu_et_journee_a_venir_vide(self):
        with tempfile.TemporaryDirectory() as d:
            _snapshot(d)
            s, gw, dispo = direct.charger(d, reference="/inexistant.csv")
        self.assertEqual((gw, dispo), (2, {7: 0.75}))
        v = s.vue(gw)
        self.assertEqual((v.passe[1][7]["points"], v.passe[1][7]["club"]), (8, 2))
        self.assertEqual(v.passe[1][7]["defcon"], 2)
        self.assertEqual((v.prix[7], v.selection[7], v.achats[7]), (51, 100.0, 30))
        self.assertEqual(s.lignes[2][7]["minutes"], 0)
        self.assertEqual(s.precedente[7]["minutes"], 1800)
        self.assertEqual((s.matchs[0].buts_dom, s.matchs[0].buts_ext), (0, 2))

    def test_disponibilite(self):
        self.assertEqual(direct.disponibilite("a"), 1)
        self.assertEqual(direct.disponibilite("i"), 0)
        self.assertEqual(direct.disponibilite("d", None, "Knee - 25% chance of playing"), .25)


if __name__ == "__main__":
    unittest.main()
