# -*- coding: utf-8 -*-
"""La greffe ne change rien quand les données existent, et cache partout ce qui manque.

Deux à trois minutes, modèles allégés. `python3 -m unittest recherche.tests.test_greffe_absences`"""

import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from recherche import guichet, salle_examen
from recherche import greffe_xg_estime
from recherche.greffe_absences import greffer
from simulateur.partie import jouer

CHAMPION = Path(__file__).resolve().parents[1] / "essais/028-essai-25-remplacements-comptes-joueur-par-joueur.py"
SOURCE = CHAMPION.read_text(encoding="utf-8")
ARCHIVES = (salle_examen.RACINE / "data/archives-fpl/2023-24-merged_gw.csv").exists()


def module(texte, cache, entrainement=("2021-22", "2022-23")):
    """L'essai, avec ses vraies fonctions mais des modèles très courts."""
    m = types.ModuleType("essai")
    exec(compile(texte, "essai", "exec"), m.__dict__)
    m.SAISONS_ENTRAINEMENT = entrainement
    m.Neurones.FORMES = [((4,), True, 0)]
    vrais = m.arbres
    m.arbres = lambda X, y, tours, *a, **k: vrais(X, y, 8, *a, **k)
    m.cache = tempfile.mkdtemp(dir=cache)
    return m


class Texte(unittest.TestCase):
    def test_un_morceau_introuvable_arrete_tout(self):
        with self.assertRaises(ValueError):
            greffer(SOURCE.replace("def signaux(", "def signes("))
        with self.assertRaises(ValueError):
            greffer(greffer(SOURCE))                # jamais deux fois

    def test_le_champion_actuel_se_greffe(self):
        greffer((CHAMPION.parents[1] / "champion.py").read_text(encoding="utf-8"))


@unittest.skipUnless(ARCHIVES, "archives absentes")
class Greffe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.d.cleanup)

    def previsions(self, m, saison):
        with mock.patch.object(guichet, "_cache", m.cache):
            return m.Previsions(saison)

    def test_memes_decisions_quand_les_donnees_existent(self):
        """2023-24 a tout ; 2020-21 n'a pas de xG, et la greffe n'y touche pas non plus."""
        for nom, entrainement in (("2023-24", ("2021-22", "2022-23")), ("2020-21", ("2022-23",))):
            s = guichet._charger(nom, True)
            parties = []
            for texte in (SOURCE, greffer(SOURCE)):
                m = module(texte, self.d.name, entrainement)
                with mock.patch.object(guichet, "_cache", m.cache):
                    parties.append(jouer(s, m.Politique(variation=1), s.gws[:8]).journees)
                p = m._garde["previsions"]
                self.assertFalse(getattr(p, "cacher", False))
                parties[-1] = (parties[-1], {g: {i: v.tolist() for i, v in x.items()} for g, x in p.deja.items()})
            self.assertEqual(parties[0], parties[1])

    def test_une_saison_demunie(self):
        """Avant 2020-21 : ce que la saison n'a pas est aussi caché à l'entraînement."""
        with tempfile.TemporaryDirectory() as d:
            salle_examen.depouiller("2023-24", d)
            s = salle_examen.charger("2023-24", {"genre": "depouillee", "dossier": d})
        s.nom = "2019-20"                           # la greffe se règle sur le nom
        vue = s.vue(12)
        vue.saison = "2023-24"                      # les relevés, eux, gardent le leur
        for releves in (False, True):               # 2016-18, puis 2018-20
            m, vus = module(greffer(SOURCE), self.d.name, ("2022-23",)), []
            vrai = m.completer
            m.completer = lambda e, *a: (vus.append(e), vrai(e, *a))[1]
            with mock.patch.object(m.dates, "SAISONS", m.dates.SAISONS + ("2019-20",) * releves):
                p = self.previsions(m, s)
            self.assertTrue(p.cacher)
            (Xs, Ss, noms, *_), = vus
            appris = lambda c: np.isnan(np.concatenate(Xs)[:, noms.index(c)]).all()          # noqa: E731
            self.assertTrue(appris("xg90") and appris("xa90r") and appris("penalty"))
            self.assertTrue(np.isnan(np.concatenate(Ss)[:, :2]).all())
            self.assertEqual(appris("presence"), not releves)
            self.assertFalse(appris("menace90") or appris("minutes_1"))
            ep = p(vue, [12, 13])
            self.assertTrue(all(np.isfinite(x).all() for x in ep.values()))

    def test_l_estimation_ressemble_au_vrai_chiffre(self):
        """Variante écartée (essai 36). Apprise ailleurs, elle retrouve xG et xA d'une saison jamais vue."""
        m = module(greffe_xg_estime.greffer(SOURCE), self.d.name)
        with mock.patch.object(guichet, "_cache", m.cache):
            R = m.apprendre_relation(["2022-23", "2024-25"])
        self.assertTrue(40 <= R[2] <= 50, R[2])
        s = guichet.charger("2023-24")
        l = [(m.estimation(x, s.postes[i], R), x) for j in s.lignes.values() for i, x in j.items() if x["minutes"]]
        for k, c, mini in ((0, "xg", 0.75), (1, "xa", 0.65), (2, "titulaire", 0.9)):
            a, b = np.array([e[k] for e, _ in l]), np.array([x[c] for _, x in l])
            self.assertGreater(np.corrcoef(a, b)[0, 1], mini, c)
            self.assertAlmostEqual(a.sum() / b.sum(), 1, delta=0.1)


if __name__ == "__main__":
    unittest.main()
