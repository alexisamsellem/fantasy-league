# -*- coding: utf-8 -*-
"""Contrôles à l'aveugle des saisons cachées : des comptes et des oui/non.
Aucun message d'échec ne contient de points, de buts ni de nom de joueur."""

import json
import shutil
import tempfile
import unittest
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from recherche import saisons_cachees as sc
from simulateur import donnees
from simulateur.partie import jouer
from simulateur.politique import Politique
from simulateur.tests.fabrique import saison as saison_factice

ARCHIVES = sc.RACINE / "data/archives-fpl"
PRET = (sc.DOSSIER / "2016-17-merged_gw.csv").exists()
# Un joueur dont le total de l'archive et la somme des lignes diffèrent, en minutes.
ECARTS_MINUTES = {"2016-17": 0, "2017-18": 0, "2018-19": 1, "2019-20": 0}


def _lignes(s):
    return sc.lire(sc.DOSSIER / f"{s}-merged_gw.csv")


class Acces(unittest.TestCase):
    def test_refus(self):
        for s in sc.CACHEES:
            for drapeau in (False, None, 1, "oui"):
                with self.assertRaises(PermissionError):
                    sc.charger(s, drapeau)
            with self.assertRaises(PermissionError):
                sc.charger(s)

    def test_autre_saison(self):
        with self.assertRaises(ValueError):
            sc.charger("2020-21", True)


class Fonctions(unittest.TestCase):
    def test_renumeroter(self):
        self.assertEqual(sc.renumeroter([1, 2, 38]), {1: 1, 2: 2, 38: 38})
        covid = list(range(1, 30)) + list(range(39, 48))
        self.assertEqual(list(sc.renumeroter(covid).values()), list(range(1, 39)))
        with self.assertRaises(ValueError):
            sc.renumeroter([1, 2, 40])

    def test_match_reporte(self):
        r = {"element": "1", "fixture": "7", "team_h_score": "", "team_a_score": ""}
        joue = {**r, "team_h_score": "0", "team_a_score": "0"}
        out, n = sc.nettoyer([r, joue, joue])
        self.assertEqual((len(out), n["fantomes"], n["doublons"]), (1, 1, 1))
        with self.assertRaises(ValueError):
            sc.nettoyer([r])


class PasseVide(unittest.TestCase):
    """Saison FACTICE : le système en service accepte un passé absent."""

    def test_melange_sans_passe(self):
        from simulateur.modele import Melange, Modele, entrainer
        s = saison_factice(1)
        apprend = [saison_factice(2), saison_factice(3)]
        for x in apprend:                         # l'entraînement, lui, a un passé
            x.precedente = {i: {"minutes": 900.0, "points": 40.0, "bonus": 2.0, "xg": 1.0,
                                "xa": 1.0, "titulaire": 10.0} for i in x.postes}
            x.clubs_precedents = {c: (40 + c, 50 - c, 38) for c in x.clubs}
        m = Melange("m", *(Modele(g, genre=g, entraine=entrainer(apprend, g))
                           for g in ("lineaire", "arbres")))
        partiel = {i: v for i, v in apprend[0].precedente.items() if i % 2}
        for passe, clubs in (({}, {}), (partiel, {1: (40, 40, 38)})):
            s.precedente, s.clubs_precedents = passe, clubs
            self.assertEqual(len(jouer(s, Politique(m)).journees), 6)


