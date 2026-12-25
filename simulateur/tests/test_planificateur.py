# -*- coding: utf-8 -*-
"""Le planificateur : prépare les jokers et garde ses transferts pour plus tard."""

import unittest

import numpy as np

from simulateur import regles
from simulateur.partie import Etat, appliquer, jouer
from simulateur.planificateur import Planificateur
from simulateur.politique import Politique
from simulateur.strategies import STRATEGIES
from simulateur.tests.fabrique import saison


class _Fixe:
    """Prévisions imposées : {(joueur, journée): points}, 3 points sinon."""
    nom = "fixe"

    def __init__(self, exceptions=None, base=3.0):
        self.e, self.base = exceptions or {}, base

    def __call__(self, vue, gws):
        return {i: np.array([self.e.get((i, g), self.base) for g in gws]) for i in vue.joueurs}


def _depart(s, politique):
    """L'effectif de la journée 1, et l'état avant la journée 2."""
    p = jouer(s, politique, gws=[1, 2])
    return p.etats[2]


class PlanificateurTests(unittest.TestCase):
    def test_une_saison_entiere_est_legale(self):
        p = jouer(saison(), Planificateur(STRATEGIES["moyenne"], horizon=3))
        self.assertEqual(len(p.journees), 6)

    def test_le_wildcard_prepare_le_banc_renforce_suivant(self):
        s = saison()
        def banc_gw4(cls):
            p = jouer(s, cls(STRATEGIES["devin"], horizon=3,
                             jokers={3: "wildcard", 4: "bboost"}), gws=[1, 2, 3, 4])
            return sum(s.lignes[4][i]["points"] for i in p.journees[3].decision.equipe[11:])
        self.assertGreater(banc_gw4(Planificateur), banc_gw4(Politique))

    def test_il_attend_quand_l_achat_ne_sert_que_la_semaine_suivante(self):
        s = saison()
        etat = _depart(s, Planificateur(_Fixe(), horizon=3, jokers=False))
        v = s.vue(2)
        cible = next(i for i in v.joueurs if i not in etat.effectif and v.poste[i] == 4
                     and v.prix[i] <= 45)
        # Rien à gagner en GW2, tout en GW3 : acheter tout de suite ou attendre
        # rapporte autant, mais attendre garde une information de plus.
        pol = Planificateur(_Fixe({(cible, 3): 12.0, (cible, 2): 0.0}), horizon=3, jokers=False)
        pol.commencer(s)
        self.assertNotIn(cible, pol.decider(v, etat).entrants)

    def test_un_transfert_payant_seulement_s_il_rapporte_plus_que_son_cout(self):
        s = saison()
        etat = _depart(s, Planificateur(_Fixe(), horizon=2, jokers=False))
        etat = Etat(etat.effectif, etat.banque + 500, 0, etat.jokers)
        v = s.vue(2)
        cible = next(i for i in v.joueurs if i not in etat.effectif and v.poste[i] == 3)
        def entrants(points):
            pol = Planificateur(_Fixe({(cible, 2): points}), horizon=2, jokers=False)
            pol.commencer(s)
            d = pol.decider(v, etat)
            appliquer(etat, d, v)
            return d.entrants
        self.assertEqual(entrants(4.0), [])
        self.assertIn(cible, entrants(15.0))

    def test_le_free_hit_ne_touche_pas_au_plan(self):
        s = saison()
        p = jouer(s, Planificateur(STRATEGIES["moyenne"], horizon=3, jokers={3: "freehit"}))
        self.assertEqual(p.etats[3].effectif, p.etats[4].effectif)
        self.assertEqual(p.etats[4].libres, regles.transferts_suivants(
            p.etats[3].libres, 0, "freehit"))


if __name__ == "__main__":
    unittest.main()
