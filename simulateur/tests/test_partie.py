# -*- coding: utf-8 -*-
"""Déroulé d'une saison : légalité, capital, jokers, et surtout AUCUNE fuite."""

import copy
import unittest

from simulateur import donnees, regles
from simulateur.partie import Decision, DecisionIllegale, appliquer, jouer
from simulateur.politique import Politique, plan_jokers
from simulateur.strategies import STRATEGIES
from simulateur.tests.fabrique import saison


def _jouer(s, nom, **k):
    return jouer(s, Politique(STRATEGIES[nom], horizon=2, **k))


class LegaliteTests(unittest.TestCase):
    def setUp(self):
        self.s = saison()
        self.partie = _jouer(self.s, "moyenne", jokers=False)
        self.etat = self.partie.etats[2]             # avant la journée 2
        self.vue = self.s.vue(2)
        self.equipe = list(self.partie.journees[0].decision.equipe)

    def _decision(self, **k):
        base = dict(entrants=[], sortants=[], equipe=self.equipe,
                    capitaine=self.equipe[1], vice=self.equipe[2], joker=None)
        base.update(k)
        return Decision(**base)

    def test_une_decision_sans_transfert_est_acceptee(self):
        appliquer(self.etat, self._decision(), self.vue)

    def test_budget_depasse_refuse(self):
        self.etat.banque = -10_000
        i = self.equipe[1]
        j = next(p for p in self.vue.joueurs if p not in self.equipe
                 and self.vue.poste[p] == self.vue.poste[i])
        with self.assertRaisesRegex(DecisionIllegale, "budget"):
            appliquer(self.etat, self._decision(
                entrants=[j], sortants=[i],
                equipe=[j if x == i else x for x in self.equipe]), self.vue)

    def test_joueur_non_possede_refuse(self):
        j = next(p for p in self.vue.joueurs if p not in self.equipe)
        with self.assertRaisesRegex(DecisionIllegale, "effectif"):
            appliquer(self.etat, self._decision(
                equipe=self.equipe[:-1] + [j]), self.vue)

    def test_un_joker_joue_disparait(self):
        apres, _, _ = appliquer(self.etat, self._decision(joker="3xc"), self.vue)
        self.assertEqual(self.etat.jokers - apres.jokers, {(0, "3xc")})

    def test_le_capitaine_est_le_mieux_note_du_onze(self):
        ep = {i: [float(i % 7)] for i in self.equipe}
        onze = Politique._onze(self.equipe, {i: v[0] for i, v in ep.items()}, self.vue.poste)
        d = Politique(None)._decision(self.vue, self.etat, self.equipe, onze, ep, None)
        self.assertEqual(ep[d.capitaine][0], max(ep[i][0] for i in d.equipe[:11]))
        self.assertGreaterEqual(ep[d.vice][0], max(ep[i][0] for i in d.equipe[2:11]))

    def test_un_joker_ne_sert_qu_une_fois_par_fenetre(self):
        self.etat.jokers.discard((0, "3xc"))
        with self.assertRaisesRegex(DecisionIllegale, "joker"):
            appliquer(self.etat, self._decision(joker="3xc"), self.vue)

    def test_capitaine_sur_le_banc_refuse(self):
        with self.assertRaisesRegex(DecisionIllegale, "capitaine"):
            appliquer(self.etat, self._decision(capitaine=self.equipe[12]), self.vue)


class CapitalTests(unittest.TestCase):
    def test_vente_a_moitie_de_la_hausse_et_achat_au_prix_du_jour(self):
        s = saison()
        p = _jouer(s, "moyenne", jokers=False)
        for avant, j in zip(p.etats.values(), p.journees):
            if not j.decision.entrants or j.gw == 1:
                continue
            prix = s.vue(j.gw).prix
            attendu = (avant.banque
                       + sum(regles.prix_vente(avant.effectif[i], prix[i])
                             for i in j.decision.sortants)
                       - sum(prix[i] for i in j.decision.entrants))
            self.assertEqual(j.banque, attendu)
            return
        self.fail("aucun transfert joué : le test ne vérifie rien")

    def test_le_free_hit_rend_l_effectif_d_avant(self):
        s = saison()
        p = jouer(s, Politique(STRATEGIES["moyenne"], horizon=2,
                               jokers={3: "freehit"}))
        self.assertEqual(p.etats[3].effectif, p.etats[4].effectif)
        self.assertNotEqual(set(p.journees[2].decision.equipe),
                            set(p.etats[3].effectif))


