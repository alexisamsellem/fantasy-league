# -*- coding: utf-8 -*-
"""Planifier plusieurs journées à la fois, puis ne jouer que la première.

Un seul programme linéaire décrit l'effectif, le onze et le capitaine de chaque
journée à venir, les transferts gratuits qui s'accumulent et les transferts
payants. Les jokers prévus y figurent : une wildcard se construit donc pour le
banc renforcé qui la suit. Tout est recalculé la semaine d'après."""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_array

from . import regles
from .politique import Politique


class Planificateur(Politique):
    def __init__(self, prevision, horizon=5, max_payants=2, candidats=0.5,
                 exactes=1, ecart=5e-3, **k):
        super().__init__(prevision, horizon=horizon, **k)
        self.max_payants, self.part_candidats = max_payants, candidats
        self.exactes, self.ecart = exactes, ecart

    def decider(self, vue, etat):
        if self.plan.get(vue.gw) == "freehit":     # une seule journée : cas simple
            return super().decider(vue, etat)
        gws = [g for g in range(vue.gw, vue.gw + self.horizon) if g in vue.calendrier]
        ep = self._previsions(vue, gws)
        ids = self._candidats(vue, ep, etat, self.part_candidats)
        n, T = len(ids), len(gws)
        E = np.array([ep[i] for i in ids])
        jokers = [self.plan.get(g) for g in gws]
        premiere = not etat.effectif
        possede = np.array([i in etat.effectif for i in ids], float)
        valeur = np.array([regles.prix_vente(etat.effectif[i], vue.prix[i])
                           if i in etat.effectif else vue.prix[i] for i in ids], float)
        poste = np.array([vue.poste[i] for i in ids])
        club = np.array([vue.club[i] for i in ids])

        # Par journée : effectif S, onze X, capitaine C, achats A ; puis
        # transferts gratuits F (avant la journée) et payants H.
        bloc = 4 * n
        S = [np.arange(n) + t * bloc for t in range(T)]
        X, C, A = ([s + k * n for s in S] for k in (1, 2, 3))
        F = T * bloc + np.arange(T + 1)
        H = T * bloc + T + 1 + np.arange(T)
        N = T * bloc + 2 * T + 1
        c, entier = np.zeros(N), np.zeros(N)
        lo, hi = np.zeros(N), np.ones(N)
        hi[F], hi[H] = regles.MAX_TRANSFERTS, self.max_payants
        lo[F[0]] = hi[F[0]] = etat.libres
        lignes, cols, vals, bas, haut = [], [], [], [], []

        def contrainte(k, v, a, b):
            lignes.append(np.full(len(k), len(bas)))
            cols.append(k)
            vals.append(v)
            bas.append(a)
            haut.append(b)

        def par_joueur(termes, a, b):
            """Une contrainte par joueur : somme de ±variable entre a et b."""
            r = len(bas) + np.arange(n)
            for k, signe in termes:
                lignes.append(r)
                cols.append(k)
                vals.append(np.full(n, float(signe)))
            bas.extend(np.broadcast_to(a, n))
            haut.extend(np.broadcast_to(b, n))
        un = np.ones(n)
        total = etat.banque + (valeur * possede).sum()
        for t, j in enumerate(jokers):
            w = self.actualisation ** t
            e = E[:, t] * w
            # Seule la première semaine est jouée ; au-delà de `exactes`, on
            # accepte des demi-joueurs, ce qui divise le temps de calcul.
            entier[S[t]] = t < self.exactes
            if t == 0:
                entier[X[t]] = entier[C[t]] = 1
            fige = j == "freehit"
            if not fige:
                banc = 1.0 if j == "bboost" else self.poids_banc
                c[S[t]] -= banc * e
                c[X[t]] -= (1 - banc) * e
                c[C[t]] -= e * (2 if j == "3xc" else 1)
            c[S[t]] += 1e-7 * np.arange(n)
            c[A[t]] += 1e-3                       # à égalité, ne rien faire
            for p, q in regles.EFFECTIF.items():
                m = poste == p
                contrainte(S[t][m], un[m], q, q)
                contrainte(X[t][m], un[m], regles.MINIMUM_ONZE[p], regles.MAXIMUM_ONZE[p])
            for k in np.unique(club):
                contrainte(S[t][club == k], un[club == k], 0, regles.MAX_PAR_CLUB)
            contrainte(X[t], un, 11, 11)
            contrainte(C[t], un, 1, 1)
            contrainte(S[t], valeur, 0, total)
            par_joueur([(X[t], 1), (S[t], -1)], -1, 0)
            par_joueur([(C[t], 1), (X[t], -1)], -1, 0)
            if t == 0:
                par_joueur([(A[t], 1), (S[t], -1)], -possede, np.inf)
            else:
                par_joueur([(A[t], 1), (S[t], -1), (S[t - 1], 1)], 0, np.inf)
            achats = (A[t], un)
            if t == 0 and premiere:
                contrainte(np.array([F[1]]), np.ones(1), 1, 1)
                hi[H[t]] = 0
            elif j == "wildcard" or fige:
                if fige:                          # l'effectif ne bouge pas
                    contrainte(*achats, 0, 0)
                contrainte(np.array([F[t + 1], F[t]]), np.array([1., -1.]), 0, 0)
                hi[H[t]] = 0
            else:
                c[H[t]] += regles.COUT_TRANSFERT * w
                # achats ≤ gratuits + payants ; le reste passe à la suivante, +1
                contrainte(np.append(A[t], [F[t], H[t]]), np.append(un, [-1., -1.]), -np.inf, 0)
                contrainte(np.append(A[t], [F[t + 1], F[t], H[t]]),
                           np.append(un, [1., -1., -1.]), -np.inf, 1)
        # Un transfert encore en poche à la fin du plan garde sa valeur.
        c[F[T]] -= self.valeur_transfert * self.actualisation ** (T - 1)

        M = coo_array((np.concatenate(vals), (np.concatenate(lignes), np.concatenate(cols))),
                      shape=(len(bas), N)).tocsr()
        entier[H[0]] = 1
        r = milp(c, constraints=LinearConstraint(M, bas, haut), integrality=entier,
                 bounds=Bounds(lo, hi), options={"mip_rel_gap": self.ecart, "time_limit": 15})
        if r.x is None:
            raise RuntimeError(f"{vue.saison} GW{vue.gw} : aucun plan trouvé ({r.message})")
        effectif = [ids[k] for k in range(n) if r.x[S[0][k]] > 0.5]
        onze = [ids[k] for k in range(n) if r.x[X[0][k]] > 0.5]
        return self._decision(vue, etat, effectif, onze, ep, jokers[0])
