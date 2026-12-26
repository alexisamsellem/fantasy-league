# -*- coding: utf-8 -*-
"""LE fichier modifiable. Au départ, exactement le système en service.

Tout peut changer ici : variables, cible, modèle, transferts, capitaine, banc, jokers.
Une seule obligation, la classe `Politique(variation=v)` avec `commencer(saison)` et
`decider(vue, etat) -> Decision`. Mode d'emploi : recherche/rapports/banc-essai.md.

  1. RÉGLAGES      les nombres
  2. PRÉVISIONS    vue -> points attendus par joueur et par journée
  3. DÉCISIONS     points attendus -> transferts, onze, capitaine, banc, joker"""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_array
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from recherche import dates, guichet
from simulateur import regles
from simulateur.partie import Decision

# =============================================================== 1. RÉGLAGES ====

HORIZON = 5                         # journées regardées à chaque décision
BLESSES = True                      # la règle des mails : prévision × présence annoncée
# La saison jouée en est toujours retirée. 2025-26 est permise, mais absente du service.
SAISONS_ENTRAINEMENT = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25")
MATCHS_PRIOR = 15.0                 # poids de la saison passée dans la force d'un club
MEMOIRES = (0.55, 0.80, 0.94)       # oubli rapide, moyen, lent

ACTUALISATION = 0.85                # valeur d'une journée plus lointaine
POIDS_BANC = 0.08                   # part des points du banc qui finit par compter
VALEUR_TRANSFERT = 1.0              # points que vaut un transfert gardé
MAX_PAYANTS = 2
VALEURS = (0.0,) * 5            # valeur du 1er, 2e... 5e transfert en réserve
SEUIL = 1.0                          # en plus, pour tout transfert gratuit
FIN = 0                              # la valeur tombe vers zéro sur les FIN dernières journées
COUT_PAYANT = 5.0
POIDS_GARDIEN = 0.08
PAR_SEMAINE = False
PLAN = False                         # planifier aussi les transferts des semaines suivantes
PLAN_ECART = 2e-3
DOMINE = 2
XENT = 0
PLACES = None                        # poids du gardien remplaçant, du 1er, 2e et 3e du banc
SEUIL_PAYANT = 0.0
VALEUR_FINALE = 1.0
MAX_TRANSFERTS = regles.MAX_TRANSFERTS + 2

# ============================================================= 2. PRÉVISIONS ====

BASES = ("minutes", "points", "titulaire", "menace", "creation", "bps", "bonus", "xg", "xa")
NOMS = (["poste", "prix", "hausse", "journee", "horizon", "domicile", "force_att",
         "force_def", "adv_att", "adv_def", "dernier_minutes", "avant_dernier_minutes",
         "matchs_vus", "prec_minutes", "prec_points90", "prec_xg90", "prec_xa90",
         "prec_bonus90", "rang_prix"]
        + [f"{b}_{m}" for m in MEMOIRES for b in ("minutes", "points", "titulaire")]
        + [f"{b}90" for b in BASES if b not in ("minutes", "titulaire")]
        + ["part", "part_achats", "elan", "ventes_relatives", "rang_part"])


def forces(vue):
    """{club: (attaque, défense)} : saison passée et scores déjà connus."""
    prec = vue.clubs_precedents
    mp = np.mean([b[0] / b[2] for b in prec.values()]) if prec else 1.4
    mc = np.mean([b[1] / b[2] for b in prec.values()]) if prec else 1.4
    out = {}
    buts = [m.buts_dom + m.buts_ext for m in vue.resultats]
    moy = sum(buts) / (2 * len(buts)) if sum(buts) else 1.4
    cumul = {c: [0, 0, 0] for c in vue.clubs}
    for m in vue.resultats:
        for c, p, k in ((m.domicile, m.buts_dom, m.buts_ext),
                        (m.exterieur, m.buts_ext, m.buts_dom)):
            t = cumul[c]
            t[0], t[1], t[2] = t[0] + p, t[1] + k, t[2] + 1
    for c, (p, k, n) in cumul.items():
        b = prec.get(c)
        a0, d0 = (b[0] / b[2] / mp, b[1] / b[2] / mc) if b else (0.82, 1.18)   # promu
        out[c] = ((p / moy + MATCHS_PRIOR * a0) / (n + MATCHS_PRIOR),
                  (k / moy + MATCHS_PRIOR * d0) / (n + MATCHS_PRIOR))
    return out