@unittest.skipUnless((ARCHIVES / "2020-21-merged_gw.csv").exists(), "archives absentes")
@unittest.skipUnless((sc.BRUT / "master_team_list.csv").exists(), "données absentes")
class MemeResultatQueLeSimulateur(unittest.TestCase):
    def test_2020_21(self):
        """2020-21 refaite sans fixtures, teams, position ni club = l'original."""
        with tempfile.TemporaryDirectory() as t:
            brut, sortie = Path(t, "brut"), Path(t, "sortie")
            brut.mkdir(), sortie.mkdir()
            shutil.copy(sc.BRUT / "master_team_list.csv", brut)
            for s in ("2019-20", "2020-21"):
                shutil.copy(ARCHIVES / f"{s}-players_raw.csv", brut)
                sc._ecrire(brut / f"{s}-merged_gw.csv", [
                    {c: v for c, v in r.items() if c not in ("position", "team")}
                    for r in sc.lire(ARCHIVES / f"{s}-merged_gw.csv")])
                sc.reconstruire(s, brut, sortie)
            refaite = sc.charger_depuis(sortie, "2020-21")
        vraie = sc.charger_depuis(ARCHIVES, "2020-21")
        for champ in vraie.__dataclass_fields__:
            self.assertTrue(getattr(refaite, champ) == getattr(vraie, champ), champ)

    def test_simulateur_remis_en_place(self):
        self.assertEqual(donnees.DOSSIER, Path("data/archives-fpl"))
        self.assertEqual(donnees.telecharger.__name__, "telecharger")


