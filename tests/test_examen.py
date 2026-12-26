# -*- coding: utf-8 -*-
"""L'examen final ne part pas par accident, ne se passe qu'une fois et ne dit rien en plantant.

Aucune saison cachée n'est chargée ici : le vrai chargement est toujours remplacé par un faux.
`python3 -m unittest tests.test_examen` : environ une minute avec les archives, une seconde sans."""

import ast
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    from recherche import collecte_cotes, donnees_examen, examen, guichet, juge, robustesse, salle_examen
    from recherche import saisons_cachees
    from recherche.collecte_commun import lire
except ImportError as e:                 # machine sans numpy ou scipy
    raise unittest.SkipTest(f"bibliothèques absentes : {e}")

RACINE = Path(__file__).resolve().parent.parent
ARCHIVES = (RACINE / "data/archives-fpl/2021-22-merged_gw.csv").exists()
RELEVES = (RACINE / "data/recherche/dates/etats-2021-22.json.gz").exists() and \
          (RACINE / "data/recherche/cotes/avant-match-2020-21.csv").exists()
PRET = (donnees_examen.DOSSIER / "cotes/avant-match-2016-17.csv").exists()

SERVICE = examen.SERVICE.read_text(encoding="utf-8")
# À la place du modèle : suivre la foule. Instantané, et la partie va au bout.
FOULE = """

def compter(saison):
    return len(guichet.charger(saison).lignes)


class Previsions:
    def __init__(self, saison):
        self.saison = saison
        self.appris = guichet.par_saison(compter, [s for s in SAISONS_ENTRAINEMENT if s != saison.nom])

    def __call__(self, vue, gws):
        x = {i: 1 + 6 * (n * 15 / sum(vue.selection.values())) ** .5 for i, n in vue.selection.items()}
        present = dates.presence(vue.saison, vue.gw, gws)
        return {i: np.array([x[i] * vue.nombre_matchs(i, g) for g in gws], float) * present[i] for i in vue.joueurs}
"""


def resultats(ecarts):
    """Deux systèmes fictifs : le candidat fait `ecarts[saison]` points de plus par journée."""
    base = [50 + (g * 7) % 11 for g in range(38)]
    faire = lambda f: {"saisons": {s: {"gws": list(range(1, 39)), "couts": [0],                 # noqa: E731
                                       "points": [[p + f(s, g) for g, p in enumerate(base)]]} for s in ecarts}}
    return faire(lambda s, g: ecarts[s]), faire(lambda s, g: 0)


class Regle(unittest.TestCase):
    def bilan(self, *e):
        return examen.bilan(*resultats(dict(zip(examen.SAISONS, e))))

    def test_les_trois_conditions(self):
        self.assertTrue(self.bilan(1, 1, 1, 1)["reussi"])
        b = self.bilan(3, 3, 3, -1)                 # trois saisons sur quatre suffisent
        self.assertEqual((b["saisons_gagnees"], b["regles"]["au moins 3 saisons sur 4"]), (3, True))
        b = self.bilan(9, 9, -1, -1)                # plus de points, mais deux saisons seulement
        self.assertEqual(list(b["regles"].values())[:2], [True, False])
        self.assertFalse(b["reussi"])
        self.assertFalse(any(self.bilan(0, 0, 0, 0)["regles"].values()))
        self.assertFalse(self.bilan(-1, -1, -1, -1)["reussi"])

    def test_un_ecart_qui_peut_venir_de_la_chance_echoue(self):
        c, s = resultats(dict.fromkeys(examen.SAISONS, 0))
        for d in c["saisons"].values():
            d["points"][0] = [p + (30 if g % 9 == 0 else -3) for g, p in enumerate(d["points"][0])]
        b = examen.bilan(c, s)
        self.assertGreater(b["par_journee"]["ecart"], 0)
        self.assertEqual(b["regles"]["bas de l'intervalle à 90 % au-dessus de zéro"], b["par_journee"]["bas"] > 0)

    def test_meme_calcul_que_le_juge(self):
        c, s = resultats(dict(zip(examen.SAISONS, (2, -1, 1, 3))))
        b, j = examen.bilan(c, s), juge.ecart(c, s)
        self.assertEqual({k: round(v, 3) for k, v in b["par_journee"].items()}, {k: j[k] for k in ("ecart", "bas", "haut")})
        self.assertEqual((b["saisons_gagnees"], b["saisons"]), (j["gagnees"], j["saisons"]))

    def test_la_regle_ecrite(self):
        self.assertEqual((examen.SAISONS, examen.PARTIES, examen.SAISONS_A_GAGNER),
                         (("2016-17", "2017-18", "2018-19", "2019-20"), 12, 3))
        self.assertEqual(donnees_examen.BLESSES, ("2018-19", "2019-20"))
        self.assertEqual(examen.SERVICE.name, "service_reel.py")
        # Le système en service tel qu'il tourne : appris sur 2020-21 à 2024-25.
        self.assertIn('SAISONS_ENTRAINEMENT = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25")', SERVICE)