def rang(valeurs, groupes):
    """Rang (0 = le plus haut) dans son groupe."""
    r = np.zeros(len(valeurs))
    for g in np.unique(groupes):
        k = np.flatnonzero(groupes == g)
        r[k[np.argsort(-valeurs[k], kind="stable")]] = np.arange(len(k))
    return r


def variables(vue, gws):
    """([(joueur, journée)], X). Les clubs au repos n'ont pas de ligne."""
    ids = vue.joueurs
    n, pos = len(ids), {i: k for k, i in enumerate(ids)}
    passees = sorted(vue.passe)
    M = np.full((len(passees), n, len(BASES) + 1), np.nan)
    premier_prix = np.array([vue.prix[i] for i in ids], float)
    vus = np.zeros(n, bool)
    for t, g in enumerate(passees):
        for i, l in vue.passe[g].items():
            k = pos[i]
            M[t, k] = [l[b] for b in BASES] + [l["matchs"]]
            if not l["a_xg"]:
                M[t, k, 7:9] = np.nan
            if not vus[k]:
                vus[k], premier_prix[k] = True, l["prix"]

    # --- le joueur ---
    cols = {}
    prix = np.array([vue.prix[i] for i in ids], float)
    poste = np.array([vue.poste[i] for i in ids])
    club = np.array([vue.club[i] for i in ids])
    cols["poste"], cols["prix"], cols["hausse"] = poste, prix, prix - premier_prix
    cols["journee"] = np.full(n, vue.gw)
    cols["rang_prix"] = rang(prix, club * 10 + poste)

    # --- ses matchs de la saison ---
    matchs = np.nan_to_num(M[:, :, -1])
    cols["matchs_vus"] = matchs.sum(0)
    oubli = lambda m: (m ** np.arange(len(passees) - 1, -1, -1)[:, None]      # noqa: E731
                       if passees else np.zeros((0, 1)))
    for m in MEMOIRES:
        w = oubli(m)
        den = (w * matchs).sum(0)
        for b in ("minutes", "points", "titulaire"):
            num = (w * np.nan_to_num(M[:, :, BASES.index(b)])).sum(0)
            cols[f"{b}_{m}"] = np.divide(num, den, out=np.full(n, np.nan), where=den > 0)
    w = oubli(MEMOIRES[-1])
    mn = (w * np.nan_to_num(M[:, :, 0])).sum(0)
    for b in BASES:
        if b in ("minutes", "titulaire"):
            continue
        v = M[:, :, BASES.index(b)]
        connu = ~np.isnan(v).all(0) if passees else np.zeros(n, bool)
        # Ramené vers zéro sous 90 minutes : un but en 5 minutes n'est pas 18 par match.
        cols[f"{b}90"] = np.where(connu, 90 * (w * np.nan_to_num(v)).sum(0) / (mn + 90), np.nan)
    for nom, r in (("dernier_minutes", 1), ("avant_dernier_minutes", 2)):
        cols[nom] = M[-r, :, 0] if len(passees) >= r else np.full(n, np.nan)

    # --- sa saison précédente ---
    prec = [vue.saison_precedente.get(i) for i in ids]
    cols["prec_minutes"] = np.array([p["minutes"] if p else np.nan for p in prec])
    for cle in ("points", "xg", "xa", "bonus"):
        cols[f"prec_{cle}90"] = np.array(
            [90 * p[cle] / (p["minutes"] + 90) if p else np.nan for p in prec])

    # --- la foule ---
    sel = np.array([vue.selection[i] for i in ids], float)
    managers = sel.sum() / 15 or 1.0
    achats = np.array([vue.achats.get(i, 0) for i in ids], float)
    ventes = np.array([vue.ventes.get(i, 0) for i in ids], float)
    total = achats.sum()
    cols["part"] = sel / managers
    cols["part_achats"] = achats / total if total else np.full(n, np.nan)
    cols["elan"] = (achats - ventes) / total if total else np.full(n, np.nan)
    cols["ventes_relatives"] = np.where(total > 0, ventes / (sel + ventes + managers * 1e-3), np.nan)
    cols["rang_part"] = rang(sel, club * 10 + poste)

    # --- l'adversaire, journée par journée ---
    f = forces(vue)
    cles, blocs = [], []
    for h, g in enumerate(gws):
        adv = {c: [] for c in vue.clubs}
        for d, e in vue.calendrier.get(g, ()):
            adv[d].append((e, 1.0))
            adv[e].append((d, 0.0))
        joue = np.array([bool(adv[c]) for c in club], bool)
        if not joue.any():
            continue
        v = dict(cols)
        v["horizon"] = np.full(n, h)
        v["domicile"] = np.array([np.mean([x[1] for x in adv[c]]) if adv[c] else 0 for c in club])
        v["force_att"] = np.array([f[c][0] for c in club])
        v["force_def"] = np.array([f[c][1] for c in club])
        for nom, k in (("adv_att", 0), ("adv_def", 1)):
            v[nom] = np.array([np.mean([f[x[0]][k] for x in adv[c]]) if adv[c] else 0 for c in club])
        X = np.column_stack([v[c] for c in NOMS]).astype(np.float32)
        blocs.append(X[joue])
        cles += [(ids[k], g) for k in np.flatnonzero(joue)]
    return cles, (np.concatenate(blocs) if blocs else np.zeros((0, len(NOMS)), np.float32))