@unittest.skipUnless(PRET, "lance python3 -m recherche.saisons_cachees")
class SaisonsCachees(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = {s: sc.charger_depuis(sc.DOSSIER, s) for s in sc.CACHEES}

    def chaque(self):
        for nom, s in self.s.items():
            with self.subTest(nom):
                yield nom, s

    def test_empreintes(self):
        self.assertTrue(sc._empreintes() == json.loads(sc.EMPREINTES.read_text()))

    def test_calendrier(self):
        for _, s in self.chaque():
            self.assertEqual((len(s.matchs), len(s.clubs), s.gws),
                             (380, 20, list(range(1, 39))))
            self.assertEqual(set(Counter(m.domicile for m in s.matchs).values()), {19})
            self.assertEqual(set(Counter(m.exterieur for m in s.matchs).values()), {19})
            self.assertEqual(len({(m.domicile, m.exterieur) for m in s.matchs}), 380)

    def test_calendrier_de_l_archive(self):
        """2018-19 et 2019-20 ont un fixtures.csv : la reconstruction le retrouve."""
        for s in ("2018-19", "2019-20"):
            archive = [f for f in sc.lire(sc.BRUT / f"{s}-fixtures.csv") if f["event"]]
            num = sc.renumeroter(int(float(f["event"])) for f in archive)
            cles = ("id", "team_h", "team_a", "team_h_score", "team_a_score")
            f_ = lambda f, gw: (gw,) + tuple(int(float(f[c])) for c in cles)   # noqa: E731
            a = {f_(f, num[int(float(f["event"]))]) for f in archive}
            b = {f_(f, int(f["event"])) for f in sc.lire(sc.DOSSIER / f"{s}-fixtures.csv")}
            self.assertEqual(len(a ^ b), 0, s)

    def test_source_publique(self):
        """Rencontres, noms de clubs, scores et dates confirmés ailleurs."""
        for nom in sc.CACHEES:
            clubs = {t["id"]: t["name"] for t in sc.lire(sc.DOSSIER / f"{nom}-teams.csv")}
            ici = {(clubs[f["team_h"]], clubs[f["team_a"]]):
                   (int(f["team_h_score"]), int(f["team_a_score"]), f["kickoff_time"][:10])
                   for f in sc.lire(sc.DOSSIER / f"{nom}-fixtures.csv")}
            la = {}
            for d, h, a, x, y in sc.matchs_publics(nom, sc.BRUT):
                j = datetime.strptime(d, "%d/%m/%y" if len(d) == 8 else "%d/%m/%Y")
                la[h, a] = (x, y, j.strftime("%Y-%m-%d"))
            self.assertEqual(len(set(ici) ^ set(la)), 0, nom)
            self.assertEqual(sum(ici[k][:2] != la[k][:2] for k in la), 0, nom)
            self.assertEqual(sum(ici[k][2] != la[k][2] for k in la), 0, nom)

    def test_noms_par_code(self):
        """Un code de club = un seul nom sur les quatre saisons."""
        noms = defaultdict(set)
        for s in sc.CACHEES:
            clubs = {t["id"]: t["name"] for t in sc.lire(sc.DOSSIER / f"{s}-teams.csv")}
            for e in sc.lire(sc.DOSSIER / f"{s}-players_raw.csv"):
                noms[e["team_code"]].add(clubs[e["team"]])
        for t in sc.lire(sc.BRUT / "2019-20-teams.csv"):
            noms[t["code"]].add(t["name"])
        self.assertEqual({len(v) for v in noms.values()}, {1})

    def test_minutes_et_scores(self):
        for nom in sc.CACHEES:
            # Jusqu'à 995 et non 990 : le jeu arrondit chaque remplacement (87 équipes
            # à 991-993 en 2016-17, et la même chose en 2020-22).
            minutes, buts, contre = Counter(), Counter(), Counter()
            rouges, score = set(), {}
            for r in _lignes(nom):
                f, dom = r["fixture"], r["was_home"] == "True"
                minutes[f, dom] += int(r["minutes"])
                buts[f, dom] += int(r["goals_scored"])
                contre[f, not dom] += int(r["own_goals"])
                if int(r["red_cards"]):
                    rouges.add((f, dom))
                score[f, dom] = int(r["team_h_score" if dom else "team_a_score"])
            self.assertEqual(len(minutes), 760, nom)
            self.assertEqual(sum(m > 995 for m in minutes.values()), 0, nom)
            self.assertEqual(sum(m < 900 and k not in rouges for k, m in minutes.items()), 0, nom)
            self.assertEqual(sum(buts[k] + contre[k] != score[k] for k in score), 0, nom)

    def test_joueurs(self):
        for nom, s in self.chaque():
            ls = [(i, l) for g in s.lignes.values() for i, l in g.items()]
            self.assertEqual(sum(s.postes.get(i) not in (1, 2, 3, 4) for i, _ in ls), 0)
            self.assertEqual(sum(l["club"] not in s.clubs for _, l in ls), 0)
            self.assertEqual(sum(not 35 <= l["prix"] <= 150 for _, l in ls), 0)
            self.assertEqual(sum(min(l["selection"], l["achats"], l["ventes"]) < 0
                                 for _, l in ls), 0)
            self.assertEqual(sum("defense" in l or l["a_xg"] for _, l in ls), 0)
            self.assertEqual(len(set(s.codes.values())), len(s.codes))
            self.assertEqual(len(set(s.postes) - {i for i, _ in ls}), 0)

    def test_totaux_de_l_archive(self):
        """Somme des lignes = total de fin de saison, joueur par joueur."""
        for nom, s in self.chaque():
            t = defaultdict(Counter)
            for g in s.lignes.values():
                for i, l in g.items():
                    t[i].update({c: l[c] for c in ("minutes", "points", "bonus")})
            raw = sc.lire(sc.DOSSIER / f"{nom}-players_raw.csv")
            for ici, la in (("minutes", "minutes"), ("points", "total_points"),
                            ("bonus", "bonus")):
                ecarts = sum(t[int(e["id"])][ici] != int(e[la]) for e in raw)
                self.assertEqual(ecarts, ECARTS_MINUTES[nom] if ici == "minutes" else 0, ici)

    def test_vues(self):
        """La vue se construit chaque journée et ne montre pas la suite."""
        for _, s in self.chaque():
            for gw in s.gws:
                v = s.vue(gw)
                self.assertEqual(sum(g >= gw for g in v.passe), 0)
                self.assertEqual(sum(m.gw >= gw for m in v.resultats), 0)
                self.assertGreaterEqual(len(v.joueurs), 400)

    def test_saison_precedente(self):
        for _, s in self.chaque():
            self.assertEqual(len(s.clubs_precedents), 17)
            self.assertEqual({b[2] for b in s.clubs_precedents.values()}, {38})
            self.assertGreaterEqual(len(s.precedente), 380)
            self.assertEqual(len(set(s.precedente) - set(s.postes)), 0)


if __name__ == "__main__":
    unittest.main()
