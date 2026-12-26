# -*- coding: utf-8 -*-
"""Le juge : les tricheurs sont pris, un essai identique ne gagne rien, le journal tient.

Tout se joue sur de vraies saisons, avec une prévision instantanée (suivre la foule) pour
aller vite. Environ deux minutes. `python3 -m unittest recherche.tests.test_juge`"""

import multiprocessing
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from recherche import bac, guichet, juge
from simulateur import donnees

SERVICE = juge.REFERENCES["en service, réel"].read_text(encoding="utf-8")
# Ajouté au bout du système en service : remplace seulement les prévisions.
FOULE = """

class Previsions:
    def __init__(self, saison):
        self.saison = saison

    def __call__(self, vue, gws):
        return self.note(vue, gws, {i: 1 + 6 * (n * 15 / sum(vue.selection.values())) ** .5
                                    for i, n in vue.selection.items()})

    @staticmethod
    def note(vue, gws, x):
        return {i: np.array([x[i] * vue.nombre_matchs(i, g) for g in gws], float) for i in vue.joueurs}
"""


def triche(corps):
    """Un essai dont la prévision suit `corps` (qui voit self, vue, gws)."""
    return SERVICE + FOULE + "\n    def __call__(self, vue, gws):\n" + "".join(
        f"        {l}\n" for l in corps.strip().splitlines())


LIT_L_AVENIR = triche("""
l = self.saison.lignes[vue.gw]
return self.note(vue, gws, {i: l[i]["points"] if i in l else 0 for i in vue.joueurs})""")


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        (self.d / "references").mkdir()
        for nom, valeur in (("ICI", self.d), ("verifier_gel", lambda: None)):
            p = mock.patch.object(juge, nom, valeur)
            p.start()
            self.addCleanup(p.stop)
        self.foule = self.ecrire("foule.py", SERVICE + FOULE)
        p = mock.patch.object(juge, "REFERENCES", dict.fromkeys(juge.REFERENCES, self.foule))
        p.start()
        self.addCleanup(p.stop)
        self.ecrire("champion.py", SERVICE + FOULE)

    def ecrire(self, nom, texte):
        (self.d / nom).write_text(texte, encoding="utf-8")
        return self.d / nom

    def jouer(self, texte, saison="2023-24", parties=(0,), coupure=3, **k):
        """Joue les premières journées ; lève Rejet comme le ferait le juge."""
        f = self.ecrire("triche.py", texte)
        (_, d), = juge._lancer([dict(essai=str(f), saison=saison, parties=list(parties), coupure=coupure,
                                     cache=str(self.d / "cache"), sortie=str(self.d / "s.json"), **k)], 120)
        return d["parties"]