def exemples(nom_saison):
    """(X, y) d'une saison d'entraînement. La cible : points réels par match."""
    saison = guichet.charger(nom_saison)
    Xs, ys = [], []
    for gw in saison.gws:
        gws = [g for g in range(gw, gw + HORIZON) if g in saison.lignes]
        cles, X = variables(saison.vue(gw), gws)
        l = [saison.lignes[g].get(i) for i, g in cles]
        Xs.append(X[np.array([x is not None for x in l])])
        ys.append([x["points"] / x["matchs"] for x in l if x])
    return np.concatenate(Xs), np.concatenate(ys)


def modeles():
    """Leur moyenne fait la prévision : les erreurs se compensent en partie."""
    return [make_pipeline(SimpleImputer(keep_empty_features=True), StandardScaler(), Ridge(100.0)),
            HistGradientBoostingRegressor(
                max_iter=250, learning_rate=0.05, max_leaf_nodes=24, min_samples_leaf=300,
                l2_regularization=10.0, max_features=0.5, random_state=0)]


class Previsions:
    """{joueur: [points attendus par journée]}, calculé une fois pour toutes les parties."""

    def __init__(self, saison):
        noms = [s for s in SAISONS_ENTRAINEMENT if s != saison.nom]
        paires = guichet.par_saison(exemples, noms)
        X, y = (np.concatenate(z) for z in zip(*paires))
        # Colonnes contiguës : en float32, l'ordre des additions change les coefficients.
        X = np.asfortranarray(X)
        self.modeles = [m.fit(X, y) for m in modeles()]
        self.deja = {}

    def __call__(self, vue, gws):
        if vue.gw not in self.deja:
            self.deja[vue.gw] = self._calculer(vue, gws)
        return self.deja[vue.gw]

    def _calculer(self, vue, gws):
        cles, X = variables(vue, gws)
        out = {i: np.zeros(len(gws)) for i in vue.joueurs}
        if cles:
            place = {g: k for k, g in enumerate(gws)}
            X = np.asfortranarray(X)
            p = np.mean([m.predict(X) for m in self.modeles], axis=0)
            for (i, g), x in zip(cles, p):
                out[i][place[g]] = x * vue.nombre_matchs(i, g)
        # Saison sans relevés : personne n'est signalé, comme dans le simulateur.
        if BLESSES and vue.saison in dates.SAISONS:
            present = dates.presence(vue.saison, vue.gw, gws)
            out = {i: v * np.array(present[i], float) for i, v in out.items()}
        return out


# Gardé d'une partie à l'autre, pour CET objet saison seulement.
_garde = {"saison": None, "previsions": None}


