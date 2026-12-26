# -*- coding: utf-8 -*-
"""Le modèle embarqué doit prévoir exactement comme l'original."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from simulateur import export, modele
from simulateur.politique import plan_jokers
from simulateur.tests.fabrique import saison


class ExportTests(unittest.TestCase):
    def test_memes_previsions_que_scikit_learn(self):
        ex = [saison(1), saison(2)]
        m = {g: modele.entrainer(ex, genre=g, horizon=2) for g in ("lineaire", "arbres")}
        v = saison().vue(4)
        _, X = modele.variables(v, [4, 5])
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "m.npz"
            export.ecrire(m["lineaire"], m["arbres"], ["a"], f)
            fige = export.charger(f)
        attendu = np.mean([m[g]["estimateur"].predict(X[:, m[g]["colonnes"]]) for g in m], axis=0)
        np.testing.assert_allclose(fige.predire(X), attendu, rtol=1e-5, atol=1e-6)


class JokersRestantsTests(unittest.TestCase):
    CAL = {g: [] for g in range(1, 39)}

    def test_plan_complet_inchange_au_depart(self):
        self.assertEqual(plan_jokers(self.CAL),
                         plan_jokers(self.CAL, 1, {(f, j) for f in (0, 1) for j in
                                                   ("wildcard", "freehit", "bboost", "3xc")}))

    def test_trois_jokers_pour_trois_journees(self):
        p = plan_jokers(self.CAL, 17, {(0, "wildcard"), (0, "bboost"), (0, "freehit")})
        self.assertEqual({g: j for g, j in p.items() if g < 20},
                         {17: "wildcard", 18: "bboost", 19: "freehit"})

    def test_trop_de_jokers_on_garde_les_plus_utiles(self):
        p = plan_jokers(self.CAL, 18, {(0, j) for j in ("wildcard", "bboost", "3xc", "freehit")})
        self.assertEqual(p, {18: "wildcard", 19: "bboost"})

    def test_un_joker_deja_joue_ne_revient_pas(self):
        p = plan_jokers(self.CAL, 18, {(0, "freehit")})
        self.assertEqual(p, {18: "freehit"})


if __name__ == "__main__":
    unittest.main()
