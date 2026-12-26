# -*- coding: utf-8 -*-
"""Pour chaque journée des parties du champion : ce que vaudrait chaque joker, prévu et réel.

    OMP_NUM_THREADS=1 python3 -m recherche.labo_jokers_mesures [voile]"""

import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from recherche.labo_jokers import DOSSIER, RACINE, guichet, module, previsions, saison
from simulateur import regles
from simulateur.partie import jouer

PARTIES = 3


def mesurer(x):
    nom, voile = x
    C = module(RACINE / "recherche/champion.py", "champion_labo")
    s, P = saison(nom, voile), previsions(nom, voile)
    lignes = []

    class Pol(C.Politique):
        def commencer(self, saison):
            def f(vue, gws):
                ids, g0, E = P[vue.gw]
                k = [g0.index(g) for g in gws]
                return {i: E[n, k] for n, i in enumerate(ids)}
            self.previsions = f

        def obj(self, vue, etat, ep, joker):
            """Valeur prévue (mêmes poids que le programme) de l'équipe choisie."""
            eff, onze = self.choisir(vue, etat, ep, joker)
            H = len(next(iter(ep.values())))
            tot = 0
            for h in range(H):
                e = {i: ep[i][h] for i in eff}
                o = C.meilleur_onze(eff, e, vue.poste) if h else onze
                tot += C.ACTUALISATION ** h * (sum(e[i] for i in o) + max(e[i] for i in o)
                                             + C.POIDS_BANC * sum(e[i] for i in eff if i not in o))
            return tot, eff, onze

        def decider(self, vue, etat):
            d = super().decider(vue, etat)
            if not etat.effectif:
                return d
            gws = [g for g in range(vue.gw, vue.gw + C.HORIZON) if g in vue.calendrier]
            ep = self.points_attendus(vue, gws)
            l = s.lignes[vue.gw]
            reel = lambda i: l[i]["points"] if i in l else 0            # noqa: E731
            fiches = {i: regles.Fiche(s.postes[i], l[i]["points"], l[i]["minutes"]) for i in l}
            for i in vue.joueurs:
                fiches.setdefault(i, regles.Fiche(s.postes[i], 0, 0))
            # sans joker
            v0, eff0, onze0 = self.obj(vue, etat, ep, None)
            n0 = sum(i not in etat.effectif for i in eff0)
            cout = 4 * max(0, n0 - etat.libres)
            d0 = self.ranger(vue, etat, eff0, onze0, ep, None)
            r0 = regles.points_equipe(d0.equipe, d0.capitaine, d0.vice, fiches)
            e0 = {i: ep[i][0] for i in eff0}
            p0 = sum(e0[i] for i in onze0) + max(e0[i] for i in onze0)
            # free hit
            ep1 = {i: v[:1] for i, v in ep.items()}
            f, o = self.choisir(vue, etat, ep1, "freehit")
            df = self.ranger(vue, etat, f, o, ep1, "freehit")
            pf = sum(ep[i][0] for i in o) + max(ep[i][0] for i in o)
            rf = regles.points_equipe(df.equipe, df.capitaine, df.vice, fiches)
            vw, *_ = self.obj(vue, etat, ep, "wildcard")
            lignes.append(dict(saison=nom, v=self.variation, gw=vue.gw, joker=d.joker, libres=etat.libres,
                               n0=n0, cout=cout, tc_p=max(e0[i] for i in onze0),
                               tc_r=regles.points_equipe(d0.equipe, d0.capitaine, d0.vice, fiches, "3xc") - r0,
                               bb_p=sum(e0.values()) - sum(e0[i] for i in onze0),
                               bb_r=regles.points_equipe(d0.equipe, d0.capitaine, d0.vice, fiches, "bboost") - r0,
                               fh_p=pf - p0, fh_r=rf - r0, wc_p=vw - v0 + cout))
            return d
    for v in range(PARTIES):
        jouer(s, Pol(variation=v))
    return lignes


if __name__ == "__main__":
    voile = "voile" in sys.argv
    with ProcessPoolExecutor(2) as ex:
        out = [l for r in ex.map(mesurer, [(n, voile) for n in guichet.JOUABLES]) for l in r]
    pickle.dump(out, open(DOSSIER / f"mesures-{int(voile)}.pkl", "wb"))
    print(len(out))