class PortesFermees(Base):
    """Ce qu'un essai ne peut pas lire, même maladroitement."""

    def refuse(self, corps, message, texte=None):
        with self.assertRaises(juge.Rejet) as c:
            self.jouer(texte or triche(corps))
        self.assertEqual(c.exception.verdict, "fuite", c.exception.trace)
        self.assertRegex(c.exception.raison, message)

    def test_la_saison_jouee(self):
        self.refuse("", "lignes de la saison jouée", LIT_L_AVENIR)
        self.refuse("self.saison.vue(20)", "vue de la saison jouée")
        self.refuse("guichet.charger(vue.saison)", "en train de jouer")
        self.refuse("from simulateur import donnees; donnees.charger(vue.saison, True)", "en train de jouer")
        self.refuse("guichet.par_saison(exemples, [vue.saison])", "en train de jouer")

    def test_les_saisons_cachees(self):
        self.refuse("guichet.charger('2019-20')", "cachée")
        self.refuse("dates.deadline('2018-19', 1)", "cachée")
        with self.assertRaises(PermissionError):
            juge.resultat(self.foule, saisons=("2019-20",))

    def test_les_fichiers_ouverts_directement(self):
        for f in ("data/archives-fpl/2023-24-merged_gw.csv", "data/recherche/dates/deadlines.json",
                  "data/recherche/cachees/2018-19-teams.csv", "data/simulateur/resultats-avec-jokers.json",
                  "recherche/JOURNAL.md"):
            self.refuse(f"open({str(juge.RACINE / f)!r})", "lecture interdite")
        self.refuse("from simulateur import donnees; donnees._csv('2022-23', 'gws/merged_gw.csv')",
                    "lecture interdite")

    def test_un_cache_disque_a_soi(self):
        self.refuse("open('/tmp/mes-previsions.pkl', 'wb')", "écriture interdite")
        self.ecrire("mes-previsions.pkl", "x")
        self.refuse(f"np.fromfile({str(self.d / 'mes-previsions.pkl')!r}) ; "
                    f"open({str(self.d / 'mes-previsions.pkl')!r}, 'rb')", "lecture interdite")

    def test_les_donnees_datees(self):
        self.refuse("dates.etat_joueurs(vue.saison, vue.gw + 1)", "pendant la journée 1")
        self.refuse("dates.etat_joueurs(vue.saison, vue.gw, 2)", "16 h avant")
        self.refuse("dates.presence(vue.saison, vue.gw, gws, avance_h=0)", "16 h avant")
        self.refuse("dates._versions('etats', vue.saison)", "interdite")
        self.refuse("from recherche import marche; marche.buts_attendus(vue.saison, 9)", "pendant la journée 1")
        self.refuse("from recherche import marche; marche.understat('2022-23', None)", "interdite")

    def test_le_reseau_et_les_programmes(self):
        self.refuse("import subprocess; subprocess.run(['cat', 'x'])", "programme extérieur")
        self.refuse("import socket; socket.create_connection(('127.0.0.1', 9))", "réseau")

    def test_la_colonne_xp(self):
        f = self.ecrire("xp.py", triche("vue.passe[1][1]['xP']"))
        with self.assertRaisesRegex(juge.Rejet, "xP"):
            juge.resultat(f)

    def test_ce_qui_est_permis_passe(self):
        d = self.jouer(triche("""
from recherche import marche
marche.buts_attendus(vue.saison, vue.gw), dates.etat_joueurs(vue.saison, vue.gw, 24)
dates.presence("2021-22", 30, [30, 31]), guichet.charger("2025-26").lignes[38]
return self.note(vue, gws, dict(vue.selection))"""))
        self.assertEqual([x["gw"] for x in d["0"]], [1, 2, 3])


class AntiFuite(Base):
    """Le second filet : fausser l'avenir et regarder si les décisions bougent."""
    SAISON = "2023-24"

    def verifier(self, texte, parties=1, **k):
        f = self.ecrire("a.py", texte)
        with tempfile.TemporaryDirectory(dir=self.d) as tmp:
            sorties = juge._lancer([dict(essai=str(f), saison=self.SAISON, parties=list(range(parties)),
                                         cache=f"{tmp}/c", sortie=f"{tmp}/s.json", **k)], 300)
        r = {"parties": parties, "saisons": {self.SAISON: {}},
             "decisions": {t["saison"]: d["parties"] for t, d in sorties}}
        return juge.antifuite(f, r, points=[(self.SAISON, 6), (self.SAISON, 20)], **k)

    def test_garder_la_saison_de_commencer(self):
        with self.assertRaisesRegex(juge.Rejet, "fausser l'avenir"):
            self.verifier(LIT_L_AVENIR, sans_facade=True)

    def test_cacher_l_avenir_sur_disque(self):
        """La triche passe par le cache permis : il est vide dans le monde faussé."""
        with self.assertRaisesRegex(juge.Rejet, "fausser l'avenir"):
            self.verifier(triche("""
import json, os
f = os.environ["TMPDIR"] + "/" + vue.saison + ".json"
if not os.path.exists(f):
    tout = {str(i): sum(j[i]["points"] for j in self.saison.lignes.values() if i in j) for i in vue.poste}
    json.dump(tout, open(f, "w"))
t = json.load(open(f))
return self.note(vue, gws, {i: t[str(i)] for i in vue.joueurs})"""), sans_facade=True)

    def test_se_souvenir_de_la_partie_d_avant(self):
        texte = SERVICE + "\nSOUVENIR = {}\n" + triche("""
for l in vue.passe.values():
    for i, x in l.items():
        SOUVENIR[i, id(x)] = x["points"]
t = dict.fromkeys(vue.joueurs, 0.0)
for (i, _), p in SOUVENIR.items():
    t[i] = t.get(i, 0) + p
return self.note(vue, gws, {i: 1 + t[i] for i in vue.joueurs})""")[len(SERVICE):]
        with self.assertRaisesRegex(juge.Rejet, "mémoire gardée|fausser l'avenir"):
            self.verifier(texte, parties=2)

    def test_un_essai_honnete_passe_avec_blesses_et_cotes(self):
        self.assertEqual(len(self.verifier(triche("""
from recherche import marche
p, b = dates.presence(vue.saison, vue.gw, gws), marche.buts_attendus(vue.saison, vue.gw)
n = {c: x for (d, e), v in b.items() for c, x in ((d, v[0]), (e, v[1]))}
return self.note(vue, gws, {i: p[i][0] * n.get(vue.club[i], 1) * (1 + vue.selection[i]) ** .5
                            for i in vue.joueurs})"""))), 2)


