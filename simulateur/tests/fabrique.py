# -*- coding: utf-8 -*-
"""Petite saison inventée pour les tests : 8 clubs, 120 joueurs, 6 journées."""

import random

from simulateur.donnees import Match, Saison

POSTES = [1] * 2 + [2] * 5 + [3] * 5 + [4] * 3


def saison(graine=0, gws=6):
    r = random.Random(graine)
    clubs = {c: f"Club {c}" for c in range(1, 9)}
    s = Saison(nom="test", clubs=clubs)
    for c in clubs:
        for k, poste in enumerate(POSTES):
            i = c * 100 + k
            s.postes[i], s.noms[i], s.codes[i] = poste, f"J{i}", i
    for gw in range(1, gws + 1):
        ordre = list(clubs)
        r.shuffle(ordre)
        for d, e in zip(ordre[::2], ordre[1::2]):
            s.matchs.append(Match(gw, d, e, r.randint(0, 4), r.randint(0, 4)))
        for i in s.postes:
            joue = r.random() < 0.8
            s.lignes.setdefault(gw, {})[i] = {
                "club": i // 100, "matchs": 1, "minutes": 90 if joue else 0,
                "points": r.randint(0, 12) if joue else 0, "cartons": 0,
                "prix": 40 + (i * 7) % 40 + (gw if i % 3 == 0 else 0),
                "selection": r.randint(0, 100000), "buts": 0, "passes": 0,
                "xg": 0.0, "xa": 0.0, "bonus": 0, "jaunes": 0, "arrets": 0,
                "titulaire": int(joue), "menace": r.random() * 40 * joue,
                "creation": r.random() * 40 * joue, "bps": 20 * joue, "a_xg": True,
                "achats": r.randint(0, 5000), "ventes": r.randint(0, 5000)}
    return s
