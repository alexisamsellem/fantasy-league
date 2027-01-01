"""Oracles indépendants et cas limites, données artificielles seulement."""
import itertools
import random
import unittest

from fpl_advisor import mail, rivals, weekly
from fpl_advisor.demo import build_parsed
from fpl_advisor.optimization.squad import armband, pick_xi
from fpl_advisor.optimization.weekly import weekly_decision


def joueur(i, poste, pts, prix=50, joue=1.0):
    return dict(id=i, element_type=poste, team=i, web_name=str(i), now_cost=prix,
                p0=1-joue, p_play=joue, p60=joue, ep=pts[0], eps=dict(enumerate(pts)))


def effectif():
    return [joueur(i, t, [4, 4, 4]) for i, t in
            enumerate([1]*2 + [2]*5 + [3]*5 + [4]*3, 1)]


def decision(rows, **kw):
    return weekly_decision(rows, list(range(1, 16)), 0, [0, 1, 2], **kw)


class OptimumTests(unittest.TestCase):
    def test_110_couples_y_compris_un_capitaine_hors_top_5(self):
        rng = random.Random(130)
        for k in range(101):
            xi = [joueur(i, 3, [6-i/10 if not k else rng.random()*8],
                         joue=(.75 if i == 6 else 1) if not k else rng.random())
                  for i in range(11)]
            pairs = list(itertools.permutations(xi, 2))
            self.assertEqual(len(pairs), 110)
            best = max(c["ep"] + c["p0"] * v["ep"] for c, v in pairs)
            result = armband(xi)
            self.assertAlmostEqual(result["ev"], best)
            self.assertNotEqual(result["captain"]["id"], result["vice"]["id"])
            self.assertEqual(result["alternatives"][0]["ev"], best)
            if not k:
                self.assertEqual(result["captain"]["id"], 6)

    def test_banc_intervient_seulement_si_le_remplacant_joue(self):
        s = effectif()
        s[2:4] = [joueur(3, 2, [1.5], joue=.3), joueur(4, 2, [3])]
        s[11] = joueur(12, 3, [0], joue=0)
        _, b = pick_xi(s)
        self.assertEqual([p["id"] for p in b[1:]], [3, 4, 12])

    def test_pas_de_formation_sans_gardien(self):
        with self.assertRaises(ValueError):
            pick_xi(effectif()[2:])

    def test_rotation_gain_sur_le_onze_malgre_perte_individuelle(self):
        s = effectif()
        s[0] = joueur(1, 1, [9, 2, 9], 40)
        s[1] = joueur(2, 1, [8, 1, 8])
        r = decision(s + [joueur(16, 1, [0, 7, 0])])
        self.assertEqual(r["swap"], (2, 16))
        top = r["transfer"]["candidates"][0]
        self.assertEqual((top["delta3"], top["delta3_brut"]), (5, -10))

    def test_le_seizieme_achetable_change_le_brassard_et_le_onze(self):
        s = effectif() + [joueur(i, 4, [10, 1, 1], 51) for i in range(16, 31)]
        s += [joueur(31, 4, [9, 6, 6])]
        self.assertIsNone(decision(s, per_position=15)["swap"])
        r = decision(s)
        self.assertEqual(r["captain_id"], 31)
        self.assertIn(31, r["xi_ids"])
        self.assertNotIn(r["swap"][0], r["xi_ids"])
        self.assertIsNone(decision(s, selling_prices={i: 49 for i in (13, 14, 15)})["swap"])

    def test_stabilite_et_controle_portent_sur_le_bon_capitaine(self):
        parsed = build_parsed()
        c = weekly.build_contract(parsed)
        ids, _ = weekly.read_squad(parsed)
        available = next(i for i in c.player_ids() if i not in ids)
        c.meta(available)["team"] = 999
        for r in c.rows:
            if r.player_id == available:
                r.ep = 25
                r.p60 = .1
                r.scenarios = dict.fromkeys(c.scenario_names, 25)
        rec = weekly.build_from_contract(c, ids, 500)
        self.assertTrue(all(s["captain_id"] == available for s in rec["scenarios"]))
        check = next(q for q in rec["verdict"].checks if q.key == "capitaine_plausible")
        self.assertEqual(check.state, "bloqué")
        self.assertIn("ne pas jouer", mail.sujet(rec))
        self.assertIn("NE PAS JOUER", mail.render_texte(rec))
        self.assertNotIn("Ce que tu fais", mail.render_html(rec))