def previsions(saison):
    if _garde["saison"] is not saison:
        _garde.update(saison=saison, previsions=Previsions(saison))
    return _garde["previsions"]


# ============================================================== 3. DÉCISIONS ====

def plan_jokers(calendrier, depuis, disponibles):
    """{journée: joker}, d'après le calendrier connu et les jokers qui restent.

    Banc renforcé et triple capitaine aux plus grosses journées doubles, free hit à la
    plus grosse journée blanche, wildcard juste avant le banc renforcé."""
    def doubles(g):
        clubs = [c for m in calendrier[g] for c in m]
        return len(clubs) - len(set(clubs))

    def blancs(g):
        return 20 - len({c for m in calendrier[g] for c in m})
    plan = {}
    for f, (debut, fin) in enumerate(regles.FENETRES):
        gws = [g for g in range(max(2, debut, depuis), fin + 1) if g in calendrier]
        reste = [j for j in ("wildcard", "bboost", "3xc", "freehit")
                 if (f, j) in disponibles][:len(gws)]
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


def meilleur_onze(effectif, ep, poste):
    tri = {p: sorted((i for i in effectif if poste[i] == p),
                     key=lambda i: (-ep[i], i)) for p in regles.EFFECTIF}
    onze = [i for p, q in regles.MINIMUM_ONZE.items() for i in tri[p][:q]]
    reste = sorted((i for p in (2, 3, 4) for i in tri[p] if i not in onze),
                   key=lambda i: (-ep[i], i))
    return onze + reste[:11 - len(onze)]


