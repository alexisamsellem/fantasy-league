# -*- coding: utf-8 -*-
"""Tests courts des cotes et d'Understat. Ignorés si les données manquent.

    python -m unittest recherche.tests.test_marche
"""

import unittest
from datetime import datetime, timedelta, timezone

from recherche import collecte_cotes as cotes
from recherche import marche
from recherche.collecte_commun import SAISONS, SORTIE, date_utc, lire

DONNEES = ((SORTIE / "cotes/avant-match-2025-26.csv").exists()
           and (SORTIE / "understat/joueurs-2025-26.csv").exists())


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


class Regles(unittest.TestCase):
    def test_releve_probable_et_prudence(self):
        samedi = utc(2024, 1, 13, 15)
        self.assertEqual(cotes.releve_probable(samedi), utc(2024, 1, 12, 17))
        self.assertEqual(cotes.releve_probable(utc(2024, 1, 15, 20)),
                         utc(2024, 1, 12, 17))                               # lundi
        self.assertEqual(cotes.releve_probable(utc(2024, 1, 31, 20)),
                         utc(2024, 1, 30, 13))                               # mercredi
        limite = utc(2024, 1, 13, 11)
        self.assertTrue(cotes.connue(samedi, limite))
        self.assertFalse(cotes.connue(utc(2024, 1, 15, 20), limite))   # lundi : trop loin
        self.assertFalse(cotes.connue(utc(2024, 1, 17, 20), limite))   # 2e de la semaine

    def test_poisson_retrouve_les_buts(self):
        lh, la = cotes.buts_de(cotes._modele(1.8, 0.9))
        self.assertAlmostEqual(lh, 1.8, delta=0.01)
        self.assertAlmostEqual(la, 0.9, delta=0.01)


@unittest.skipUnless(DONNEES, "données non collectées")
class Donnees(unittest.TestCase):
    def test_380_matchs_relies(self):
        for saison in SAISONS:
            with self.subTest(saison=saison):
                l = lire(SORTIE / f"cotes/avant-match-{saison}.csv")
                self.assertEqual(len(l), 380)
                self.assertEqual(len({x["fixture"] for x in l}), 380)
                self.assertFalse(set(cotes.CLOTURE) & set(l[0]))
                self.assertEqual(
                    len(lire(SORTIE / f"understat/equipes-{saison}.csv")), 760)

    def test_buts_attendus_seulement_si_connus(self):
        b = marche.buts_attendus("2023-24", 1, avance_h=0)
        self.assertTrue(b)
        self.assertTrue(all(0 < x < 6 and 0 < y < 6 for x, y in b.values()))
        connus = sum(len(marche.buts_attendus("2023-24", g, 0)) for g in range(1, 39))
        self.assertTrue(250 < connus < 380, connus)

    def test_avance_respectee(self):
        for saison in SAISONS:
            with self.subTest(saison=saison):
                l = {(int(x["club_dom"]), int(x["club_ext"])): x
                     for x in lire(SORTIE / f"cotes/avant-match-{saison}.csv")}
                for gw in range(1, 39):
                    tot = marche.buts_attendus(saison, gw, 0)
                    tard = marche.buts_attendus(saison, gw)
                    self.assertLessEqual(set(tard), set(tot))
                    self.assertEqual(set(tard),
                                     set(marche.proba_sans_but_encaisse(saison, gw)))
                    for k in tard:
                        self.assertLess(date_utc(l[k]["releve_probable"]),
                                        marche._deadline(saison, gw) - timedelta(hours=16))

    def test_understat_sans_avenir(self):
        for saison in SAISONS:
            with self.subTest(saison=saison):
                self.assertEqual(marche.understat(saison, 1), [])
                limite = marche._deadline(saison, 10)
                l = marche.understat(saison, 10)
                self.assertTrue(l)
                self.assertTrue(all(x["coup_envoi"] < limite for x in l))
                self.assertLess(len(l), len(marche.understat(saison, 20)))
                self.assertLess(len(marche.understat(saison, 20)),
                                len(marche.understat(saison, None)))

    def test_sans_donnee_differe_de_zero(self):
        l = marche.understat("2024-25", None)
        manque = [x for x in l if not x["donnee"]]
        self.assertGreater(len(manque), 1000)
        self.assertTrue(all(x["xg"] is None and x["minutes"] is None and x["joueur"]
                            for x in manque))
        self.assertTrue(all(x["xg"] is not None for x in l if x["donnee"]))
        self.assertTrue(any(x["xg"] == 0 for x in l if x["donnee"]))

    def test_minutes_coherentes_avec_fpl(self):
        from recherche.collecte_understat import fpl
        f = fpl()["2023-24"]
        ecarts = [abs(x["minutes"] - f[x["joueur"]]["matchs"][x["fixture"]][0])
                  for x in marche.understat("2023-24", None)
                  if x["donnee"] and x["joueur"]
                  and x["fixture"] in f[x["joueur"]]["matchs"]]
        self.assertGreater(len(ecarts), 10000)
        self.assertGreater(sum(e <= 10 for e in ecarts) / len(ecarts), 0.95)


if __name__ == "__main__":
    unittest.main()
