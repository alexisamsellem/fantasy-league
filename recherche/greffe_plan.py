# -*- coding: utf-8 -*-
"""Greffe le plan de l'essai 21 (transferts futurs, jokers prévus) sur un autre essai.

    python3 recherche/greffe_plan.py recherche/champion.py data/recherche/essai.py

Marche tant que l'essai garde `decider`, `choisir`, `candidats` et `ranger` du champion de départ,
ou ceux de `greffe_jokers.py` (dates par valeur prévue) : le plan suit alors ces dates. Sinon, le
morceau introuvable s'affiche et rien n'est écrit. Depuis le champion 12, le résultat est l'essai 21
au nom d'une fonction près (`planifier`)."""

import sys

REGLAGES = '''SEUIL = 1.0                         # points demandés en plus à tout transfert gratuit
VALEUR_FINALE = 1.0                 # points d'un transfert encore en réserve au bout du plan
ECART_PLAN = 2e-3                   # précision du plan, en part de l'objectif
DOMINE = 2                          # joueurs meilleurs et moins chers qui font oublier un candidat
VOISINS = 15                        # joueurs gardés en plus de ceux du plan en fractions
'''

PLAN = '''    def utiles(self, vue, etat, ep):
        """Les candidats, sans ceux que plusieurs joueurs moins chers battent chaque semaine."""
        ids = self.candidats(vue, ep, etat)
        E = np.array([ep[i] for i in ids])
        prix = np.array([vue.prix[i] for i in ids])
        poste = np.array([vue.poste[i] for i in ids])
        mieux = [((poste == poste[k]) & (prix <= prix[k]) & (E >= E[k] - 1e-9).all(1)).sum() - 1
                 for k in range(len(ids))]
        return [i for i, m in zip(ids, mieux) if i in etat.effectif or m < DOMINE]

    def plan_transferts(self, vue, etat, ep, joker):
        """(effectif, onze) : la semaine en cours en joueurs entiers, les suivantes en
        fractions de joueur, avec leurs transferts, leur onze et leur capitaine."""
        ids = self.utiles(vue, etat, ep)
        # D'abord tout en fractions : très rapide, et dit quels joueurs comptent.
        r, S = self.resoudre(vue, etat, ep, joker, ids, False)
        sur = (np.max([r.x[s] for s in S], axis=0) > 1e-6) | np.array([i in etat.effectif for i in ids])
        cout = np.where(sur, -1.0, np.min([r.lower.marginals[s] for s in S], axis=0))
        garde = np.sort(np.argsort(cout, kind="stable")[:sur.sum() + VOISINS])
        ids = [ids[k] for k in garde]
        r, S = self.resoudre(vue, etat, ep, joker, ids, True)
        choix = [ids[k] for k in range(len(ids)) if r.x[S[0][k]] > 0.5]
        return choix, meilleur_onze(choix, {i: ep[i][0] for i in choix}, vue.poste)

    def resoudre(self, vue, etat, ep, joker, ids, entiers):
        n, T = len(ids), len(next(iter(ep.values())))
        E = np.array([ep[i] for i in ids])
        possede = np.array([i in etat.effectif for i in ids], float)
        valeur = np.array([regles.prix_vente(etat.effectif[i], vue.prix[i])
                           if i in etat.effectif else vue.prix[i] for i in ids], float)
        poste = np.array([vue.poste[i] for i in ids])
        club = np.array([vue.club[i] for i in ids])
        A, bas, haut, c, entier, borne = [], [], [], [], [], []
        taille = [0, 0]                                   # variables, contraintes

        def variable(cout, ent=0, maxi=1.0):
            k = taille[0]
            taille[0] += len(cout)
            c.append(np.asarray(cout, float))
            entier.append(np.full(len(cout), ent))
            borne.append(np.full(len(cout), float(maxi)))
            return np.arange(k, taille[0])

        def contrainte(termes, lo, hi, m=1):
            """m lignes ; termes : (colonnes, ligne de chacune, coefficients)."""
            for cols, lig, val in termes:
                A.append((cols, np.zeros(len(cols), int) + lig + taille[1],
                          np.zeros(len(cols)) + val))
            bas.append(np.zeros(m) + lo)
            haut.append(np.zeros(m) + hi)
            taille[1] += m
        N, postes, clubs = np.arange(n), list(regles.EFFECTIF), np.unique(club)
        lp = np.array([postes.index(p) for p in poste])
        lc = np.searchsorted(clubs, club)
        banque = etat.banque + (valeur * possede).sum()
        avant = stock = None
        effectifs = []
        for t in range(T):
            a = ACTUALISATION ** t
            e = E[:, t] * a
            prevu = joker if t == 0 else self.prevus.get(self.gws[t])
            if t and prevu == "freehit":            # une autre équipe jouera
                e = 0 * e
            banc = 1.0 if prevu == "bboost" else POIDS_BANC
            # À effectif entier, le meilleur onze sort entier : seul l'effectif du jour l'impose.
            S = variable(1e-7 * N - banc * e, ent=int(t == 0))
            X = variable(-(1 - banc) * e)
            contrainte([(X, N, 1), (S, N, -1)], -1, 0, n)
            # Le brassard : nos joueurs et les mieux prévus de la semaine suffisent.
            tete = np.flatnonzero((possede > 0) | (np.argsort(np.argsort(-e)) < 12))
            C = variable(-e[tete] * (2 if prevu == "3xc" else 1))
            contrainte([(C, np.arange(len(tete)), 1), (X[tete], np.arange(len(tete)), -1)],
                       -1, 0, len(tete))
            q = [regles.EFFECTIF[p] for p in postes]
            contrainte([(S, lp, 1)], q, q, 4)
            contrainte([(X, lp, 1)], [regles.MINIMUM_ONZE[p] for p in postes],
                       [regles.MAXIMUM_ONZE[p] for p in postes], 4)
            contrainte([(S, lc, 1)], 0, regles.MAX_PAR_CLUB, len(clubs))
            contrainte([(X, 0, 1)], 11, 11)
            contrainte([(C, 0, 1)], 1, 1)
            contrainte([(S, 0, valeur)], 0, banque)
            if t == 0 and (not etat.effectif or joker == "wildcard"):
                # Un wildcard garde les transferts en réserve ; la première équipe en laisse un.
                stock = variable([0.0], maxi=regles.MAX_TRANSFERTS)
                v = etat.libres if etat.effectif else 1
                contrainte([(stock, 0, 1)], v, v)
            elif t and prevu in ("wildcard", "freehit"):    # transferts en réserve inchangés
                if prevu == "freehit":
                    contrainte([(S, N, 1), (avant, N, -1)], 0, 0, n)
                if t == T - 1 and vue.gw + t < 38:
                    suivant = variable([-VALEUR_FINALE * a], maxi=regles.MAX_TRANSFERTS)
                    contrainte([(suivant, 0, 1), (stock, 0, -1)], -np.inf, 0)
            else:
                payants = variable([regles.COUT_TRANSFERT * a], maxi=MAX_PAYANTS)
                gratuits = variable([SEUIL * a], maxi=regles.MAX_TRANSFERTS)
                if t == 0:
                    achats = [(S, 0, 1 - possede), (payants, 0, -1), (gratuits, 0, -1)]
                    contrainte(achats, -np.inf, 0)
                    contrainte([(gratuits, 0, 1)], 0, etat.libres)
                    reste, libres = [], etat.libres
                else:
                    achat = variable(np.zeros(n))
                    contrainte([(S, N, 1), (avant, N, -1), (achat, N, -1)], -np.inf, 0, n)
                    contrainte([(achat, 0, 1), (payants, 0, -1), (gratuits, 0, -1)], -np.inf, 0)
                    contrainte([(gratuits, 0, 1), (stock, 0, -1)], -np.inf, 0)
                    reste, libres = [(stock, 0, -1)], 0
                fin = t == T - 1 and vue.gw + t < 38
                suivant = variable([-VALEUR_FINALE * a if fin else 0.0], maxi=regles.MAX_TRANSFERTS)
                contrainte([(suivant, 0, 1), (gratuits, 0, 1)] + reste, -np.inf, libres + 1)
                stock = suivant
            effectifs.append(S)
            avant = S
        cols, lig, val = (np.concatenate(z) for z in zip(*A))
        M = coo_array((val, (lig, cols)), shape=(taille[1], taille[0])).tocsr()
        c, bas, haut, borne = (np.concatenate(z) for z in (c, bas, haut, borne))
        if entiers:
            r = milp(c, constraints=LinearConstraint(M, bas, haut), integrality=np.concatenate(entier),
                     bounds=Bounds(0, borne), options={"mip_rel_gap": ECART_PLAN, "time_limit": 20})
        else:
            egal, h, b = bas == haut, np.isfinite(haut), np.isfinite(bas)
            h, b = h & ~egal, b & ~egal
            r = linprog(c, A_ub=vstack([M[h], -M[b]]), b_ub=np.concatenate([haut[h], -bas[b]]),
                        A_eq=M[egal], b_eq=haut[egal], bounds=np.column_stack([0 * borne, borne]), method="highs")
        if r.x is None:
            raise RuntimeError(f"{vue.saison} GW{vue.gw} : aucun plan trouvé ({r.message})")
        return r, effectifs

'''