class Politique:
    nom = "essai"

    def __init__(self, variation=0):
        self.variation = variation

    def commencer(self, saison):
        self.previsions = previsions(saison)

    def decider(self, vue, etat):
        gws = [g for g in range(vue.gw, vue.gw + HORIZON) if g in vue.calendrier]
        ep = self.points_attendus(vue, gws)
        # Refait chaque semaine, comme dans les mails : le calendrier peut changer.
        joker = plan_jokers(vue.calendrier, vue.gw, etat.jokers).get(vue.gw)
        if joker == "freehit":                     # l'équipe ne sert qu'une journée
            ep = {i: v[:1] for i, v in ep.items()}
        effectif, onze = self.choisir(vue, etat, ep, joker)
        return self.ranger(vue, etat, effectif, onze, ep, joker)

    def points_attendus(self, vue, gws):
        ep = self.previsions(vue, gws)
        ep = {i: np.asarray(ep.get(i, np.zeros(len(gws))), float) for i in vue.joueurs}
        if self.variation:               # ±5 % : même saison, autre chemin. À GARDER.
            r = np.random.default_rng([self.variation, vue.gw])
            ep = {i: v * (1 + 0.05 * r.standard_normal(len(v))) for i, v in ep.items()}
        return ep

    @staticmethod
    def candidats(vue, ep, etat):
        """Assez de joueurs pour ne rien rater, assez peu pour aller vite."""
        garde = set(etat.effectif)
        total = {i: ep[i].sum() for i in vue.joueurs}
        for poste in regles.EFFECTIF:
            ids = [i for i in vue.joueurs if vue.poste[i] == poste]
            for cle, k in ((lambda i: -ep[i][0], 14), (lambda i: -total[i], 18),
                           (lambda i: -total[i] / vue.prix[i], 12),
                           (lambda i: (vue.prix[i], -total[i]), 6)):
                garde |= set(sorted(ids, key=lambda i: (cle(i), i))[:k])
        return sorted(garde)

    def cout_transferts(self, vue, etat, T):
        """Prix, en points, du 1er, 2e, 3e... transfert de la semaine."""
        reste = max(0.0, min(1.0, (38 - vue.gw) / FIN)) if FIN else 1.0
        V = np.concatenate([[0], np.cumsum(VALEURS)]) * reste        # V[m] : m gardés
        out, l = [], etat.libres
        for k in range(1, l + 1):
            avant, apres = min(5, l - k + 2), min(5, l - k + 1)
            out.append(V[avant] - V[apres] + SEUIL)
        return out + [COUT_PAYANT] * MAX_PAYANTS

    def utiles(self, vue, etat, ep):
        """Les candidats, sans ceux que plusieurs joueurs moins chers battent chaque semaine."""
        ids = self.candidats(vue, ep, etat)
        E = np.array([ep[i] for i in ids]); prix = np.array([vue.prix[i] for i in ids])
        poste = np.array([vue.poste[i] for i in ids])
        out = []
        for k, i in enumerate(ids):
            mieux = (poste == poste[k]) & (prix <= prix[k]) & (E >= E[k] - 1e-9).all(1)
            if i in etat.effectif or mieux.sum() - 1 < DOMINE:
                out.append(i)
        return out

    def planifier(self, vue, etat, ep, joker):
        """Semaine en cours en entiers, semaines suivantes en fractions, transferts compris."""
        ids = self.utiles(vue, etat, ep)
        n, T = len(ids), len(next(iter(ep.values())))
        E = np.array([ep[i] for i in ids])
        possede = np.array([i in etat.effectif for i in ids], float)
        valeur = np.array([regles.prix_vente(etat.effectif[i], vue.prix[i])
                           if i in etat.effectif else vue.prix[i] for i in ids], float)
        poste = np.array([vue.poste[i] for i in ids])
        club = np.array([vue.club[i] for i in ids])
        gratuit = not etat.effectif or joker == "wildcard"
        A, bas, haut, dep = [], [], [], [0]
        c, entier, borne = [], [], []
        def variable(cout, ent, mx=1.0):
            k = dep[0]
            dep[0] += len(cout)
            c.append(np.asarray(cout, float)); entier.append(np.full(len(cout), ent)); borne.append(np.full(len(cout), float(mx)))
            return np.arange(k, dep[0])
        nl = [0]
        def bloc(termes, lo, hi, m):
            """m lignes ; termes : (colonnes, lignes, valeurs)."""
            for cols, lig, val in termes:
                A.append((np.asarray(cols), np.asarray(lig) + nl[0], np.broadcast_to(np.asarray(val, float), np.shape(cols))))
            bas.append(np.broadcast_to(np.asarray(lo, float), m)); haut.append(np.broadcast_to(np.asarray(hi, float), m))
            nl[0] += m
        N, un = np.arange(n), np.ones(n)
        postes, clubs = list(regles.EFFECTIF), np.unique(club)
        lp = np.array([postes.index(q) for q in poste]); lc = np.searchsorted(clubs, club)
        banque = etat.banque + (valeur * possede).sum()
        avant, stock = None, None
        for t in range(T):
            ent = 1 if t == 0 else 0
            e = E[:, t] * ACTUALISATION ** t
            par_place = PLACES and not (joker == "bboost" and t == 0)
            if par_place:
                banc = np.where(poste == regles.GARDIEN, PLACES[0], PLACES[3])
            else:
                banc = 1.0 if joker == "bboost" and t == 0 else POIDS_BANC
            S = variable(-banc * e + 1e-7 * N, ent)
            # À effectif entier, le meilleur onze sort entier tout seul : rien d'autre à imposer.
            X = variable(-(1 - banc) * e, ent * XENT)
            C = variable(-e * (2 if joker == "3xc" and t == 0 else 1), ent * XENT)
            if par_place:                       # un premier et un deuxième remplaçant de champ
                champ = np.flatnonzero(poste != regles.GARDIEN)
                R1 = variable(-(PLACES[1] - PLACES[3]) * e[champ], ent * XENT)
                R2 = variable(-(PLACES[2] - PLACES[3]) * e[champ], ent * XENT)
                bloc([(X, N, 1), (S, N, -1), (R1, champ, 1), (R2, champ, 1)], -1, 0, n)
                bloc([(R1, 0 * champ, 1)], 0, 1, 1)
                bloc([(R2, 0 * champ, 1)], 0, 1, 1)
            else:
                bloc([(X, N, 1), (S, N, -1)], -1, 0, n)
            bloc([(C, N, 1), (X, N, -1)], -1, 0, n)
            q = np.array(list(regles.EFFECTIF.values()), float)
            bloc([(S, lp, 1)], q, q, 4)
            bloc([(X, lp, 1)], list(regles.MINIMUM_ONZE.values()), list(regles.MAXIMUM_ONZE.values()), 4)
            bloc([(S, lc, 1)], 0, regles.MAX_PAR_CLUB, len(clubs))
            bloc([(X, 0 * N, 1)], 11, 11, 1)
            bloc([(C, 0 * N, 1)], 1, 1, 1)
            bloc([(S, 0 * N, valeur)], 0, banque, 1)
            if t == 0:
                S0, X0 = S, X
                if gratuit:
                    # libres gardés par un wildcard ; un seul après la première équipe
                    stock = variable([0.0], 0, 5)
                    v = etat.libres if etat.effectif else 1
                    bloc([(stock, [0], 1)], v, v, 1)
                else:
                    n1 = [(S, 0 * N, 1 - possede)]
                    P = variable([regles.COUT_TRANSFERT + SEUIL_PAYANT], XENT, MAX_PAYANTS)
                    G = variable([SEUIL], 0, 5)                     # gratuits utilisés
                    bloc(n1 + [(P, [0], -1), (G, [0], -1)], -np.inf, 0, 1)
                    bloc([(G, [0], 1)], 0, etat.libres, 1)
                    stock = variable([0.0], 0, 5)
                    bloc([(stock, [0], 1), (G, [0], 1)], -np.inf, etat.libres + 1, 1)
            else:
                Bt = variable(np.zeros(n), 0)
                bloc([(S, N, 1), (avant, N, -1), (Bt, N, -1)], -np.inf, 0, n)
                P = variable([(regles.COUT_TRANSFERT + SEUIL_PAYANT) * ACTUALISATION ** t], 0, MAX_PAYANTS)
                G = variable([SEUIL * ACTUALISATION ** t], 0, 5)
                bloc([(Bt, 0 * N, 1), (P, [0], -1), (G, [0], -1)], -np.inf, 0, 1)
                bloc([(G, [0], 1), (stock, [0], -1)], -np.inf, 0, 1)
                suivant = variable([-VALEUR_FINALE * ACTUALISATION ** t if t == T - 1 and vue.gw + t < 38 else 0.0], 0, 5)
                bloc([(suivant, [0], 1), (stock, [0], -1), (G, [0], 1)], -np.inf, 1, 1)
                stock = suivant
            avant = S
        M = coo_array((np.concatenate([v for _, _, v in A]),
                       (np.concatenate([l for _, l, _ in A]), np.concatenate([k for k, _, _ in A]))),
                      shape=(nl[0], dep[0])).tocsr()
        r = milp(np.concatenate(c), constraints=LinearConstraint(M, np.concatenate(bas), np.concatenate(haut)),
                 integrality=np.concatenate(entier), bounds=Bounds(0, np.concatenate(borne)),
                 options={"mip_rel_gap": PLAN_ECART, "time_limit": 20})
        if r.x is None:
            raise RuntimeError(f"{vue.saison} GW{vue.gw} : {r.message}")
        effectif = [ids[k] for k in range(n) if r.x[S0[k]] > 0.5]
        return effectif, meilleur_onze(effectif, {i: ep[i][0] for i in effectif}, vue.poste)

    def choisir(self, vue, etat, ep, joker):
        if PLAN and joker != "freehit" and len(next(iter(ep.values()))) > 1:
            return self.planifier(vue, etat, ep, joker)
        ids = self.candidats(vue, ep, etat)
        n, T = len(ids), len(next(iter(ep.values())))
        E = np.array([ep[i] for i in ids])
        possede = np.array([i in etat.effectif for i in ids], float)
        valeur = np.array([regles.prix_vente(etat.effectif[i], vue.prix[i])
                           if i in etat.effectif else vue.prix[i] for i in ids], float)
        poste = np.array([vue.poste[i] for i in ids])
        club = np.array([vue.club[i] for i in ids])
        gratuit = not etat.effectif or joker in ("wildcard", "freehit")
        poids = ACTUALISATION ** np.arange(T)
        # Un onze par bloc de semaines : [jour], [toutes les suivantes] ou semaine par semaine.
        if T == 1:
            blocs = [[0]]
        elif PAR_SEMAINE:
            blocs = [[t] for t in range(T)]
        else:
            blocs = [[0], list(range(1, T))]
        c, L, bas, haut, entier, borne = [], [], [], [], [], []
        def variable(cout, ent=1, mx=1.0):
            k = len(c)
            cout = np.atleast_1d(np.asarray(cout, float))
            c.extend(cout); entier.extend([ent] * len(cout)); borne.extend([mx] * len(cout))
            return np.arange(k, k + len(cout))
        def contrainte(cols, vals, lo, hi):
            L.append((np.asarray(cols), np.asarray(vals, float))); bas.append(lo); haut.append(hi)
        un = np.ones(n)
        pb = np.array([POIDS_GARDIEN if q == 1 else POIDS_BANC for q in poste])
        S = variable(1e-7 * np.arange(n))
        for q, m in regles.EFFECTIF.items():
            contrainte(S[poste == q], un[poste == q], m, m)
        for k in np.unique(club):
            contrainte(S[club == k], un[club == k], 0, regles.MAX_PAR_CLUB)
        banque = etat.banque + (valeur * possede).sum()
        contrainte(S, valeur, 0, banque)
        SS = [S]
        for b, sem in enumerate(blocs):
            e = (E[:, sem] * poids[sem]).sum(1)
            banc = np.full(n, 1.0) if joker == "bboost" and b == 0 else pb
            for k in range(n):
                c[S[k]] -= banc[k] * e[k]
            X = variable(-(1 - banc) * e, ent=1 if b == 0 or not PAR_SEMAINE else 0)
            C = variable(-e * (2 if joker == "3xc" and b == 0 else 1), ent=1 if b == 0 or not PAR_SEMAINE else 0)
            for k in range(n):
                contrainte([X[k], S[k]], [1, -1], -1, 0)
                contrainte([C[k], X[k]], [1, -1], -1, 0)
            for q in regles.EFFECTIF:
                contrainte(X[poste == q], un[poste == q], regles.MINIMUM_ONZE[q], regles.MAXIMUM_ONZE[q])
            contrainte(X, un, 11, 11); contrainte(C, un, 1, 1)
            if b == 0:
                X0 = X
        if not gratuit:
            couts = self.cout_transferts(vue, etat, T)
            U = variable(couts, 0)
            contrainte(np.append(S, U), np.append(1 - possede, -np.ones(len(U))), -np.inf, 0)
            contrainte(S, 1 - possede, 0, len(U))
        lignes = np.concatenate([np.full(len(cols), r) for r, (cols, _) in enumerate(L)])
        A = coo_array((np.concatenate([v for _, v in L]), (lignes, np.concatenate([k for k, _ in L]))),
                      shape=(len(L), len(c))).tocsr()
        r = milp(np.array(c), constraints=LinearConstraint(A, bas, haut), integrality=np.array(entier),
                 bounds=Bounds(0, np.array(borne)), options={"mip_rel_gap": 1e-4, "time_limit": 20})
        if r.x is None:
            raise RuntimeError(f"{vue.saison} GW{vue.gw} : {r.message}")
        x = r.x > 0.5
        return ([ids[k] for k in range(n) if x[S[k]]], [ids[k] for k in range(n) if x[X0[k]]])

    @staticmethod
    def ranger(vue, etat, effectif, onze, ep, joker):
        """Capitaine, vice et ordre du banc, puis la décision complète."""
        if joker == "bboost":            # le onze n'est pas unique : on le refait
            onze = meilleur_onze(effectif, {i: ep[i][0] for i in effectif}, vue.poste)
        jour = lambda i: (-ep[i][0], i)                         # noqa: E731
        onze = sorted(onze, key=jour)
        reste = sorted((i for i in effectif if i not in onze),
                       key=lambda i: (vue.poste[i] != regles.GARDIEN, *jour(i)))
        return Decision(
            entrants=[i for i in effectif if i not in etat.effectif],
            sortants=[i for i in etat.effectif if i not in effectif],
            equipe=onze + reste, capitaine=onze[0], vice=onze[1], joker=joker)