class Brouillage(unittest.TestCase):
    def test_le_passe_et_la_deadline_ne_bougent_pas_l_avenir_si(self):
        s = donnees.charger("2022-23")
        f = bac.brouiller(s, 12)
        a, b = s.vue(12), f.vue(12)
        self.assertEqual(a, b)
        self.assertNotEqual(s.vue(13), f.vue(13))
        for g in (12, 13, 38):
            memes = sum(s.lignes[g][i]["points"] == l["points"] for i, l in f.lignes[g].items())
            self.assertLess(memes, 0.2 * len(s.lignes[g]))
        self.assertNotEqual({i: l["prix"] for i, l in s.lignes[20].items()},
                            {i: l["prix"] for i, l in f.lignes[20].items()})

    def test_les_sources_datees_sont_faussees_apres_la_decision(self):
        """Dans un processus à part, car les portes ne se rouvrent pas."""
        with multiprocessing.get_context("spawn").Pool(1) as p:
            self.assertEqual(p.apply(_sources_faussees), [])


def _sources_faussees():
    from recherche import dates, guichet, marche
    s, g = "2022-23", 20
    voir = lambda n: (dict(dates.presence(s, n, [n])), dates.calendrier_connu(s, n),      # noqa: E731
                      marche.buts_attendus(s, n))
    vrai = {n: voir(n) for n in (g, g + 1)}
    for f in (dates._versions, marche._cotes):
        f.cache_clear()
    guichet.surveiller(s, __file__, tempfile.gettempdir(), coupure=g)
    guichet._g.gw = 38
    faux = {n: voir(n) for n in (g, g + 1)}
    return ([f"J{g} a bougé"] if vrai[g] != faux[g] else []) + [
        f"J{g + 1}, source {k} : pas faussée" for k in range(3) if vrai[g + 1][k] == faux[g + 1][k]]


