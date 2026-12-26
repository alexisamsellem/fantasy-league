# -*- coding: utf-8 -*-
"""Le calendrier tel qu'on le connaissait à chaque deadline. Fait partie du juge : gelé.

Le simulateur montre dès août les journées doubles et blanches de mai. Cette enveloppe
montre à la journée N ce que FPL affichait alors (`recherche/dates.py`). Sans cette
donnée, un match déplacé n'apparaît à sa vraie place que quatre journées avant ; le
numéro du match, donné dans l'ordre du calendrier d'origine, dit d'où il vient."""

import csv
from dataclasses import fields

from simulateur import donnees
from simulateur.donnees import Match, Saison

PREAVIS = 4                              # journées, quand aucune date n'est connue


def _origines(saison):
    """[(journée d'origine, journée jouée, domicile, extérieur)]."""
    with open(donnees._chemin(saison, "fixtures.csv"), newline="", encoding="utf-8") as fh:
        return [((int(f["id"]) - 1) // 10 + 1, int(float(f["event"])),
                 int(f["team_h"]), int(f["team_a"]))
                for f in csv.DictReader(fh) if f["event"]]


def calendrier_devine(origines, gw):
    """Repli : {journée: [(domicile, extérieur)]} avec un préavis fixe."""
    cal = {}
    for avant, apres, d, e in origines:
        if apres < gw:
            continue
        if avant == apres or apres - gw <= PREAVIS:
            cal.setdefault(apres, []).append((d, e))
        elif avant - gw > PREAVIS:
            cal.setdefault(avant, []).append((d, e))
        # sinon : retiré de sa journée, nouvelle date pas encore annoncée
    return cal


def calendriers(s):
    """({journée: calendrier vu avant sa deadline}, nombre de journées devinées)."""
    from . import dates
    origines, out, devines = _origines(s.nom), {}, 0
    for gw in s.gws:
        try:
            cal = dates.calendrier_connu(s.nom, gw)
        except (OSError, KeyError):              # saison jamais relevée
            cal = None
        if not cal:
            cal, devines = calendrier_devine(origines, gw), devines + 1
        # 2022-23 J7, annulée en entier, n'existe pas dans le simulateur.
        out[gw] = {g: list(m) for g, m in sorted(cal.items()) if g >= gw and m and g in s.lignes}
    return out, devines


class SaisonVoilee(Saison):
    """La même saison, dont `vue` montre le calendrier de l'époque."""

    def __init__(self, vraie, connus):
        super().__init__(**{f.name: getattr(vraie, f.name) for f in fields(Saison)})
        self.vraie, self.connus = vraie, connus
        # Ce que `commencer` reçoit : le programme publié avant la première journée.
        debut = connus[vraie.gws[0]]
        self.matchs = [Match(g, d, e, 0, 0) for g, ms in debut.items() for d, e in ms]

    def vue(self, gw):
        v = self.vraie.vue(gw)
        v.calendrier = {g: list(m) for g, m in self.connus[gw].items()}
        return v
