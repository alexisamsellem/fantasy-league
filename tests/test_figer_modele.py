# -*- coding: utf-8 -*-
"""La trace hebdomadaire du modèle des mails : complète, et sans rien de personnel."""

import gzip
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

CALCUL = all(importlib.util.find_spec(m) for m in ("numpy", "scipy"))


@unittest.skipUnless(CALCUL, "numpy et scipy absents")
class FigerModeleTests(unittest.TestCase):
    def test_chaque_joueur_a_ses_points_et_rien_d_autre(self):
        from scripts.figer_modele import figer
        from tests.snapshot_invente import GW, ecrire
        with tempfile.TemporaryDirectory() as d:
            parsed = ecrire(Path(d))
            x = json.loads(gzip.decompress(figer(parsed, d).read_bytes()))
        self.assertEqual(set(x), {"gw", "journees", "connu_au", "points"})
        self.assertEqual((x["gw"], x["journees"][0]), (GW, GW))
        self.assertEqual(len(x["points"]), len(parsed["bootstrap"]["elements"]))


if __name__ == "__main__":
    unittest.main()