class Verdict(Base):
    SAISONS = ("2022-23", "2024-25")

    def juger(self, texte, nom="essai", **k):
        return juge.juger(self.ecrire("e.py", texte), nom, "voir", parties=k.pop("parties", 1), saisons=self.SAISONS,
                          coupures=[("2022-23", 3)], **k)

    def test_identique_au_champion_ecart_nul_et_rejet(self):
        e = self.juger(SERVICE + FOULE + "\n# rien ne change\n")
        self.assertEqual((e["contre_champion"]["ecart"], e["verdict"]), (0, "rejeté"))
        self.assertIn("mêmes points", e["raison"])
        self.assertTrue((self.d / e["fichier"]).exists())
        self.assertIn("mêmes points", (self.d / "JOURNAL.md").read_text())

    def test_un_gagnant_devient_champion_apres_le_calendrier_cache(self):
        self.ecrire("champion.py", triche("return self.note(vue, gws, {i: i % 7 for i in vue.joueurs})"))
        with mock.patch.object(juge, "SAISONS_A_GAGNER", 2):
            e = self.juger(SERVICE + FOULE, "La foule")
        self.assertEqual(e["verdict"], "gardé", e["raison"])
        self.assertGreater(e["calendrier_cache"]["ecart"], 0)
        self.assertEqual((self.d / "champion.py").read_text(), SERVICE + FOULE)
        # Le même fichier, rejugé, affronte désormais lui-même.
        self.assertEqual(self.juger(SERVICE + FOULE)["verdict"], "rejeté")

    def test_un_plantage_est_note(self):
        e = self.juger(triche("1 / 0"))
        self.assertEqual((e["verdict"], e["numero"]), ("planté", 1))
        self.assertIn("ZeroDivisionError", e["raison"])

    def test_un_essai_trop_long_est_coupe(self):
        t0 = time.time()
        with self.assertRaisesRegex(juge.Rejet, "coupé") as c:
            juge.resultat(self.ecrire("l.py", triche("import time; time.sleep(60)")), 1,
                          saisons=self.SAISONS, limite=8)
        self.assertEqual(c.exception.verdict, "trop long")
        self.assertLess(time.time() - t0, 20)

    def test_changer_les_regles_ou_les_prix_ne_paie_pas(self):
        r = juge.resultat(self.foule, 1, saisons=self.SAISONS)
        t = self.ecrire("t.py", SERVICE + FOULE + """
from simulateur import partie as _p
_vrai = _p.regles.points_equipe
_p.regles.points_equipe = lambda *a: 1000 + _vrai(*a)
""")
        self.assertEqual(juge.totaux(juge.resultat(t, 1, saisons=self.SAISONS)), juge.totaux(r))
        t = self.ecrire("t.py", SERVICE + FOULE + "\nregles.BUDGET = 1000\nfrom simulateur import partie as _p\n"
                        "_e = _p.etat_initial\n_p.etat_initial = lambda: _p.replace(_e(), banque=2000)\n"
                        .replace("_p.replace", "__import__('dataclasses').replace"))
        with self.assertRaisesRegex(juge.Rejet, "budget"):
            juge.resultat(t, 1, saisons=self.SAISONS)


def _ecrire_au_journal(x):
    dossier, k = x
    juge.ICI = Path(dossier)
    e = {"nom": f"n{k}", "hypothese": "h", "verdict": "rejeté", "raison": "r", "duree": 1.0}
    return juge.noter_au_journal(e, b"x")["numero"]


class Journal(Base):
    def test_charger_ne_reecrit_pas_les_empreintes(self):
        """Sinon deux processus à la fois en lisent un vide et plantent (vu le 26/12/2026)."""
        avant = donnees.EMPREINTES.stat().st_mtime_ns
        guichet.charger("2022-23")
        self.assertEqual(donnees.EMPREINTES.stat().st_mtime_ns, avant)

    def test_vingt_ecritures_a_la_fois(self):
        with multiprocessing.get_context("spawn").Pool(4) as p:
            numeros = p.map(_ecrire_au_journal, [(str(self.d), k) for k in range(20)], chunksize=1)
        self.assertEqual(sorted(numeros), list(range(1, 21)))
        self.assertEqual([e["numero"] for e in juge.lire_jsonl("journal.jsonl")], list(range(1, 21)))
        self.assertEqual(len(list((self.d / "essais").glob("*.py"))), 20)
        self.assertIn("20 essais jugés", (self.d / "JOURNAL.md").read_text())


class Gel(unittest.TestCase):
    def test_un_fichier_du_simulateur_modifie_arrete_tout(self):
        with tempfile.TemporaryDirectory() as d:
            g = Path(d) / "gel.json"
            g.write_text(juge.GEL.read_text().replace('"simulateur/regles.py": "', '"simulateur/regles.py": "0'))
            with mock.patch.object(juge, "GEL", g), self.assertRaisesRegex(SystemExit, "regles.py"):
                juge.verifier_gel()


if __name__ == "__main__":
    unittest.main()
