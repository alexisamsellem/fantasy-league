# -*- coding: utf-8 -*-
"""Le modèle entraîné : jamais noté sur une saison qu'il a vue, jamais d'avenir."""

import copy
import unittest

import numpy as np

from simulateur import donnees, modele
from simulateur.partie import jouer
from simulateur.politique import Politique
from simulateur.tests.fabrique import saison


class ModeleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entraine = modele.entrainer([saison(1), saison(2)], horizon=2)

    def test_brouiller_l_avenir_ne_change_aucune_prevision(self):
        s = saison()
        faux = copy.deepcopy(s)
        for gw in (4, 5, 6):
            for l in faux.lignes[gw].values():
                l.update(points=99, minutes=1, titulaire=0, bps=99, menace=500.0,
                         creation=500.0, xg=9.0, xa=9.0, bonus=3)
        faux.matchs = [m._replace(buts_dom=9, buts_ext=0) if m.gw >= 4 else m
                       for m in faux.matchs]
        np.testing.assert_array_equal(modele.variables(s.vue(4), [4, 5])[1],
                                      modele.variables(faux.vue(4), [4, 5])[1])

    def test_une_saison_n_est_jamais_dans_son_propre_entrainement(self):
        for s in donnees.SAISONS:
            self.assertNotIn(s, modele.saisons_entrainement(s))
            self.assertNotIn(donnees.EXAMEN, modele.saisons_entrainement(s))

    def test_l_ordre_du_temps_peut_etre_impose(self):
        self.assertEqual(modele.saisons_entrainement("2022-23", passe_seul=True),
                         ("2020-21", "2021-22"))

    def test_un_club_au_repos_rapporte_zero(self):
        s = saison()
        s.matchs = [m for m in s.matchs if m.gw != 3 or 1 not in (m.domicile, m.exterieur)]
        p = modele.prevoir(self.entraine, s.vue(3), [3, 4])
        self.assertEqual(p[101][0], 0)
        self.assertNotEqual(p[101][1], 0)

    def test_deux_matchs_comptent_double(self):
        """Dans le modèle et dans sa version embarquée."""
        from simulateur import export
        s = saison()
        v = s.vue(3)
        club = v.club[101]
        for prevoir in (lambda v: modele.prevoir(self.entraine, v, [3]),
                        lambda v: export.charger()(v, [3])):
            simple = prevoir(v)[101][0]
            double = copy.copy(v)
            double.calendrier = {3: v.calendrier[3] + [m for m in v.calendrier[3] if club in m]}
            self.assertAlmostEqual(prevoir(double)[101][0], 2 * simple, places=5)

    def test_le_modele_joue_une_saison_legale(self):
        m = modele.Modele("test", entraine=self.entraine)
        p = jouer(saison(), Politique(m, horizon=2))
        self.assertEqual(len(p.journees), 6)


if __name__ == "__main__":
    unittest.main()
