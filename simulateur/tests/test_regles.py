# -*- coding: utf-8 -*-
"""Les règles FPL, vérifiées à la main puis sur 640 équipes réelles anonymes."""

import gzip
import json
import unittest
from collections import defaultdict
from pathlib import Path

from simulateur import regles
from simulateur.regles import Fiche

REELLES = Path(__file__).parent / "fixtures" / "equipes-reelles.json.gz"

# 1 gardien, 4 défenseurs, 4 milieux, 2 attaquants, puis banc : G, D, M, A.
POSTES = [1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 1, 2, 3, 4]


def _fiches(points=2, **absents):
    f = {i: Fiche(p, points, 90) for i, p in enumerate(POSTES)}
    for i in absents.get("absents", ()):
        f[i] = Fiche(POSTES[i], 0, 0)
    return f


class RemplacementsTests(unittest.TestCase):
    def _onze(self, fiches):
        return regles.onze_final(list(range(15)), fiches)

    def test_titulaire_absent_remplace_par_le_premier_du_banc(self):
        self.assertIn(12, self._onze(_fiches(absents=[5])))

    def test_un_gardien_ne_remplace_qu_un_gardien(self):
        onze = self._onze(_fiches(absents=[0]))
        self.assertIn(11, onze)
        self.assertEqual(len(onze), 11)

    def test_jamais_moins_de_trois_defenseurs(self):
        # Deux défenseurs absents, le remplaçant défenseur aussi : un seul des
        # deux peut être remplacé par un milieu.
        onze = self._onze(_fiches(absents=[1, 2, 12]))
        self.assertEqual(sum(POSTES[i] == 2 and i not in (1, 2) for i in onze), 2)
        self.assertEqual(len([i for i in onze if i in (13, 14)]), 1)


class PointsTests(unittest.TestCase):
    def _points(self, fiches, joker=None, cap=9, vice=5):
        return regles.points_equipe(list(range(15)), cap, vice, fiches, joker)

    def test_capitaine_double(self):
        self.assertEqual(self._points(_fiches()), 24)

    def test_vice_double_si_capitaine_absent(self):
        f = _fiches(absents=[9])
        f[5] = Fiche(3, 10, 90)
        # 9 titulaires à 2, le vice à 10 × 2, un remplaçant à 2.
        self.assertEqual(self._points(f), 9 * 2 + 20 + 2)

    def test_triple_capitaine_et_banc_renforce(self):
        self.assertEqual(self._points(_fiches(), "3xc"), 26)
        self.assertEqual(self._points(_fiches(), "bboost"), 32)


class CapitalTests(unittest.TestCase):
    def test_la_revente_ne_garde_que_la_moitie_de_la_hausse(self):
        self.assertEqual(regles.prix_vente(achat=50, actuel=53), 51)
        self.assertEqual(regles.prix_vente(achat=50, actuel=47), 47)

    def test_cumul_des_transferts(self):
        self.assertEqual(regles.transferts_suivants(1, 0, None), 2)
        self.assertEqual(regles.transferts_suivants(5, 0, None), 5)
        self.assertEqual(regles.transferts_suivants(1, 3, None), 1)


class EquipesReellesTests(unittest.TestCase):
    """640 équipes de vrais managers, GW1 à GW16 2026/27."""

    @classmethod
    def setUpClass(cls):
        d = json.loads(gzip.open(REELLES).read())
        cls.fiches = {int(g): {int(i): Fiche(p, pts, 1 if (mn or cartons) else 0)
                               for i, (p, pts, mn, cartons) in j.items()}
                      for g, j in d["joueurs"].items()}
        cls.equipes = d["equipes"]

    def test_les_points_officiels_sont_retrouves(self):
        faux = [(e["m"], e["gw"]) for e in self.equipes
                if regles.points_equipe(e["equipe"], e["cap"], e["vice"],
                                        self.fiches[e["gw"]], e["joker"]) != e["points"]]
        self.assertEqual(faux, [])

    def test_les_remplacements_officiels_sont_retrouves(self):
        faux = [(e["m"], e["gw"]) for e in self.equipes if e["joker"] != "bboost"
                and sorted(set(regles.onze_final(e["equipe"], self.fiches[e["gw"]]))
                           - set(e["equipe"][:11])) != e["rempl"]]
        self.assertEqual(faux, [])

    def test_les_transferts_payants_officiels_sont_retrouves(self):
        par_manager = defaultdict(dict)
        for e in self.equipes:
            par_manager[e["m"]][e["gw"]] = e
        faux, vus = [], 0
        for m, gws in par_manager.items():
            if sorted(gws) != list(range(1, 17)):
                continue
            libres = 1
            for gw in range(2, 17):
                e = gws[gw]
                vus += 1
                if regles.cout_transferts(e["transferts"], libres, e["joker"]) != e["cout"]:
                    faux.append((m, gw, e["transferts"], libres, e["cout"]))
                    break
                libres = regles.transferts_suivants(libres, e["transferts"], e["joker"])
        self.assertGreater(vus, 400)
        self.assertEqual(faux, [])


if __name__ == "__main__":
    unittest.main()
