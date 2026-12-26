# -*- coding: utf-8 -*-
"""Le vrai moteur du conseiller, nourri avec les archives.

Trois différences avec la production, faute de données : personne n'est signalé
blessé, les tireurs de penalties sont inconnus, et les points de contribution
défensive sont retirés des saisons où ils n'existaient pas (avant 2025/26)."""

import numpy as np

from fpl_advisor.collect import HISTORY_GWS
from fpl_advisor.forecasting import priors
from fpl_advisor.forecasting.minutes import appearance_history, minutes_model
from fpl_advisor.forecasting.projection import project_player

CUMUL = ("minutes", "xg", "xa", "bonus", "jaunes", "arrets", "titulaire")


def _defense(ligne):
    d = ligne.get("defense")
    return dict(zip(("clearances_blocks_interceptions", "tackles", "recoveries"), d)) if d else {}


class MoteurActuel:
    def __init__(self, saison_en_cours=True):
        self.saison_en_cours = saison_en_cours
        self.nom = "moteur" if saison_en_cours else "moteur-avant-A14"

    def _parsed(self, vue):
        """La vue, dans le format de snapshot que lit le moteur."""
        cumul = {i: dict.fromkeys(CUMUL, 0) for i in vue.joueurs}
        for lignes in vue.passe.values():
            for i, l in lignes.items():
                for k in CUMUL:
                    cumul[i][k] += l[k]
        elements = []
        for i in vue.joueurs:
            c = cumul[i]
            par90 = 90 / c["minutes"] if c["minutes"] else 0
            elements.append({
                "id": i, "web_name": vue.noms[i], "element_type": vue.poste[i],
                "team": vue.club[i], "now_cost": vue.prix[i], "status": "a",
                "minutes": c["minutes"], "starts": c["titulaire"],
                "bonus": c["bonus"], "yellow_cards": c["jaunes"],
                "expected_goals_per_90": c["xg"] * par90,
                "expected_assists_per_90": c["xa"] * par90,
                "saves_per_90": c["arrets"] * par90})
        joues = [{"event": m.gw, "team_h": m.domicile, "team_a": m.exterieur,
                  "finished": True, "team_h_score": m.buts_dom,
                  "team_a_score": m.buts_ext} for m in vue.resultats]
        a_venir = [{"event": g, "team_h": d, "team_a": e, "finished": False}
                   for g, ms in vue.calendrier.items() for d, e in ms]
        ref = {}
        for c in vue.clubs:
            b = vue.clubs_precedents.get(c)
            ref[c] = ({"gf90": b[0] / b[2], "ga90": b[1] / b[2], "promoted": False}
                      if b else {"gf90": None, "ga90": None, "promoted": True})
        return {
            "bootstrap": {"teams": [{"id": c, "name": n} for c, n in vue.clubs.items()],
                          "elements": elements},
            "fixtures": (joues if self.saison_en_cours else []) + a_venir,
            "live": {g: {"elements": [
                {"id": i, "stats": {"minutes": l["minutes"], "starts": l["titulaire"],
                                    **_defense(l)}}
                for i, l in vue.passe[g].items()]}
                for g in sorted(vue.passe)[-HISTORY_GWS:]},
            "history_past": {i: [{"season_name": "précédente",
                                  "minutes": p["minutes"], "starts": p["titulaire"],
                                  "expected_goals": p["xg"], "expected_assists": p["xa"],
                                  "bonus": p["bonus"]}]
                             for i, p in vue.saison_precedente.items() if p["minutes"]},
            "team_ref": ref if vue.clubs_precedents else None}

    def __call__(self, vue, gws):
        a_defense = any("defense" in l for g in vue.passe.values() for l in g.values())
        parsed, sc = self._parsed(vue), priors.params("central")
        out = {}
        for e in parsed["bootstrap"]["elements"]:
            hist, _ = appearance_history(parsed, e["id"])
            mn = minutes_model(e, hist, parsed=parsed, scenario=sc)
            v = []
            for gw in gws:
                p = project_player(parsed, e, gw, minutes=mn, scenario=sc)
                v.append(p["ep"] - (0 if a_defense else p["components"]["defcon"]))
            out[e["id"]] = np.array(v)
        return out