def greffer(src):
    def r(a, b):
        nonlocal src
        if src.count(a) != 1:
            raise SystemExit(f"À greffer à la main, trouvé {src.count(a)} fois :\n{a}")
        src = src.replace(a, b)
    r("MAX_PAYANTS = 2\n", "MAX_PAYANTS = 2\n" + REGLAGES)
    r(" milp\n", " linprog, milp\n")
    r("import coo_array\n", "import coo_array, vstack\n")
    r("    @staticmethod\n    def ranger(", PLAN + "    @staticmethod\n    def ranger(")
    jokers_dates = "        self.a_venir = [plan.get(g) for g in gws]"
    if jokers_dates in src:                  # essai déjà greffé par greffe_jokers.py
        r(jokers_dates, "        self.prevus, self.gws = plan, gws\n" + jokers_dates)
    else:
        r("        joker = plan_jokers(vue.calendrier, vue.gw, etat.jokers).get(vue.gw)\n",
          "        self.prevus, self.gws = plan_jokers(vue.calendrier, vue.gw, etat.jokers), gws\n"
          "        joker = self.prevus.get(vue.gw)\n")
    r("        effectif, onze = self.choisir(vue, etat, ep, joker)\n",
      "        # Une seule journée devant soi (free hit, J38) : rien à planifier.\n"
      "        choisir = self.plan_transferts if len(next(iter(ep.values()))) > 1 else self.choisir\n"
      "        effectif, onze = choisir(vue, etat, ep, joker)\n")
    return src


if __name__ == "__main__":
    texte = greffer(open(sys.argv[1], encoding="utf-8").read())
    compile(texte, sys.argv[2], "exec")
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write(texte)
