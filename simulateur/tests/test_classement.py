# -*- coding: utf-8 -*-
import unittest

from simulateur import classement


def _res(methode, saison, points):
    return {"methode": methode, "saison": saison, "points": points, "total": sum(points)}


class ClassementTests(unittest.TestCase):
    def test_intervalle_centre_meme_si_l_ecart_est_en_debut_de_saison(self):
        ecarts = [30.0] * 3 + [0.0] * 35
        bas, haut = classement.intervalle([ecarts])
        moyenne = sum(ecarts) / 38
        self.assertLess(bas, moyenne)
        self.assertGreater(haut, moyenne)
        # Bien centré : la moyenne des tirages retombe sur la vraie moyenne.
        self.assertAlmostEqual(classement.moyennes_tirees([ecarts]).mean(), moyenne, delta=.25)

    def test_ecart_apparie_et_saisons_gagnees(self):
        res = [_res("a", "s1", [5, 5]), _res("popularite", "s1", [3, 5]),
               _res("a", "s2", [1, 1]), _res("popularite", "s2", [2, 2])]
        e, _, _, g, n = classement.comparer(res, "a", "popularite")
        self.assertEqual((e, g, n), (0.0, 1, 2))

    def test_le_tableau_classe_par_total(self):
        t = classement.tableau([_res("a", "s1", [9] * 5), _res("popularite", "s1", [3] * 5)])
        self.assertLess(t.index("| a |"), t.index("| popularite |"))


if __name__ == "__main__":
    unittest.main()