class CoutTests(unittest.TestCase):
    def setUp(self):
        self.mine = dict(history=dict(current=[dict(event=1, event_transfers=0),
                                               dict(event=2, event_transfers=1)], chips=[]),
                         picks=dict(picks=[dict(element=i) for i in (1, 2, 3)]),
                         transfers=[dict(event=2, element_in=2, element_in_cost=51, element_out=4)])
        self.parsed = dict(my=self.mine, last_closed_gw=2, bootstrap=dict(elements=[
            dict(id=1, now_cost=78, cost_change_start=3),
            dict(id=2, now_cost=53, cost_change_start=1),
            dict(id=3, now_cost=45, cost_change_start=-4)]))

    def test_arrondi_hausse_paire_impaire_et_baisse(self):
        self.assertEqual(weekly.selling_prices(self.parsed), {1: 76, 2: 52, 3: 45})

    def test_historique_incomplet_ou_tardif(self):
        self.mine["history"]["current"].pop(0)
        self.assertEqual(weekly.selling_prices(self.parsed), {2: 52})
        self.mine["transfers"] = []
        self.assertEqual(weekly.selling_prices(self.parsed), {})

    def test_on_ne_conseille_pas_sur_un_effectif_temporaire(self):
        from fpl_advisor.advise import build_recommendation
        parsed = build_parsed()
        parsed["my"]["picks"]["active_chip"] = "freehit"
        rec = build_recommendation(parsed)
        q = next(q for q in rec["verdict"].checks if q.key == "effectif_a_jour")
        self.assertEqual(q.state, "bloqué")
        self.assertIn("free hit", q.detail)

    def test_rachat_et_free_hit(self):
        self.mine["history"]["current"] += [dict(event=3, event_transfers=1),
                                             dict(event=4, event_transfers=1)]
        self.mine["history"]["chips"] = [dict(event=4, name="freehit")]
        self.mine["transfers"] += [dict(event=3, element_in=2, element_in_cost=53),
                                   dict(event=4, element_in=2, element_in_cost=45)]
        self.parsed["last_closed_gw"] = 4
        self.assertEqual(weekly.selling_prices(self.parsed)[2], 53)
        self.mine["picks"]["active_chip"] = "freehit"
        self.assertFalse(weekly.selling_prices(self.parsed))

    def test_apres_un_wildcard_les_prix_restent_connus(self):
        """FPL annonce 0 transfert la semaine du wildcard, mais les liste tous (A15)."""
        self.mine["history"]["current"].append(dict(event=3, event_transfers=0))
        self.mine["history"]["chips"] = [dict(event=3, name="wildcard")]
        self.mine["transfers"].append(dict(event=3, element_in=3, element_in_cost=41, element_out=5))
        self.parsed["last_closed_gw"] = 3
        self.assertEqual(weekly.selling_prices(self.parsed), {1: 76, 2: 52, 3: 43})

    def test_multiplicateurs_reels_banc_vice_et_triple(self):
        picks = [dict(element=1, multiplier=0, is_captain=True),
                 dict(element=2, multiplier=3), dict(element=3, multiplier=1)]
        rows, _ = rivals._exposure({7: dict(picks=dict(picks=picks))}, {}, set())
        self.assertEqual([(r["element"], r["eo_local"]) for r in rows], [(2, 3), (3, 1)])
