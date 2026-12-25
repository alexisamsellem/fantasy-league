# -*- coding: utf-8 -*-
"""Forces d'équipe : la saison en cours doit compter (anomalie A14).

Régression visée : jusqu'à la GW17, l'adversité ne reposait que sur la saison
PRÉCÉDENTE. Un club transformé pendant l'été gardait toute l'année sa force de
l'an dernier."""

import csv
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fpl_advisor.forecasting import priors                         # noqa: E402
from fpl_advisor.forecasting.teams import (fixture_lambdas,        # noqa: E402
                                           team_factors)

RACINE = Path(__file__).resolve().parents[1]
RESULTATS = RACINE / "tests" / "fixtures" / "resultats-2026-27-gw1-16.csv"


def _parsed(matchs=()):
    """Deux clubs de force ÉGALE l'an dernier ; `matchs` = scores de 1 contre 2."""
    ref = {"gf90": 1.4, "ga90": 1.4, "promoted": False, "source": "référence"}
    return {
        "bootstrap": {"teams": [{"id": 1, "name": "Un"}, {"id": 2, "name": "Deux"}]},
        "team_ref": {1: dict(ref), 2: dict(ref)},
        "fixtures": [{"event": i + 1, "team_h": 1, "team_a": 2, "finished": True,
                      "team_h_score": h, "team_a_score": a}
                     for i, (h, a) in enumerate(matchs)],
    }


class SaisonEnCoursTests(unittest.TestCase):

    def test_sans_match_joue_la_saison_precedente_decide_seule(self):
        f = team_factors(_parsed())
        self.assertEqual((f[1]["att"], f[1]["def"]), (1.0, 1.0))
        self.assertNotIn("saison en cours", f[1]["source"])

    def test_les_buts_de_la_saison_en_cours_deplacent_les_forces(self):
        f = team_factors(_parsed([(2, 1)] * 10))
        self.assertGreater(f[1]["att"], 1.0)
        self.assertLess(f[1]["def"], 1.0)
        self.assertLess(f[2]["att"], 1.0)
        self.assertGreater(f[2]["def"], 1.0)

    def test_autant_de_matchs_que_le_prior_pesent_moitie_moitie(self):
        n = int(priors.TEAM_PRIOR_MATCHES)
        # Moyenne 1,5 but : le club 1 marque 2 / 1,5 = 1,333 fois la moyenne.
        f = team_factors(_parsed([(2, 1)] * n))
        self.assertAlmostEqual(f[1]["att"], (1.0 + 4 / 3) / 2)
        self.assertAlmostEqual(f[1]["def"], (1.0 + 2 / 3) / 2)

    def test_un_match_en_cours_ne_compte_pas(self):
        p = _parsed([(5, 0)])
        p["fixtures"][0]["finished"] = False
        self.assertEqual(team_factors(p)[1]["att"], 1.0)

    def test_que_des_zero_zero_ne_divise_pas_par_zero(self):
        self.assertEqual(team_factors(_parsed([(0, 0)] * 3))[1]["att"], 1.0)

    def test_la_source_dit_combien_de_matchs_ont_compte(self):
        self.assertIn("10 matchs de la saison en cours",
                      team_factors(_parsed([(2, 1)] * 10))[1]["source"])


class ResultatsReelsTests(unittest.TestCase):
    """Rejoue les 160 matchs publics GW1-GW16 2026/27, sans voir le futur."""

    @classmethod
    def setUpClass(cls):
        with open(RESULTATS, newline="", encoding="utf-8") as fh:
            lignes = list(csv.DictReader(fh))
        noms = sorted({l["domicile"] for l in lignes})
        cls.ids = {n: i + 1 for i, n in enumerate(noms)}
        cls.teams = [{"id": i, "name": n} for n, i in cls.ids.items()]
        cls.ref = priors.load_team_reference(
            RACINE / "reference" / "team_priors.csv", cls.teams)
        cls.fixtures = [{"event": int(l["gw"]), "finished": True,
                         "team_h": cls.ids[l["domicile"]],
                         "team_a": cls.ids[l["exterieur"]],
                         "team_h_score": int(l["buts_domicile"]),
                         "team_a_score": int(l["buts_exterieur"])} for l in lignes]

    def _facteurs(self, avant_gw):
        return team_factors({
            "bootstrap": {"teams": self.teams}, "team_ref": self.ref,
            "fixtures": [f for f in self.fixtures if f["event"] < avant_gw]})

    def _erreur(self, facteurs_pour):
        """Log-vraisemblance négative moyenne des buts (Poisson), GW2-GW16."""
        total = n = 0
        for gw in range(2, 17):
            facteurs = facteurs_pour(gw)
            for f in (f for f in self.fixtures if f["event"] == gw):
                lam = fixture_lambdas(f, facteurs)
                for l, buts in zip(lam, (f["team_h_score"], f["team_a_score"])):
                    total += l - buts * math.log(l) + math.lgamma(buts + 1)
                    n += 1
        return total / n

    def test_la_correction_predit_mieux_les_buts_que_la_saison_precedente(self):
        ancien = self._erreur(lambda gw: self._facteurs(1))
        nouveau = self._erreur(self._facteurs)
        self.assertLess(nouveau, ancien - 0.01)

    def test_leeds_n_est_plus_vu_comme_une_defense_faible(self):
        # 12 buts encaissés en 16 matchs : 2e défense du championnat.
        leeds = self.ids["Leeds"]
        self.assertGreater(self._facteurs(1)[leeds]["def"], 1.0)
        self.assertLess(self._facteurs(17)[leeds]["def"], 0.9)


if __name__ == "__main__":
    unittest.main()