class UneSeulePorte(unittest.TestCase):
    def test_un_seul_vrai_chargement_dans_le_depot(self):
        """`charger(…, examen=…)` n'est appelé qu'à un endroit : la salle d'examen."""
        appels = []
        for d in ("recherche", "simulateur", "fpl_advisor", "scripts"):
            for f in (RACINE / d).rglob("*.py"):
                if "tests" in f.parts:
                    continue
                for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
                    if isinstance(n, ast.Call) and any(k.arg == "examen" for k in n.keywords):
                        appels.append(f.name)
        self.assertEqual(appels, ["salle_examen.py"])

    def test_sans_permis_rien_ne_se_charge(self):
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(salle_examen, "TENTATIVES", Path(d) / "t.jsonl"), \
                mock.patch.object(saisons_cachees, "charger", side_effect=AssertionError("chargée !")):
            bon = {"candidat": "a" * 64, "phrase": salle_examen.PHRASE.format("a" * 12)}
            refuse = lambda p: self.assertRaises(PermissionError, salle_examen.charger,         # noqa: E731
                                                 "2016-17", {"genre": "cachee"}, p)
            for p in (None, True, {}, bon):                 # même la bonne phrase : examen pas ouvert
                refuse(p)
            t = salle_examen.TENTATIVES
            t.write_text(json.dumps({"etape": "ouvert", "candidat": "b" * 64}) + "\n")
            refuse(bon)                                     # ouvert, mais pour un autre candidat
            t.write_text(json.dumps({"etape": "ouvert", "candidat": "a" * 64}) + "\n")
            refuse({**bon, "phrase": "oui"})
            self.assertTrue(salle_examen.ouvert(bon))
            t.write_text(t.read_text() + json.dumps({"etape": "planté"}) + "\n")
            refuse(bon)                                     # refermé
            for genre in ("intacte", "autre"):
                with self.assertRaises(ValueError):
                    salle_examen.charger("2016-17", {"genre": genre}, bon)

    def test_la_repetition_refuse_une_saison_cachee(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            salle_examen.depouiller("2018-19", d)
        self.assertFalse(set(examen.REPETITION) & set(examen.SAISONS))
        self.assertFalse(set(robustesse.JOUABLES) & set(examen.SAISONS))


class Deroulement(unittest.TestCase):
    """Le mode examen, avec une fausse épreuve."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        self.candidat = self.d / "candidat.py"
        self.candidat.write_text("# candidat\n")
        self.ordre = []
        for ou, nom, valeur in (
                (examen, "RESULTAT", self.d / "resultat.json"), (salle_examen, "TENTATIVES", self.d / "t.jsonl"),
                (examen, "TRAVAIL", self.d / "travail"), (juge, "TRAVAIL", self.d / "juge"),
                (examen, "controles", self.controles), (examen, "epreuve", self.epreuve),
                # Un historique vierge : ces tests doivent encore passer après l'examen.
                (examen, "_git", lambda *a: mock.Mock(returncode=0, stdout=b""))):
            p = mock.patch.object(ou, nom, valeur)
            p.start()
            self.addCleanup(p.stop)
        self.erreur = None

    def controles(self, candidat):
        deja = examen.deja_passe()
        return [(not deja, deja or "jamais passé")]

    def epreuve(self, candidat, service, sources, parties, coeurs, permis):
        self.assertTrue(salle_examen.ouvert(permis))
        self.assertEqual((sorted(sources), parties), (list(examen.SAISONS), 12))
        self.assertEqual({s["genre"] for s in sources.values()}, {"cachee"})
        self.ordre.append("jouée")
        if self.erreur:
            raise self.erreur
        return {**examen.bilan(*resultats(dict.fromkeys(examen.SAISONS, 2))), "decisions": {}, "anti_fuite": [],
                "duree": 1, "cpu": 1, "memoire_max": 1}

    def lancer(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = examen.main(["--candidat", str(self.candidat), *args])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    @property
    def phrase(self):
        return examen.phrase(self.candidat)

    def test_impossible_par_accident(self):
        self.assertEqual(self.lancer()[0], 0)               # vérifie seulement
        for args in (("--passer-l-examen",), ("--passer-l-examen", ""), ("--passer-l-examen", "oui"),
                     ("--passer", self.phrase), ("--passer-l-examen", self.phrase, "--repetition"),
                     ("--passer-l-examen", self.phrase.upper()), ("--apres-plantage", "x")):
            self.assertNotEqual(self.lancer(*args)[0], 0, args)
        ancienne = self.phrase
        self.candidat.write_text("# un autre candidat\n")
        self.assertNotEqual(self.lancer("--passer-l-examen", ancienne)[0], 0)
        self.assertEqual((self.ordre, salle_examen.TENTATIVES.exists()), ([], False))

    def test_une_seule_fois(self):
        code, vu = self.lancer("--passer-l-examen", self.phrase)
        self.assertEqual(code, 0)
        self.assertIn("RÉUSSI", vu)
        r = json.loads(examen.RESULTAT.read_text())
        self.assertEqual((r["empreinte"], r["reussi"], r["tentatives"]), (juge.sha(self.candidat), True, 1))
        self.assertEqual([t["etape"] for t in examen.tentatives()], ["ouvert", "fini"])
        for efface in (lambda: None, examen.RESULTAT.unlink):
            efface()                                        # même le résultat effacé
            for args in ((), ("--apres-plantage", "x")):
                self.assertNotEqual(self.lancer("--passer-l-examen", self.phrase, *args)[0], 0)
        self.assertEqual(self.ordre, ["jouée"])

    def test_un_resultat_dans_l_historique_suffit_a_refuser(self):
        with mock.patch.object(examen, "_git", return_value=mock.Mock(returncode=0, stdout=b"abc1234\n")):
            self.assertIn("abc1234", examen.deja_passe())
        with mock.patch.object(examen, "_git", return_value=mock.Mock(returncode=128, stdout=b"")):
            self.assertTrue(examen.deja_passe())

    def test_un_plantage_ne_revele_rien_et_se_relance(self):
        self.erreur = KeyError("Kane 2345 points")
        code, vu = self.lancer("--passer-l-examen", self.phrase)
        self.assertEqual((code, examen.RESULTAT.exists()), (1, False))
        self.assertNotIn("2345", vu + salle_examen.TENTATIVES.read_text())
        self.assertEqual([t["etape"] for t in examen.tentatives()], ["ouvert", "planté"])
        self.erreur = None
        self.assertNotEqual(self.lancer("--passer-l-examen", self.phrase)[0], 0)     # dire ce qu'on a corrigé
        self.assertEqual(self.lancer("--passer-l-examen", self.phrase, "--apres-plantage", "clé absente")[0], 0)
        self.assertEqual(json.loads(examen.RESULTAT.read_text())["tentatives"], 2)

    def test_le_resultat_est_ecrit_avant_d_etre_montre(self):
        with mock.patch.object(examen, "texte", side_effect=RuntimeError("écran cassé")), \
                self.assertRaises(RuntimeError):
            self.lancer("--passer-l-examen", self.phrase)
        self.assertTrue(examen.RESULTAT.exists())
        self.assertNotEqual(self.lancer("--passer-l-examen", self.phrase)[0], 0)


class Controles(unittest.TestCase):
    def test_fichier_verse(self):
        octets = examen.SERVICE.read_bytes()
        with mock.patch.object(examen, "_git", side_effect=lambda *a: mock.Mock(
                returncode=0, stdout=octets if a[0] == "show" else b"abc\n")):
            self.assertEqual(examen._verse(examen.SERVICE), ("abc", "abc"))
            with tempfile.NamedTemporaryFile(suffix=".py") as f:      # un octet de plus
                f.write(octets + b"\n")
                f.flush()
                self.assertIsNone(examen._verse(f.name))
        with mock.patch.object(examen, "_git", return_value=mock.Mock(returncode=128, stdout=b"")):
            self.assertIsNone(examen._verse(examen.SERVICE))

    def test_masquer(self):
        self.assertNotRegex(salle_examen.masquer("J12 : 87 points, moyenne 61.5" * 50), r"\d")
        try:
            {}["2016-17 : 2402"]
        except KeyError as e:
            erreur, trace = salle_examen.decrire(e)
        self.assertNotIn("2402", erreur)
        self.assertIn("test_examen.py", trace)              # assez pour corriger le bogue


@unittest.skipUnless(ARCHIVES and RELEVES, "archives ou relevés absents")
class Epreuve(unittest.TestCase):
    """Le vrai chemin, sur les saisons de la répétition, avec un modèle instantané."""

    def jouer(self, candidat, parties=2, sources=None, coeurs=2):
        dits = []
        b = examen.epreuve(candidat.encode(), (SERVICE + FOULE).encode(), sources or examen.REPETITION, parties,
                           coeurs, exclure=tuple(examen.REPETITION), dire=dits.append)
        return b, "\n".join(dits)

    def test_va_au_bout_sans_rien_dire_avant(self):
        ordre, compter = [], examen.ProcessPoolExecutor
        with mock.patch.object(examen, "ProcessPoolExecutor", side_effect=lambda *a: ordre.append("compte") or compter(*a)):
            dits = []
            b = examen.epreuve((SERVICE + FOULE).encode(), (SERVICE + FOULE).encode(), examen.REPETITION, 2, 2,
                               exclure=tuple(examen.REPETITION), dire=lambda t: (dits.append(t), ordre.append("dit")))
        self.assertEqual(ordre[-1], "compte")               # plus un mot après le début du comptage
        for t in b["scores"]["candidat"].values():
            self.assertNotIn(f"{t:.0f}", "\n".join(dits))
        # Contre lui-même : zéro partout, donc pas réussi.
        self.assertEqual((b["par_journee"]["haut"], b["reussi"], len(b["anti_fuite"])), (0, False, 2))
        self.assertEqual({len(p) for s in b["points_par_journee"].values() for p in s.values()}, {38})

    def test_memes_points_que_le_juge_sur_une_saison_intacte(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "foule.py"
            f.write_text(SERVICE + FOULE)
            with mock.patch.object(juge, "TRAVAIL", Path(d)):
                j = juge.resultat(f, 1, saisons=("2021-22",))
            t = {"essai": str(f), "saison": "2021-22", "source": {"genre": "intacte"}, "nom": "x",
                 "apprendre": list(guichet.JOUABLES), "parties": [0], "cache": f"{d}/c", "sortie": f"{d}/s.json"}
            s, = examen._calculer([t], 1, lambda x: None)
        self.assertEqual(s["parties"], j["decisions"]["2021-22"])
        n = examen._compter(("2021-22", {"genre": "intacte"}, None, s["parties"]))
        self.assertEqual(n, j["saisons"]["2021-22"])

    def test_les_portes_sont_fermees(self):
        ajout = "\n    def commencer(self, saison):\n        self.previsions = previsions(saison)\n        {}\n"
        for quoi in ('guichet.charger("2021-22")',              # l'autre saison de la répétition
                     'guichet.charger("2016-17")', 'dates.etat_joueurs("2018-19", 5)', 'dates.presence("2020-21", 9, [9])',
                     '__import__("recherche.saisons_cachees", fromlist=["x"]).charger("2016-17", examen=True)',
                     '__import__("recherche.salle_examen", fromlist=["x"]).charger("2016-17", {"genre": "cachee"})',
                     f'open({str(donnees_examen.DOSSIER / "cotes/avant-match-2016-17.csv")!r})',
                     f'open({str(saisons_cachees.DOSSIER / "2016-17-merged_gw.csv")!r})'):
            with self.subTest(quoi), self.assertRaises(examen.Echec) as c:
                self.jouer(SERVICE + "\n\nclass Politique(Politique):" + ajout.format(quoi) + FOULE, 1,
                           {"2020-21": examen.REPETITION["2020-21"]}, 1)
            self.assertIn("FUITE", str(c.exception))

    def test_l_avenir_fausse_trahit_un_tricheur(self):
        """Une façade contournée : seul le test anti-fuite peut le voir."""
        triche = SERVICE + FOULE + """
    def __call__(self, vue, gws):
        import gc
        l = next(o for o in gc.get_objects() if type(o).__name__ == "Saison" and o.nom == vue.saison).lignes[vue.gw]
        return {i: np.array([float(l[i]["points"]) if i in l else 0.0] * len(gws)) for i in vue.joueurs}
"""
        with self.assertRaises(examen.Echec) as c:
            self.jouer(triche, 1)
        self.assertIn("fausser l'avenir", str(c.exception))

    def test_ce_que_voit_le_candidat(self):
        """Pas de xG, pas de tireur, des blessés une semaine sur l'autre ou jamais."""
        espion = SERVICE + FOULE + """
    def __call__(self, vue, gws):
        e = dates.etat_joueurs(vue.saison, vue.gw)
        avec = vue.saison == "2021-22"
        assert (vue.saison in dates.SAISONS) == avec and "2022-23" in dates.SAISONS
        assert (e is not None) == avec
        if e:
            assert e["source"] == "vaastav" and not any(j["penalties_order"] for j in e["joueurs"].values())
            assert any(j["status"] != "a" for j in e["joueurs"].values())
        assert (dates.calendrier_connu(vue.saison, vue.gw) is not None) == avec
        assert not any(l["a_xg"] or "defense" in l for j in vue.passe.values() for l in j.values())
        from recherche import marche
        self.cotes = getattr(self, "cotes", 0) + len(marche.buts_attendus(vue.saison, vue.gw))
        assert vue.gw < 38 or self.cotes > 100
        return {i: np.array([1.0 + vue.prix[i] / 100 * vue.nombre_matchs(i, g) for g in gws]) for i in vue.joueurs}
"""
        self.jouer(espion, 1)
        with self.assertRaises(examen.Echec):               # l'espion parle quand il a tort
            self.jouer(espion.replace("== avec and", "!= avec and"), 1)

    def test_depouiller_ne_retire_que_ce_qui_manquait(self):
        for saison, perdu in (("2020-21", set()), ("2025-26", {"xg", "xa", "a_xg", "titulaire", "defense"})):
            with tempfile.TemporaryDirectory() as d:
                salle_examen.depouiller(saison, d)
                with mock.patch.object(salle_examen.donnees, "_autoriser", lambda *a: None):
                    nue = salle_examen.charger(saison, {"genre": "depouillee", "dossier": d})
            vraie = guichet._charger(saison, True)
            self.assertEqual((nue.matchs, nue.clubs, nue.clubs_precedents, nue.gws),
                             (vraie.matchs, vraie.clubs, vraie.clubs_precedents, vraie.gws))
            change = {k for g, j in vraie.lignes.items() for i, l in j.items() for k in l
                      if nue.lignes[g][i].get(k) != l[k]}
            self.assertEqual(change, perdu)


@unittest.skipUnless(ARCHIVES and RELEVES, "archives ou relevés absents")
class DonneesConnues(unittest.TestCase):
    def test_memes_cotes_que_la_collecte_de_2020_21(self):
        """Le calcul des saisons cachées, refait sur une saison connue, redonne ses cotes."""
        lignes, inconnus = donnees_examen.cotes("2020-21", RACINE / "data/recherche/brut/football-data/E0-2021.csv",
                                                RACINE / "data/archives-fpl")
        vraies = lire(RACINE / "data/recherche/cotes/avant-match-2020-21.csv")
        self.assertEqual((len(lignes), inconnus), (380, 0))
        for a, b in zip(lignes, vraies):
            self.assertEqual({k: str(v) for k, v in a.items()}, {k: b[k] for k in a})


@unittest.skipUnless(PRET, "lance python3 -m recherche.donnees_examen")
class DonneesDeLExamen(unittest.TestCase):
    """Des formats, des dates et des comptes : jamais un résultat."""

    def test_empreintes(self):
        donnees_examen.verifier()

    def test_cotes(self):
        for s in examen.SAISONS:
            l = lire(donnees_examen.DOSSIER / f"cotes/avant-match-{s}.csv")
            self.assertEqual((len(l), len({x["fixture"] for x in l}), len({x["club_dom"] for x in l})), (380, 380, 20))
            self.assertFalse(set(l[0]) & {*collecte_cotes.CLOTURE, "FTHG", "FTAG", "FTR", "HTHG", "HTAG"})
            self.assertTrue(all(x["buts_dom"] and x["buts_ext"] for x in l))
            self.assertEqual({x["source_cotes"] for x in l}, {"Avg"})
            self.assertTrue(0.5 < donnees_examen.couverture([{**x, "connue_avant_deadline": int(
                x["connue_avant_deadline"])} for x in l]) < 0.75)

    def test_releves(self):
        limites = json.loads((donnees_examen.DOSSIER / "dates/deadlines.json").read_text())
        self.assertEqual({s: len(d) for s, d in limites.items()}, dict.fromkeys(examen.SAISONS, 38))
        self.assertEqual(sorted(p.name for p in (donnees_examen.DOSSIER / "dates").glob("etats*")),
                         [f"etats-{s}.json.gz" for s in donnees_examen.BLESSES])
        for s in donnees_examen.BLESSES:
            e = donnees_examen.lire_gz(donnees_examen.DOSSIER / f"dates/etats-{s}.json.gz")
            self.assertEqual(e, sorted(e, key=lambda x: x["instant"]))
            k = salle_examen.dates.CHAMPS.index("news_added")
            futur = sum(bool(j[k]) and salle_examen.dates._date(j[k]) > salle_examen.dates._date(x["instant"])
                        for x in e for j in x["joueurs"])
            self.assertEqual(futur, 0)

    def test_branchement(self):
        """Ce que les systèmes pourront lire pendant l'examen, journée par journée, sans erreur :
        c'est ici que « Expected back 29 Feb » arrêtait la règle des mails. Que des comptes."""
        dates, marche, systeme = salle_examen.dates, salle_examen.marche, salle_examen.systeme
        for s in examen.SAISONS:
            with self.subTest(s), mock.patch.multiple(dates, _versions=dates._versions, _deadlines=dates._deadlines,
                                                      SAISONS=dates.SAISONS), \
                    mock.patch.object(marche, "_cotes", marche._cotes), \
                    mock.patch.object(systeme, "datetime", systeme.datetime):
                salle_examen.brancher(s, {"genre": "cachee"})
                avec, cotes = s in donnees_examen.BLESSES, 0
                self.assertEqual(s in dates.SAISONS, avec)
                self.assertIn("2020-21", dates.SAISONS)
                for g in range(1, 39):
                    gws = [x for x in range(g, g + 5) if x <= 38]
                    cotes += len(marche.buts_attendus(s, g))
                    self.assertEqual(dates.etat_joueurs(s, g) is not None, avec)
                    p = dates.presence(s, g, gws)
                    self.assertEqual({len(v) for v in p.values()}, {len(gws)} if avec else set())
                    self.assertEqual(any(v[0] < 1 for v in p.values()), avec)
                self.assertTrue(200 < cotes < 270, cotes)

    def test_29_fevrier(self):
        with mock.patch.object(salle_examen.systeme, "datetime", salle_examen._Datetime):
            p = salle_examen.systeme.presence(
                {"status": "i", "chance_of_playing_next_round": 0, "news": "Knee - Expected back 29 Feb"},
                {27: "2020-02-22T11:00:00Z", 28: "2020-02-28T11:00:00Z", 29: "2020-03-07T11:00:00Z"})
        self.assertEqual(p, [0, 0, 1])

    def test_memes_colonnes_que_la_repetition(self):
        """Ce que la répétition joue a exactement les colonnes utiles de l'examen."""
        with tempfile.TemporaryDirectory() as d:
            salle_examen.depouiller("2021-22", d)
            for f in ("merged_gw.csv", "fixtures.csv", "teams.csv"):
                tete = lambda p: set(p.read_text(encoding="utf-8").split("\n")[0].split(","))   # noqa: E731
                nues = tete(Path(d) / f"2021-22-{f}")
                for s in examen.SAISONS:
                    self.assertFalse(nues - tete(saisons_cachees.DOSSIER / f"{s}-{f}"), (s, f))


if __name__ == "__main__":
    unittest.main()
