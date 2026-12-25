# -*- coding: utf-8 -*-
"""Le nouveau système branché sur les mails (modèle entraîné, examen réussi).

Trois promesses : il ne bloque jamais un mail, il lit la vraie situation du
manager (transferts, jokers, équipe d'avant free hit), et HTML et texte disent
la même chose."""

import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from fpl_advisor import collect, envois, mail_systeme, systeme

CALCUL = all(importlib.util.find_spec(m) for m in ("numpy", "scipy"))


def _hist(*semaines, chips=()):
    return {"current": [{"event": g, "event_transfers": n} for g, n in semaines],
            "chips": [{"event": g, "name": c} for g, c in chips]}


class SituationTests(unittest.TestCase):
    def test_transferts_gratuits_recomptes_depuis_l_historique(self):
        f = systeme.transferts_libres
        self.assertEqual(f(_hist((1, 0))), 1)
        self.assertEqual(f(_hist((1, 0), (2, 0), (3, 0))), 3)
        self.assertEqual(f(_hist((1, 0), (2, 1), (3, 3))), 1)
        self.assertEqual(f(_hist((1, 0), (2, 0), (3, 9), chips=[(3, "wildcard")])), 2)
        self.assertEqual(f(_hist(*[(g, 0) for g in range(1, 12)])), 5)

    def test_prix_d_achat_equivalent_redonne_le_prix_de_vente(self):
        for vente, actuel in ((50, 50), (51, 53), (52, 53), (47, 47), (100, 111)):
            a = systeme.achat_equivalent(vente, actuel)
            self.assertEqual(a + (actuel - a) // 2 if actuel > a else actuel, vente)

    def test_apres_un_free_hit_on_repart_de_l_equipe_d_avant(self):
        avant = {"picks": [{"element": 1}], "entry_history": {"bank": 7}}
        my = {"picks": {"active_chip": "freehit", "picks": [{"element": 9}],
                        "entry_history": {"bank": 0}}, "picks_avant_freehit": avant}
        self.assertEqual(systeme.effectif_permanent({"my": my}), avant)
        my["picks_avant_freehit"] = None
        with self.assertRaises(systeme.Indisponible):
            systeme.effectif_permanent({"my": my})

    def test_la_collecte_garde_l_equipe_d_avant_le_free_hit(self):
        appels = []

        def faux(chemin, store=None, nom=None):
            appels.append(nom)
            return ({"active_chip": "freehit", "picks": []} if nom == "entry-5-gw18-picks"
                    else {}), None
        with mock.patch.object(collect, "get_json", faux):
            collect._collect_picks(None, 5, 18)
        self.assertEqual(appels, ["entry-5-gw18-picks", "entry-5-gw17-picks"])

    def test_retour_de_blessure(self):
        d = {18: "2026-12-29T18:00:00Z", 19: "2027-01-01T18:30:00Z", 20: "2027-01-05T18:00:00Z"}
        j = lambda **k: systeme.presence({"status": "a", "news": "",          # noqa: E731
                                          "chance_of_playing_next_round": None, **k}, d)
        self.assertEqual(j(), [1, 1, 1])
        self.assertEqual(j(status="d", chance_of_playing_next_round=75), [.75, 1, 1])
        self.assertEqual(j(status="s", chance_of_playing_next_round=0), [0, 1, 1])
        self.assertEqual(j(status="i", chance_of_playing_next_round=0,
                           news="Thigh injury - Expected back 30 Dec"), [0, 1, 1])
        self.assertEqual(j(status="i", chance_of_playing_next_round=0,
                           news="Knee injury - Unknown return date"), [0, 0, 0])


def _conseil(**k):
    p = lambda i, n, et: {"id": i, "web_name": n, "element_type": et, "ep": 4.0}  # noqa: E731
    postes = [1, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4]
    onze = [p(i, f"Titu{i}", et) for i, et in enumerate(postes)]
    banc = [p(20 + i, f"Banc{i}", et) for i, et in enumerate((1, 2, 2, 3))]
    base = {"gw": 18, "joker": None, "transferts": [], "cout": 0, "libres": 2,
            "xi": onze, "bench": banc, "armband": {"captain": onze[10], "vice": onze[5]},
            "attendu": 57.3, "gain": 0.0, "jokers_restants": {}, "surveiller": {},
            "ancien": {"transfert": "aucun", "capitaine": "Titu10"}}
    base.update(k)
    return base


def _rec(**k):
    return {"gw": 18, "deadline": "2026-12-29T18:00:00Z", "leagues": [],
            "as_of": "2026-12-29T06:00:00+00:00", "systeme": _conseil(**k)}


MAINTENANT = datetime(2026, 12, 29, 9, tzinfo=timezone.utc)


class MailTests(unittest.TestCase):
    def _deux(self, rec):
        return mail_systeme.render_html(rec, MAINTENANT), mail_systeme.render_texte(rec, MAINTENANT)

    def test_joker_transferts_et_capitaine_dans_les_deux_formes(self):
        a = {"id": 90, "web_name": "Sortant", "element_type": 3, "ep": 1.0}
        rec = _rec(joker="bboost", transferts=[(a, _conseil()["xi"][4])], gain=6.2)
        for forme in self._deux(rec):
            self.assertIn("Bench Boost", forme)
            self.assertIn("Sortant → Titu4", forme)
            self.assertIn("Titu10", forme)
        s = mail_systeme.sujet(rec, MAINTENANT)
        self.assertIn("Bench Boost", s)
        self.assertIn("GW18", s)

    def test_un_transfert_payant_est_annonce(self):
        x = _conseil()["xi"]
        for forme in self._deux(_rec(cout=4, transferts=[(x[1], x[2])])):
            self.assertIn("−4", forme)

    def test_l_ancien_calcul_reste_visible_jusqu_a_la_gw20(self):
        self.assertIn("Ancien calcul", self._deux(_rec())[1])
        tard = dict(_rec(), gw=21)
        self.assertNotIn("Ancien calcul", self._deux(tard)[1])

    def test_les_noms_sont_echappes(self):
        rec = _rec()
        rec["systeme"]["xi"][3]["web_name"] = "<b>X"
        self.assertNotIn("<b>X", self._deux(rec)[0])

    def test_la_pression_des_jokers_est_dite(self):
        rec = _rec(joker="bboost", jokers_restants={18: "bboost", 19: "freehit"}, )
        self.assertIn("Free Hit en GW19", self._deux(rec)[1])


class RappelTests(unittest.TestCase):
    """Le rappel ne doit pas faire défaire des transferts déjà faits."""

    def _journal(self, dec):
        return {"gw": {"18": {"principal": {"decision": dec}}}}

    def test_silence_si_personne_ne_s_est_blesse(self):
        avant = envois.decision(_rec(surveiller={"1": 1.0, "2": 1.0}))
        apres = envois.decision(_rec(surveiller={"1": 1.0, "2": 1.0}, joker="freehit"))
        self.assertEqual(envois.arbitrer(self._journal(avant), 18, "rappel", apres), (False, []))

    def test_alerte_si_un_joueur_conseille_devient_incertain(self):
        avant = envois.decision(_rec(surveiller={"1": 1.0}))
        rec = _rec(surveiller={"1": 1.0, "3": 1.0}, armband={
            "captain": _conseil()["xi"][5], "vice": _conseil()["xi"][10]})
        rec["systeme"]["presences"] = {"1": 0.25}
        envoyer, diff = envois.arbitrer(self._journal(avant), 18, "rappel", envois.decision(rec))
        self.assertTrue(envoyer)
        self.assertTrue(any("Capitaine" in d for d in diff))


class SecoursTests(unittest.TestCase):
    def test_les_commandes_du_workflow_sont_lisibles_par_github(self):
        """« : » suivi d'une espace dans une commande sur une ligne casse tout le
        fichier, donc tous les mails. Il faut alors écrire `run: |`."""
        f = Path(__file__).resolve().parents[1] / ".github/workflows/conseiller-fpl.yml"
        for n, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            cle, _, valeur = l.strip().partition("run: ")
            if not cle and not valeur.startswith(("'", '"')):
                self.assertNotIn(": ", valeur, f"ligne {n}")

    def test_une_panne_du_nouveau_systeme_laisse_partir_l_ancien_mail(self):
        with mock.patch.object(systeme, "_calculer", side_effect=RuntimeError("panne")):
            r, erreur = systeme.conseiller({"next_gw": 18, "run_dir": "x"}, {})
        self.assertIsNone(r)
        self.assertIn("panne", erreur)

    def test_le_mail_ecrit_sur_disque_suit_le_bon_systeme(self):
        from fpl_advisor.advise import build_recommendation
        from fpl_advisor.demo import build_parsed
        from fpl_advisor.report import write_email
        rec = build_recommendation(build_parsed())
        self.assertIsNone(rec["systeme"])
        with tempfile.TemporaryDirectory() as d:
            lire = lambda: (Path(d) / f"reports/GW{rec['gw']}-mail.txt").read_text("utf-8")  # noqa: E731
            write_email(rec, d)
            self.assertIn("POURQUOI", lire())
            write_email(dict(rec, systeme=_conseil(joker="bboost")), d)
            self.assertIn("Bench Boost", lire())

    def test_rien_avant_la_gw18(self):
        self.assertEqual(systeme.conseiller({"next_gw": 17, "run_dir": "x"}, {}), (None, None))


@unittest.skipUnless(CALCUL, "numpy et scipy absents : le conseiller marche sans")
class ModeleFigeTests(unittest.TestCase):
    def test_le_modele_embarque_correspond_au_code(self):
        from simulateur import export, modele
        m = export.charger()
        self.assertEqual(m.noms, modele.NOMS)
        self.assertEqual(m.saisons, ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25"])

    def test_un_conseil_complet_sur_un_snapshot_invente(self):
        from tests.snapshot_invente import ecrire
        with tempfile.TemporaryDirectory() as d:
            parsed = ecrire(Path(d))
            c, erreur = systeme.conseiller(parsed, {"transfer": {"decision": "conserver",
                                                                 "candidates": []}})
        self.assertIsNone(erreur)
        self.assertEqual((len(c["xi"]), len(c["bench"])), (11, 4))
        self.assertIn(c["joker"], (None, "wildcard", "freehit", "bboost", "3xc"))
        json.dumps(envois.decision({"gw": 18, "systeme": c}))


if __name__ == "__main__":
    unittest.main()