class PasDeFuiteTests(unittest.TestCase):
    """Si l'avenir change, les décisions passées ne doivent pas bouger."""

    def test_brouiller_l_avenir_ne_change_aucune_decision(self):
        s = saison()
        faux = copy.deepcopy(s)
        for gw in (4, 5, 6):
            for l in faux.lignes[gw].values():
                l.update(points=99 - l["points"], minutes=90 - l["minutes"],
                         titulaire=1 - l["titulaire"], buts=5, xg=5.0)
        faux.matchs = [m._replace(buts_dom=9, buts_ext=0) if m.gw >= 4 else m
                       for m in faux.matchs]
        for nom in STRATEGIES:
            if nom in ("devin",):
                continue
            with self.subTest(nom):
                a, b = _jouer(s, nom), _jouer(faux, nom)
                self.assertEqual([j.decision for j in a.journees[:4]],
                                 [j.decision for j in b.journees[:4]])

    def test_le_devin_est_bien_repere_par_ce_test(self):
        s = saison()
        faux = copy.deepcopy(s)
        for l in faux.lignes[4].values():
            l["points"] = 99 - l["points"]
        self.assertNotEqual([j.decision for j in _jouer(s, "devin").journees],
                            [j.decision for j in _jouer(faux, "devin").journees])

    def test_la_vue_ne_contient_que_le_passe(self):
        v = saison().vue(3)
        self.assertEqual(sorted(v.passe), [1, 2])
        self.assertTrue(all(m.gw < 3 for m in v.resultats))
        self.assertTrue(all(len(m) == 2 for g in v.calendrier.values() for m in g))


class DoublesCacheesTests(unittest.TestCase):
    def test_un_match_deplace_n_apparait_qu_a_son_annonce(self):
        s = saison()
        m = next(m for m in s.matchs if m.gw == 6)
        match, s.origines = (m.domicile, m.exterieur), {(m.domicile, m.exterieur): 4}
        ou = lambda gw: [g for g, ms in s.vue(gw).calendrier.items() if match in ms]  # noqa: E731
        self.assertEqual([ou(g) for g in (1, 3, 5)], [[6], [6], [6]])
        s.preavis = 2
        self.assertEqual([ou(g) for g in (1, 3, 4, 5)], [[4], [], [6], [6]])


class SaisonTests(unittest.TestCase):
    def test_connaitre_l_avenir_ecrase_le_hasard(self):
        s = saison()
        self.assertGreater(_jouer(s, "devin").total,
                           _jouer(s, "hasard").total + 50)

    def test_le_total_est_la_somme_des_journees_moins_les_couts(self):
        p = _jouer(saison(), "forme")
        self.assertEqual(p.total, sum(j.points - j.cout for j in p.journees))

    def test_la_variation_change_la_partie_mais_reste_reproductible(self):
        s = saison()
        a, b, c = (_jouer(s, "moyenne", variation=v).total for v in (1, 1, 2))
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_la_politique_des_mails_fait_au_plus_un_transfert_gratuit(self):
        p = _jouer(saison(), "forme", max_transferts=1, max_payants=0)
        self.assertEqual(max(len(j.decision.entrants) for j in p.journees[1:]), 1)
        self.assertEqual(sum(j.cout for j in p.journees), 0)

    def test_plan_jokers_un_par_journee_et_chaque_joker_deux_fois(self):
        plan = plan_jokers({g: [] for g in range(1, 39)})
        self.assertEqual(sorted(plan.values()), sorted(regles.JOKERS * 2))
        for f in (0, 1):
            self.assertEqual(len({c for g, c in plan.items()
                                  if regles.fenetre(g) == f}), 4)

    def test_les_jokers_visent_les_journees_doubles_et_blanches(self):
        cal = {g: [(c, c + 10) for c in range(1, 11)] for g in range(1, 39)}
        cal[34] = cal[34] + cal[34]                      # dix clubs jouent deux fois
        cal[36] = cal[36] + cal[36][:5]
        cal[30] = cal[30][:4]                            # douze clubs au repos
        plan = {j: g for g, j in plan_jokers(cal).items() if g >= 20}
        self.assertEqual(plan, {"bboost": 34, "wildcard": 33, "3xc": 36, "freehit": 30})

    def test_la_saison_d_examen_est_verrouillee(self):
        with self.assertRaisesRegex(PermissionError, "examen"):
            donnees.charger("2025-26")


if __name__ == "__main__":
    unittest.main()
