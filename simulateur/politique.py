# -*- coding: utf-8 -*-
"""Prévisions → équipe. La même politique pour toutes les méthodes.

Un seul programme linéaire par journée : effectif, onze de la journée, onze
moyen des journées suivantes, capitaine, transferts et coûts."""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_array

from . import regles
from .partie import Decision


def plan_jokers(calendrier, depuis=1, disponibles=None):
    """{journée: joker}, d'après le calendrier et les jokers qui restent.

    Même plan pour toutes les méthodes : banc renforcé et triple capitaine aux
    plus grosses journées doubles, free hit à la plus grosse journée blanche,
    wildcard juste avant le banc renforcé. Sans journée double ni blanche, le
    plan tombe à des dates fixes. S'il reste moins de journées que de jokers,
    on garde ceux qui rapportent le plus, dans l'ordre mesuré par le
    simulateur : wildcard, banc renforcé, triple capitaine, free hit."""
    def doubles(g):
        clubs = [c for m in calendrier[g] for c in m]
        return len(clubs) - len(set(clubs))

    def blancs(g):
        return 20 - len({c for m in calendrier[g] for c in m})
    plan = {}
    for f, (debut, fin) in enumerate(regles.FENETRES):
        gws = [g for g in range(max(2, debut, depuis), fin + 1) if g in calendrier]
        reste = [j for j in regles.JOKERS if disponibles is None or (f, j) in disponibles]
        reste = [j for j in ("wildcard", "bboost", "3xc", "freehit") if j in reste][:len(gws)]
        prises = set()

        def poser(joker, cle, defaut, parmi):
            libre = [g for g in parmi if g not in prises] or [g for g in gws if g not in prises]
            g = max(libre, key=lambda g: (cle(g), -abs(g - defaut)))
            prises.add(g)
            plan[g] = joker
            return g
        bb = None
        if "bboost" in reste:
            bb = poser("bboost", doubles, debut + 9, gws[1:] if "wildcard" in reste else gws)
        if "wildcard" in reste:
            if bb:
                poser("wildcard", lambda g: g, bb - 1, [g for g in gws if g < bb])
            else:
                poser("wildcard", lambda g: 0, debut + 8, gws)
        if "3xc" in reste:
            poser("3xc", doubles, debut + 12, gws)
        if "freehit" in reste:
            poser("freehit", blancs, debut + 15, gws)
    return plan


