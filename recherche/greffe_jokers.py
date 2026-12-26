# -*- coding: utf-8 -*-
"""Greffe les jokers de l'essai 2 (dates par valeur prévue, effectif préparé) sur un autre essai.

    python3 recherche/greffe_jokers.py recherche/essais/004-....py data/recherche/reunion.py

Marche tant que l'essai garde `Previsions._calculer`, `decider` et `choisir` du champion de
départ. Sinon, le morceau introuvable s'affiche et rien n'est écrit. Depuis le champion de
départ, le résultat est l'essai 2 à l'octet près."""

import sys


def greffer(src):
    def r(a, b):
        nonlocal src
        if src.count(a) != 1:
            raise SystemExit(f"À greffer à la main, trouvé {src.count(a)} fois :\n{a}")
        src = src.replace(a, b)

    # 1. L'effectif prépare les jokers prévus dans les cinq semaines.
    r('''        joker = plan_jokers(vue.calendrier, vue.gw, etat.jokers).get(vue.gw)
''', '''        plan = plan_jokers(vue.calendrier, vue.gw, etat.jokers)
        joker = plan.get(vue.gw)
        self.a_venir = [plan.get(g) for g in gws]       # ce que l'effectif doit préparer
''')
    r('''        e1 = np.array([(ep[i][1:] * poids).sum() for i in ids])      # les suivantes
''', '''        futur = np.array([ep[i][1:] * poids for i in ids]).reshape(len(ids), -1)
        joues = futur.copy()             # semaines où cet effectif jouera
        for h, j in enumerate(self.a_venir[1:1 + joues.shape[1]]):
            if j == "wildcard":          # à partir de là, une autre équipe
                joues[:, h:] = 0
                break
            if j == "freehit":           # cette semaine-là aussi
                joues[:, h] = 0
        e1 = joues.sum(axis=1)                                       # les suivantes
        semaine = lambda j: sum((joues[:, h] for h, x in enumerate(          # noqa: E731
            self.a_venir[1:1 + joues.shape[1]]) if x == j), np.zeros(len(ids)))
        e_bb, e_3c = semaine("bboost"), semaine("3xc")
''')
    r('''        c[S] -= banc * e0 + POIDS_BANC * e1
''', '''        c[S] -= banc * e0 + POIDS_BANC * e1 + (1 - POIDS_BANC) * e_bb
''')
    r('''        c[Y] -= (1 - POIDS_BANC) * e1
        c[D] -= e1
''', '''        c[Y] -= (1 - POIDS_BANC) * (e1 - e_bb)
        c[D] -= e1 + e_3c
''')

    # 2. Prévisions jusqu'au bout de la fenêtre ; au-delà de l'horizon appris, comme la dernière semaine.
    if "horizon=np.full(n, float(g - vue.gw))" in src:          # essai 4 : dans `variables`
        r("horizon=np.full(n, float(g - vue.gw))", "horizon=np.full(n, float(min(g - vue.gw, HORIZON - 1)))")
    else:
        r('''        cles, X = variables(vue, gws)
        out = {i''', '''        cles, X = variables(vue, gws)
        if cles:                         # au-delà de l'horizon appris, comme la dernière semaine
            h = NOMS.index("horizon")
            X[:, h] = np.minimum(X[:, h], HORIZON - 1)
        out = {i''')

    # 3. Valeur de chaque joker à chaque journée, puis affectation.
    r('''    def __call__(self, vue, gws):
        if vue.gw not in self.deja:
            self.deja[vue.gw] = self._calculer(vue, gws)
        return self.deja[vue.gw]
''', '''    def __call__(self, vue, gws):
        _, toutes, E = self.longues(vue)
        k = [toutes.index(g) for g in gws]
        return dict(zip(vue.joueurs, E[:, k]))

    def longues(self, vue):
        """(joueurs, journées, points attendus) jusqu'au bout de la fenêtre de jokers."""
        if vue.gw not in self.deja:
            fin = max(vue.gw + HORIZON - 1, regles.FENETRES[regles.fenetre(vue.gw)][1])
            gws = [g for g in range(vue.gw, fin + 1) if g in vue.calendrier]
            p = self._calculer(vue, gws)
            self.deja[vue.gw] = (vue.joueurs, gws, np.array([p[i] for i in vue.joueurs]))
        return self.deja[vue.gw]

    def ideales(self, vue):
        """{journée: (meilleur capitaine, onze idéal, banc idéal en plus)}, équipe libre."""
        if vue.gw not in self.reves:
            ids, gws, E = self.longues(vue)
            prix = np.array([vue.prix[i] for i in ids], float)
            poste = np.array([vue.poste[i] for i in ids])
            club = np.array([vue.club[i] for i in ids])
            out = {}
            for h, g in enumerate(gws):
                a, b = (equipe_ideale(E[:, h], prix, poste, club, x) for x in (POIDS_BANC, 1.0))
                out[g] = (E[:, h].max(), a, b - a)
            self.reves[vue.gw] = out
        return self.reves[vue.gw]
''')
    r('''        self.deja = {}
''', '''        self.deja, self.reves = {}, {}
''')
    r('''class Previsions:
''', '''def equipe_ideale(e, prix, poste, club, banc, budget=float(regles.BUDGET)):
    """Points de la meilleure équipe libre d'une journée (borne lagrangienne, 2 ms).

    Onze et capitaine comptés pleins, remplaçants comptés `banc`."""
    mieux, bas, haut = np.inf, 0.0, 0.2
    for _ in range(9):
        lam = (bas + haut) / 2
        u = e - lam * prix
        o = np.lexsort((-u, club))
        c = club[o]
        ok = e <= 0
        ok[o[np.arange(len(o)) - np.searchsorted(c, c) < regles.MAX_PAR_CLUB]] = True
        valeur, cout, reste = e.max(), 0.0, []
        for p, q in regles.EFFECTIF.items():
            m = np.flatnonzero((poste == p) & ok)
            t = m[np.argsort(-u[m], kind="stable")[:q]]
            cout += prix[t].sum()
            v, mini = np.sort(e[t])[::-1], regles.MINIMUM_ONZE[p]
            valeur += v[:mini].sum()
            if p == regles.GARDIEN:
                valeur += banc * v[mini:].sum()
            else:
                reste.append(v[mini:])
        v = np.sort(np.concatenate(reste))[::-1]
        libres = 11 - sum(regles.MINIMUM_ONZE.values())
        valeur += v[:libres].sum() + banc * v[libres:].sum()
        mieux = min(mieux, valeur - lam * (cout - budget))
        bas, haut = (lam, haut) if cout > budget else (bas, lam)
    return mieux


class Previsions:
''')
    r('''def meilleur_onze(effectif, ep, poste):
''', '''# Un écart à l'équipe idéale prévu de loin fond : (pente, départ) par semaine d'avance, mesurés
# hors jeu en comparant deux prévisions du même écart, jamais des points marqués.
FONTE = ((1.0, 0.0), (0.84, 1.9), (0.70, 2.8), (0.62, 3.2), (0.50, 4.0))
ECART_MOYEN = 9.0                   # écart habituel entre l'équipe idéale et la nôtre
VRAI_ECART = 0.7                    # part d'un écart prévu qui se réalise en points
# Ce qu'un wildcard récupère des écarts des cinq semaines (régression sur le programme linéaire).
PART_WILDCARD, FIXE_WILDCARD = (0.46, 0.25, 0.21, 0.18, 0.13), 2.4
PREPARE = (0.0, 1.0, 0.85, 0.70, 0.60)     # banc idéal atteint, tant de semaines après un wildcard


def plan_par_valeur(ideales, onze, banc, depuis, disponibles):
    """{journée: joker} : l'affectation des jokers aux journées qui promet le plus de points.

    `ideales` : {journée: (capitaine, onze idéal, banc idéal)} ; `onze` et `banc` : la même
    chose pour l'effectif en place."""
    plan = {}
    f = regles.fenetre(depuis)
    gws = [g for g in ideales if g <= regles.FENETRES[f][1] and g > 1]
    jokers = [j for j in ("bboost", "3xc", "freehit") if (f, j) in disponibles]
    wild = (f, "wildcard") in disponibles
    if not gws:
        return plan
    V, trous = np.zeros((len(jokers), len(gws))), np.full(len(gws) + 5, ECART_MOYEN)
    for k, g in enumerate(gws):
        cap, ideal, plein = ideales[g]
        a, b = FONTE[min(g - depuis, 4)]
        trous[k] = a * (ideal - onze[g]) + b
        p = min(0.5, 0.1 + 0.1 * (g - depuis))          # le temps de préparer son banc
        v = {"3xc": cap, "bboost": p * plein + (1 - p) * banc[g], "freehit": VRAI_ECART * trous[k]}
        V[:, k] = [v[j] for j in jokers]
    mieux = -np.inf
    for w in (range(len(gws)) if wild else (None,)):
        U = V.copy()
        if w is not None:
            U[:, w] = -1e3                              # un seul joker par journée
            for h in range(1, min(5, len(gws) - w)):
                g = gws[w + h]
                if "bboost" in jokers:                  # le wildcard a préparé le banc
                    U[jokers.index("bboost"), w + h] = (
                        PREPARE[h] * ideales[g][2] + (1 - PREPARE[h]) * V[jokers.index("bboost"), w + h])
                if "freehit" in jokers:                 # et comblé une partie de l'écart
                    U[jokers.index("freehit"), w + h] *= 1 - PART_WILDCARD[h] / ACTUALISATION ** h
            fixe = VRAI_ECART * (FIXE_WILDCARD + np.dot(PART_WILDCARD, trous[w:w + 5]))
        l, c = linear_sum_assignment(-U)
        bon = U[l, c] > -1e2
        total = U[l, c][bon].sum() + (fixe if wild else 0)
        if total > mieux:
            mieux = total
            plan = {gws[k]: jokers[j] for j, k, ok in zip(l, c, bon) if ok}
            if wild:
                plan[gws[w]] = "wildcard"
    return plan


def meilleur_onze(effectif, ep, poste):
''')
    r("from scipy.optimize import Bounds, LinearConstraint, milp\n", "from scipy.optimize import Bounds, LinearConstraint, linear_sum_assignment, milp\n")
    r('''        plan = plan_jokers(vue.calendrier, vue.gw, etat.jokers)
''', '''        plan = self.planifier(vue, etat)
''')
    r('''    def points_attendus(self, vue, gws):
''', '''    def planifier(self, vue, etat):
        ids, gws, E = self.previsions.longues(vue)
        onze, banc = dict.fromkeys(gws, 0.0), dict.fromkeys(gws, 0.0)
        if etat.effectif:
            pos = {i: k for k, i in enumerate(ids)}
            for h, g in enumerate(gws):
                e = {i: E[pos[i], h] for i in etat.effectif}
                o = [e[i] for i in meilleur_onze(etat.effectif, e, vue.poste)]
                onze[g], banc[g] = sum(o) + max(o), sum(e.values()) - sum(o)
        return plan_par_valeur(self.previsions.ideales(vue), onze, banc, vue.gw, etat.jokers)

    def points_attendus(self, vue, gws):
''')
    return src


if __name__ == "__main__":
    entree, sortie = sys.argv[1:]
    texte = greffer(open(entree, encoding="utf-8").read())
    open(sortie, "x", encoding="utf-8").write(texte)
