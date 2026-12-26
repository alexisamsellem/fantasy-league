# -*- coding: utf-8 -*-
"""Les parties neuves se jouent et se comptent comme chez le juge, sans toucher au journal.

Une à deux minutes. `python3 -m unittest recherche.tests.test_parties_neuves`"""

import argparse
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from recherche import juge, parties_neuves as pn
from recherche.tests.test_juge import FOULE, LIT_L_AVENIR, SERVICE

SAISONS = ("2022-23",)


class PartiesNeuves(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        (self.d / "juge").mkdir()
        self.foule = self.ecrire("foule.py", SERVICE + FOULE)
        for ou, nom, valeur in ((pn, "SORTIE", self.d / "neuves"), (juge, "TRAVAIL", self.d / "juge"),
                                (juge, "REFERENCES", {pn.REFERENCE: self.foule})):
            p = mock.patch.object(ou, nom, valeur)
            p.start()
            self.addCleanup(p.stop)

    def ecrire(self, nom, texte):
        (self.d / nom).write_text(texte, encoding="utf-8")
        return self.d / nom

    def test_memes_points_que_le_juge_dans_les_deux_calendriers(self):
        for voile in (False, True):
            j = juge.resultat(self.foule, 2, voile, SAISONS)
            n = pn.resultat(self.foule, (0, 1), voile, SAISONS)
            self.assertEqual((n["saisons"], n["decisions"]), (j["saisons"], j["decisions"]))
            # La partie 1 demandée seule reste la partie 1.
            seule = pn.resultat(self.foule, (1, 1), voile, SAISONS)
            for s in SAISONS:
                self.assertEqual(seule["saisons"][s]["points"], j["saisons"][s]["points"][1:])
                self.assertNotEqual(seule["saisons"][s]["points"][0], j["saisons"][s]["points"][0])

    def test_appariement_et_journal_intact(self):
        avant = [(juge.ICI / f).read_bytes() for f in ("journal.jsonl", "JOURNAL.md")]
        m = pn.mesurer(self.foule, (12, 12), SAISONS)
        for c in m.values():                          # contre lui-même, partie à partie : zéro
            self.assertEqual((c["contre_reel"]["bas"], c["contre_reel"]["haut"], c["tient"]), (0, 0, False))
        self.assertEqual(avant, [(juge.ICI / f).read_bytes() for f in ("journal.jsonl", "JOURNAL.md")])
        json.dumps(m)

    def test_les_portes_restent_fermees(self):
        with self.assertRaises(juge.Rejet) as c:
            pn.resultat(self.ecrire("t.py", LIT_L_AVENIR), (12, 12), False, SAISONS)
        self.assertEqual(c.exception.verdict, "fuite")
        with self.assertRaises(PermissionError):
            pn.resultat(self.foule, (12, 12), saisons=("2019-20",))

    def test_les_bornes(self):
        self.assertEqual((pn.intervalle("12-35"), pn.intervalle("7")), ((12, 35), (7, 7)))
        with self.assertRaises(argparse.ArgumentTypeError):
            pn.intervalle("9-3")


if __name__ == "__main__":
    unittest.main()