class Politique:
    def __init__(self, prevision, horizon=5, actualisation=0.85, poids_banc=0.08,
                 valeur_transfert=1.0, jokers=True, variation=0,
                 max_payants=2, max_transferts=regles.MAX_TRANSFERTS + 2):
        self.prevision = prevision
        self.nom = getattr(prevision, "nom", getattr(prevision, "__name__", "?"))
        self.horizon, self.actualisation = horizon, actualisation
        self.poids_banc, self.valeur_transfert = poids_banc, valeur_transfert
        self.jokers, self.variation = jokers, variation
        self.max_payants, self.max_transferts = max_payants, max_transferts
        self.replanifie = False

    def commencer(self, saison):
        if self.jokers is True:
            cal = {g: [] for g in saison.gws}
            for m in saison.matchs:
                cal.setdefault(m.gw, []).append((m.domicile, m.exterieur))
            # Une saison incomplète (tests) n'a pas de place pour huit jokers.
            self.plan = plan_jokers(cal) if len(cal) >= 30 else {}
            # Journées doubles annoncées en cours de route : replanifier chaque
            # semaine, comme les mails.
            self.replanifie = bool(self.plan) and saison.preavis is not None
        else:
            self.plan = self.jokers or {}
        if hasattr(self.prevision, "commencer"):
            self.prevision.commencer(saison)

    def _previsions(self, vue, gws):
        ep = self.prevision(vue, gws)
        ep = {i: np.asarray(ep.get(i, np.zeros(len(gws))), float) for i in vue.joueurs}
        if self.variation:               # ±5 % : même saison, autre chemin
            r = np.random.default_rng([self.variation, vue.gw])
            ep = {i: v * (1 + 0.05 * r.standard_normal(len(v))) for i, v in ep.items()}
        return ep

    def _candidats(self, vue, ep, etat):
        garde = set(etat.effectif)
        total = {i: ep[i].sum() for i in vue.joueurs}
        for poste, n in regles.EFFECTIF.items():
            ids = [i for i in vue.joueurs if vue.poste[i] == poste]
            for cle, k in ((lambda i: -ep[i][0], 14), (lambda i: -total[i], 18),
                           (lambda i: -total[i] / vue.prix[i], 12),
                           (lambda i: (vue.prix[i], -total[i]), 6)):
                garde |= set(sorted(ids, key=lambda i: (cle(i), i))[:k])
        return sorted(garde)

    def decider(self, vue, etat):
        gws = [g for g in range(vue.gw, vue.gw + self.horizon) if g in vue.calendrier]
        ep = self._previsions(vue, gws)
        if self.replanifie:
            self.plan = plan_jokers(vue.calendrier, vue.gw, etat.jokers)
        joker = self.plan.get(vue.gw)
        premiere = not etat.effectif
        if joker == "freehit":
            ep = {i: v[:1] for i, v in ep.items()}
        ids = self._candidats(vue, ep, etat)
        n = len(ids)
        poids = self.actualisation ** np.arange(1, len(next(iter(ep.values()))))
        e0 = np.array([ep[i][0] for i in ids])
        e1 = np.array([(ep[i][1:] * poids).sum() for i in ids])
        possede = np.array([i in etat.effectif for i in ids], float)
        valeur = np.array([regles.prix_vente(etat.effectif[i], vue.prix[i])
                           if i in etat.effectif else vue.prix[i] for i in ids], float)
        poste = np.array([vue.poste[i] for i in ids])
        club = np.array([vue.club[i] for i in ids])

        # Variables : effectif, onze, capitaine, onze futur, capitaine futur, payants.
        S, X, C, Y, D = (np.arange(n) + k * n for k in range(5))
        H = 5 * n
        gratuit = premiere or joker in ("wildcard", "freehit")
        c = np.zeros(H + 1)
        banc = 1.0 if joker == "bboost" else self.poids_banc
        c[S] -= banc * e0 + self.poids_banc * e1
        c[X] -= (1 - banc) * e0
        c[C] -= e0 * (2 if joker == "3xc" else 1)
        c[Y] -= (1 - self.poids_banc) * e1
        c[D] -= e1
        c[H] = regles.COUT_TRANSFERT
        if not gratuit:                  # un transfert gardé vaut quelque chose
            c[S] += self.valeur_transfert * (1 - possede)
        c[S] += 1e-7 * np.arange(n)      # égalités tranchées toujours pareil

        L, bas, haut = [], [], []

        def contrainte(cols, vals, lo, hi):
            L.append((cols, vals))
            bas.append(lo)
            haut.append(hi)
        un = np.ones(n)
        for a, b in ((X, S), (Y, S), (C, X), (D, Y)):
            for k in range(n):
                contrainte([a[k], b[k]], [1, -1], -1, 0)
        for p, q in regles.EFFECTIF.items():
            m = poste == p
            contrainte(S[m], un[m], q, q)
            for v in (X, Y):
                contrainte(v[m], un[m], regles.MINIMUM_ONZE[p], regles.MAXIMUM_ONZE[p])
        for k in np.unique(club):
            contrainte(S[club == k], un[club == k], 0, regles.MAX_PAR_CLUB)
        for v, q in ((X, 11), (Y, 11), (C, 1), (D, 1)):
            contrainte(v, un, q, q)
        contrainte(S, valeur, 0, etat.banque + (valeur * possede).sum())
        if not gratuit:
            contrainte(np.append(S, H), np.append(1 - possede, -1), 0, etat.libres)
            bas[-1] = -np.inf
            contrainte(S, 1 - possede, 0, self.max_transferts)
        lignes = np.concatenate([np.full(len(cols), r) for r, (cols, _) in enumerate(L)])
        A = coo_array((np.concatenate([v for _, v in L]),
                       (lignes, np.concatenate([k for k, _ in L]))),
                      shape=(len(L), H + 1)).tocsr()
        borne = np.ones(H + 1)
        borne[H] = self.max_payants
        r = milp(c, constraints=LinearConstraint(A, bas, haut),
                 integrality=np.ones(H + 1), bounds=Bounds(0, borne),
                 options={"mip_rel_gap": 1e-4, "time_limit": 20})
        if r.x is None:
            raise RuntimeError(f"{vue.saison} GW{vue.gw} : aucune équipe trouvée ({r.message})")
        x = r.x > 0.5
        effectif = [ids[k] for k in range(n) if x[S[k]]]
        onze = [ids[k] for k in range(n) if x[X[k]]]
        return self._decision(vue, etat, effectif, onze, ep, joker)

    def _decision(self, vue, etat, effectif, onze, ep, joker):
        """Capitaine, vice et ordre du banc, puis la décision complète."""
        if joker == "bboost":            # le onze n'est pas unique : on le refait
            onze = self._onze(effectif, {i: ep[i][0] for i in effectif}, vue.poste)
        jour = lambda i: (-ep[i][0], i)                         # noqa: E731
        onze.sort(key=jour)
        reste = sorted((i for i in effectif if i not in onze),
                       key=lambda i: (vue.poste[i] != regles.GARDIEN, *jour(i)))
        return Decision(
            entrants=[i for i in effectif if i not in etat.effectif],
            sortants=[i for i in etat.effectif if i not in effectif],
            equipe=onze + reste, capitaine=onze[0], vice=onze[1], joker=joker)

    @staticmethod
    def _onze(effectif, ep, poste):
        tri = {p: sorted((i for i in effectif if poste[i] == p),
                         key=lambda i: (-ep[i], i)) for p in regles.EFFECTIF}
        onze = [i for p, q in regles.MINIMUM_ONZE.items() for i in tri[p][:q]]
        reste = sorted((i for p in (2, 3, 4) for i in tri[p] if i not in onze),
                       key=lambda i: (-ep[i], i))
        return onze + reste[:11 - len(onze)]
