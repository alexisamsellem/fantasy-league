# -*- coding: utf-8 -*-
"""Rien de postérieur à une deadline. `python -m unittest recherche.tests.test_dates`."""

import csv
import unittest
from collections import Counter
from datetime import timedelta
from unittest import mock

from fpl_advisor import envois
from recherche import dates

PRETES = (dates.DOSSIER / "deadlines.json").exists()


class TestCoupure(unittest.TestCase):
    """Sur des données fabriquées : la coupure est stricte."""

    def test_instantane_pile_a_la_deadline_refuse(self):
        limite = dates._date("2024-01-10T11:00:00Z")
        for ecart, attendu in ((-1, "pile"), (0, "avant"), (1, "avant")):
            v = ([limite - timedelta(days=2), limite + timedelta(seconds=ecart)],
                 ["avant", "pile"])
            with mock.patch.object(dates, "deadline", return_value=limite), \
                    mock.patch.object(dates, "_versions", return_value=v):
                self.assertEqual(dates._derniere("etats", "x", 1, 0)[1], attendu)

    def test_avance_du_mail(self):
        limite = dates._date("2024-01-10T11:00:00Z")
        coupe = limite - timedelta(hours=dates.AVANCE_MAIL)
        v = ([coupe - timedelta(hours=5), coupe, limite - timedelta(minutes=3)],
             ["utilisable", "pile", "trop tard"])
        with mock.patch.object(dates, "deadline", return_value=limite), \
                mock.patch.object(dates, "_versions", return_value=v):
            self.assertEqual(dates._derniere("etats", "x", 1, dates.AVANCE_MAIL)[1],
                             "utilisable")
            self.assertEqual(dates._derniere("etats", "x", 1, 0)[1], "trop tard")
            for interdit in (-1, float("nan")):
                with self.assertRaises(ValueError):
                    dates._derniere("etats", "x", 1, interdit)

    def test_avance_mail_est_celle_des_mails(self):
        self.assertEqual(timedelta(hours=dates.AVANCE_MAIL), envois.PRINCIPAL_AVANT)

    def test_rien_avant(self):
        limite = dates._date("2024-01-10T11:00:00Z")
        with mock.patch.object(dates, "deadline", return_value=limite), \
                mock.patch.object(dates, "_versions", return_value=([limite], ["x"])):
            self.assertEqual(dates._derniere("etats", "x", 1, 0), (None, None))
            self.assertIsNone(dates.calendrier_connu("x", 1))


@unittest.skipUnless(PRETES, "lancer recherche.collecte_dates d'abord")
class TestDonnees(unittest.TestCase):
    def test_etats_anterieurs(self):
        for s in dates.SAISONS:
            for gw in range(1, 39):
                for avance in (0, dates.AVANCE_MAIL):
                    limite = dates.deadline(s, gw) - timedelta(hours=avance)
                    e = dates.etat_joueurs(s, gw, avance)
                    self.assertLess(e["instant"], limite)
                    self.assertGreater(e["age_jours"] * 24, avance)
                    for j in e["joueurs"].values():
                        if j["news_added"]:
                            self.assertLess(dates._date(j["news_added"]), limite, (s, gw, j))
                self.assertEqual(dates.etat_joueurs(s, gw)["instant"], e["instant"])

    def test_calendriers_anterieurs(self):
        for s in dates.SAISONS:
            for gw in range(1, 39):
                self.assertGreater(dates.age_calendrier(s, gw) * 24, dates.AVANCE_MAIL)
                cal = dates.calendrier_connu(s, gw)
                self.assertTrue(all(g >= gw for g in cal))

    def test_presence_suit_la_regle_des_mails(self):
        for s in dates.SAISONS:
            for gw in (1, 12, 20, 34):
                gws = range(gw, gw + 5)
                p, e = dates.presence(s, gw, gws), dates.etat_joueurs(s, gw)["joueurs"]
                self.assertEqual(set(p), set(e))
                for i, j in e.items():
                    self.assertEqual(len(p[i]), 5)
                    c = j["chance_of_playing_next_round"]
                    if j["status"] == "a":
                        self.assertEqual(p[i], [1] * 5)
                    elif c is not None:
                        self.assertEqual(p[i][0], c / 100)
                self.assertEqual(p[-1], [1] * 5)
                self.assertEqual(p.get(-1), [1] * 5)
        with self.assertRaises(ValueError):
            dates.presence("2022-23", 5, [6, 7])

    def test_deadline_avant_les_matchs(self):
        for s in dates.SAISONS:
            with open(f"data/archives-fpl/{s}-fixtures.csv", encoding="utf-8") as fh:
                for f in csv.DictReader(fh):
                    if f["event"] and f["kickoff_time"]:
                        self.assertLessEqual(
                            dates.deadline(s, int(float(f["event"]))) + timedelta(minutes=90),
                            dates._date(f["kickoff_time"]))

    def test_calendrier_complet(self):
        for s in dates.SAISONS:
            for v in dates._versions("calendriers", s)[1]:
                tous = [tuple(m) for ms in v["matchs"].values() for m in ms]
                tous += [tuple(m) for m in v["sans_date"]]
                self.assertEqual(set(Counter(tous).values()), {1})
                self.assertEqual(len(tous), 380)


if __name__ == "__main__":
    unittest.main()
