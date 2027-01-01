# -*- coding: utf-8 -*-
"""`scripts/preparer_gw.py` : comparer jokers et transferts sans rien réécrire."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

CALCUL = all(importlib.util.find_spec(m) for m in ("numpy", "scipy"))
CHEMIN = Path(__file__).resolve().parents[1] / "scripts" / "preparer_gw.py"


def _module():
    spec = importlib.util.spec_from_file_location("preparer_gw", CHEMIN)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class LectureTests(unittest.TestCase):
    def test_un_changement_se_dit_en_toutes_lettres(self):
        m = _module()
        self.assertEqual(m.lire_noms("Raya/ARS, O'Nien/SUN"), [("Raya", "ARS"), ("O'Nien", "SUN")])
        with self.assertRaisesRegex(SystemExit, "Nom/CLUB"):
            m.lire_noms("Raya")

    def test_apres_un_free_hit_l_equipe_d_avant_revient(self):
        m = _module()
        picks = lambda g, chip: {"active_chip": chip, "entry_history": {"bank": g},  # noqa: E731
                                 "picks": [{"element": g}]}
        api = {"/entry/5/event/19/picks/": picks(19, "freehit"),
               "/entry/5/event/18/picks/": picks(18, None), "/entry/5/transfers/": [],
               "/entry/5/history/": {"chips": [{"event": 19, "name": "freehit"}], "current": [
                   {"event": g, "event_transfers": 0} for g in range(17, 20)]}}
        with mock.patch.object(m, "get_json", lambda c: (api[c], None)):
            s = m.situation(m.lire_manager(5, {"last_closed_gw": 19, "next_gw": 20,
                                               "bootstrap": {"elements": []}}))
        self.assertEqual((s["ids"], s["banque"], s["libres"]), ([18], 18, 2))
        self.assertEqual(s["jokers"], ["3xc", "bboost", "wildcard"])   # free hit interdit en GW20

    def test_un_joker_attend_sa_date_sauf_s_il_va_etre_perdu(self):
        f, v = _module().choisir_joker, {"bboost": 9, "freehit": 12, "wildcard": 20, "3xc": 1}
        self.assertIsNone(f(20, list(v), {28: "wildcard", 29: "bboost"}, v))
        self.assertEqual(f(28, list(v), {28: "wildcard", 29: "bboost"}, v), "wildcard")
        self.assertEqual(f(18, ["bboost", "freehit"], {18: "bboost", 19: "freehit"}, v), "freehit")
        self.assertIsNone(f(19, [], {}, v))

    def test_prix_de_vente_prudent_quand_l_achat_est_inconnu(self):
        f = _module().vente_prudente
        self.assertEqual([f({"now_cost": 60, "cost_change_start": c}) for c in (4, 3, 0, -2)],
                         [58, 58, 60, 60])


@unittest.skipUnless(CALCUL, "numpy et scipy absents")
class CalculTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.snapshot_invente import ecrire, effectif
        from simulateur.tests.fabrique import saison
        cls.m, cls.tmp = _module(), tempfile.TemporaryDirectory()
        cls.parsed = ecrire(Path(cls.tmp.name))
        cls.ids = effectif(saison(5, gws=22))
        cls.r = cls.m.comparer(cls.parsed, cls.ids, banque=30, libres=3,
                               jokers=["bboost", "freehit"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_chaque_joker_et_l_absence_de_joker_sont_compares(self):
        self.assertEqual({j["joker"] for j in self.r["jokers"]}, {None, "bboost", "freehit"})
        forces = [j for j in self.r["jokers"] if j["joker"]]
        self.assertEqual(self.r["retenu"], max(forces, key=lambda j: j["valeur"])["joker"])

    def test_les_transferts_restent_gratuits_legaux_et_dans_le_budget(self):
        r = self.m.comparer(self.parsed, self.ids, banque=30, libres=3, jokers=[])
        self.assertEqual([o["n_max"] for o in r["transferts"]], [0, 1, 2, 3])
        for o in r["transferts"]:
            self.assertLessEqual(len(o["paires"]), o["n_max"])
            self.assertGreaterEqual(o["reste"], 0)
            self.assertAlmostEqual(o["valeur"], o["points"] + o["suite"] - len(o["paires"]))
        self.assertEqual(r["transferts"][0]["paires"], [])
        n = len(self.m.conseillee(r["transferts"])["paires"])
        self.assertEqual(r["libres_apres"], 3 - n + 1)

    def test_apres_un_free_hit_les_journees_suivantes_sont_celles_de_mon_equipe(self):
        sans = self.m.comparer(self.parsed, self.ids, banque=30, libres=0, jokers=["freehit"])
        suite = {j["joker"]: j["suite"] for j in sans["jokers"]}
        self.assertAlmostEqual(suite["freehit"], suite[None])
        self.assertEqual(sans["libres_apres"], 0 if sans["retenu"] else 1)

    def test_un_transfert_gratuit_garde_vaut_un_point(self):
        o = [{"valeur": g - n, "paires": [0] * n} for n, g in enumerate((0, 2, 6.9, 7.9, 8.4))]
        self.assertEqual(len(self.m.conseillee(o)["paires"]), 2)

    def test_un_absent_annonce_ne_joue_pas(self):
        cap = self.m.conseillee(self.r["transferts"])["d"].capitaine
        r = self.m.comparer(self.parsed, self.ids, banque=30, libres=3, jokers=[], absents=[cap])
        self.assertNotIn(cap, self.m.conseillee(r["transferts"])["d"].equipe[:11])

    def test_quatre_joueurs_du_meme_club_ne_font_pas_planter(self):
        """Un transfert réel en janvier peut mettre un 4e joueur dans un club."""
        from tests.snapshot_invente import ecrire
        with tempfile.TemporaryDirectory() as d:
            parsed = ecrire(Path(d))
            el = {e["id"]: e for e in parsed["bootstrap"]["elements"]}
            clubs = [el[i]["team"] for i in self.ids]
            plein = max(set(clubs), key=clubs.count)
            for i in [i for i in self.ids if el[i]["team"] != plein][:4 - clubs.count(plein)]:
                el[i]["team"] = plein
            (Path(d) / "bootstrap-static.json").write_text(json.dumps(parsed["bootstrap"]), "utf-8")
            r = self.m.comparer(parsed, self.ids, banque=30, libres=1, jokers=["bboost"])
        self.assertEqual(r["transferts"][0]["paires"], [])

    def test_les_blesses_detenus_sont_signales(self):
        r = dict(self.r, present={**self.r["present"], self.ids[0]: [0.25]},
                 off={**self.r["off"], self.ids[0]: {"news": "Genou"}})
        self.assertIn("présence 25% (Genou)", " ".join(self.m._alertes(r, self.ids)))

    def test_le_rapport_tient_sur_un_ecran(self):
        t = self.m.texte(self.r)
        self.assertLess(len(t.splitlines()), 70)
        self.assertIn("Bench Boost", t)
        self.assertIn("(Paris)", t)

    def test_la_marge_reduit_le_budget(self):
        r = self.m.comparer(self.parsed, self.ids, banque=30, libres=1, jokers=[], marge=30)
        self.assertEqual(r["banque"], 0)


if __name__ == "__main__":
    unittest.main()
