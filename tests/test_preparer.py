# -*- coding: utf-8 -*-
"""`scripts/preparer_gw.py` : comparer jokers et transferts sans rien réécrire."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

CALCUL = all(importlib.util.find_spec(m) for m in ("numpy", "scipy"))
CHEMIN = Path(__file__).resolve().parents[1] / "scripts" / "preparer_gw.py"


def _module():
    spec = importlib.util.spec_from_file_location("preparer_gw", CHEMIN)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


AUDIT = """# Effectif GW19–GW22
- Valeur d'équipe reconstituée : **99.6 M£** (99.3 M£ d'effectif + 0.3 M£ en banque)

### Effectif détenu (15 joueurs)

| Joueur | Poste | Club | Prix |
|---|---|---|---|
| Raya | GB | ARS | 6.2 |
| O'Nien | DEF | SUN | 3.9 |

### Effectif reconstruit (15 joueurs)

| Joueur | Poste | Club | Prix |
|---|---|---|---|
| Autre | GB | LIV | 5.5 |
"""


class LectureTests(unittest.TestCase):
    def test_l_equipe_et_la_banque_viennent_du_rapport_du_robot(self):
        self.assertEqual(_module().lire_audit(AUDIT), ([("Raya", "ARS"), ("O'Nien", "SUN")], 3))

    def test_un_changement_se_dit_en_toutes_lettres(self):
        m = _module()
        self.assertEqual(m.lire_noms("Raya/ARS, O'Nien/SUN"), [("Raya", "ARS"), ("O'Nien", "SUN")])
        with self.assertRaisesRegex(SystemExit, "Nom/CLUB"):
            m.lire_noms("Raya")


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
        pts = [j["points"] for j in self.r["jokers"]]
        self.assertEqual(pts, sorted(pts, reverse=True))

    def test_les_transferts_restent_gratuits_legaux_et_dans_le_budget(self):
        self.assertEqual([o["n_max"] for o in self.r["transferts"]], [0, 1, 2, 3])
        for o in self.r["transferts"]:
            self.assertLessEqual(len(o["paires"]), o["n_max"])
            self.assertGreaterEqual(o["reste"], 0)
        self.assertEqual(self.r["transferts"][0]["paires"], [])

    def test_a_gain_presque_egal_on_garde_ses_transferts(self):
        o = [{"n_max": n, "gain": {"a": g, "b": g}} for n, g in enumerate((0, 2, 6.9, 8.3, 8.4))]
        self.assertEqual(self.m.conseillee(o)["n_max"], 2)
        self.assertEqual(self.m.conseillee(o[:1])["n_max"], 0)

    def test_le_rapport_tient_sur_un_ecran(self):
        t = self.m.texte(self.r)
        self.assertLess(len(t.splitlines()), 70)
        self.assertIn("Bench Boost", t)

    def test_la_marge_reduit_le_budget(self):
        r = self.m.comparer(self.parsed, self.ids, banque=30, libres=1, jokers=[], marge=30)
        self.assertEqual(r["banque"], 0)


if __name__ == "__main__":
    unittest.main()
