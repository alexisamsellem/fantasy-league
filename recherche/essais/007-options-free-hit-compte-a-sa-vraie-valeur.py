# -*- coding: utf-8 -*-
"""LE fichier modifiable. Au départ, exactement le système en service.

Tout peut changer ici : variables, cible, modèle, transferts, capitaine, banc, jokers.
Une seule obligation, la classe `Politique(variation=v)` avec `commencer(saison)` et
`decider(vue, etat) -> Decision`. Mode d'emploi : recherche/rapports/banc-essai.md.

  1. RÉGLAGES      les nombres
  2. PRÉVISIONS    vue -> points attendus par joueur et par journée
  3. DÉCISIONS     points attendus -> transferts, onze, capitaine, banc, joker"""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linear_sum_assignment, milp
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

HORIZON_LIBRE = 8                   # équipe de départ et wildcard : elle sert plus longtemps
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


def equipe_ideale(e, prix, poste, club, banc, budget=float(regles.BUDGET)):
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
    """{joueur: [points attendus par journée]}, calculé une fois pour toutes les parties."""

    def __init__(self, saison):
        noms = [s for s in SAISONS_ENTRAINEMENT if s != saison.nom]
        paires = guichet.par_saison(exemples, noms)
        X, y = (np.concatenate(z) for z in zip(*paires))
        # Colonnes contiguës : en float32, l'ordre des additions change les coefficients.
        X = np.asfortranarray(X)
        self.modeles = [m.fit(X, y) for m in modeles()]
        self.doubles = guichet.par_saison(
            doubles_cachees, [s for s in dates.SAISONS if s != saison.nom])
        self.deja, self.reves = {}, {}

    def __call__(self, vue, gws):
        _, toutes, E = self.longues(vue)
        k = [toutes.index(g) for g in gws]
        return dict(zip(vue.joueurs, E[:, k]))

    def longues(self, vue):
        """(joueurs, journées, points attendus) jusqu'au bout de la fenêtre de jokers."""
        if vue.gw not in self.deja:
            fin = max(vue.gw + HORIZON_LIBRE - 1, regles.FENETRES[regles.fenetre(vue.gw)][1])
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

    def _calculer(self, vue, gws):
        cles, X = variables(vue, gws)
        if cles:                         # au-delà de l'horizon appris, comme la dernière semaine
            h = NOMS.index("horizon")
            X[:, h] = np.minimum(X[:, h], HORIZON - 1)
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


# Un écart à l'équipe idéale prévu de loin fond : (pente, départ) par semaine d'avance, mesurés
# hors jeu en comparant deux prévisions du même écart, jamais des points marqués.
FONTE = ((1.0, 0.0), (0.84, 1.9), (0.70, 2.8), (0.62, 3.2), (0.50, 4.0))
ECART_MOYEN = 9.0                   # écart habituel entre l'équipe idéale et la nôtre
VRAI_ECART = 0.7                    # part de l'écart qu'un wildcard réalise en points
# Free hit, points réels = a × écart prévu − c × clubs qui jouent deux fois : une journée double
# gonfle nos erreurs, une blanche laisse des trous sûrs. Régression sur 221 journées, sans
# jamais compter la saison jouée ; la première ligne sert aux saisons absentes du tableau.
VRAI_FREEHIT = {"": (1.12, 0.76), "2020-21": (1.23, 1.02), "2021-22": (1.05, 0.74), "2022-23": (1.06, 0.62),
                "2023-24": (1.23, 0.87), "2024-25": (1.08, 0.71), "2025-26": (1.06, 0.65)}
# Ce qu'un wildcard récupère des écarts des cinq semaines (régression sur le programme linéaire).
PART_WILDCARD, FIXE_WILDCARD = (0.46, 0.25, 0.21, 0.18, 0.13), 2.4
PREPARE = (0.0, 1.0, 0.85, 0.70, 0.60)     # banc idéal atteint, tant de semaines après un wildcard


# Ce qu'ajoute une journée double pas encore annoncée, selon le nombre de clubs doublés :
# (clubs, capitaine, banc idéal, écart à l'équipe idéale). Moyennes de PRÉVISIONS, hors jeu.
APPORT_DOUBLE = ((1, 3.7, 0.5, 7.0), (3, 4.2, 2.7, 11.5), (5, 4.8, 8.3, 13.0), (7, 5.0, 10.0, 15.0))
FLOU = (0.7, 0.7, 4.4)              # de combien ces trois prévisions bougent avant le jour dit
TIRAGES = 6                         # par saison d'entraînement
DERNIERE_ANNONCE = 30               # après, une double nouvelle vient d'un match déjà sans date


def _doubles(matchs):
    clubs = [c for m in matchs for c in m]
    return len(clubs) - len(set(clubs))


def doubles_cachees(nom):
    """{t: {g > t: clubs doublés à g et pas encore affichés à t}} d'une saison d'entraînement."""
    s = guichet.charger(nom)
    vrais = {g: _doubles([(m.domicile, m.exterieur) for m in s.matchs if m.gw == g]) for g in s.gws}
    out = {}
    for t in s.gws:
        vus = dates.calendrier_connu(nom, t) or {}
        out[t] = {g: vrais[g] - _doubles(vus.get(g, ())) for g in s.gws
                  if g > t and vrais[g] > _doubles(vus.get(g, ()))}
        out[t]["total"] = {g: n for g, n in vrais.items() if g > t and n}
    return out


def choisir_joker(ideales, onze, banc, depuis, disponibles, scenarios, rng, doubles, vrai):
    """(joker à jouer maintenant ou None, {journée: joker prévu dans la moitié des scénarios}).

    `scenarios` : liste de {journée: clubs doublés inattendus} ; `doubles` : ceux qu'on voit ;
    `vrai` : (a, c) de VRAI_FREEHIT."""
    f = regles.fenetre(depuis)
    gws = [g for g in ideales if g <= regles.FENETRES[f][1]]
    n = len(gws)
    jokers = [j for j in ("bboost", "3xc", "freehit") if (f, j) in disponibles]
    wild = (f, "wildcard") in disponibles
    if not jokers and not wild:
        return None, {}
    recul = np.array([g - depuis for g in gws])
    fonte = np.array([FONTE[min(h, 4)] for h in recul])
    cap = np.array([ideales[g][0] for g in gws])
    plein = np.array([ideales[g][2] for g in gws])
    trous = fonte[:, 0] * np.array([ideales[g][1] - onze[g] for g in gws]) + fonte[:, 1]
    sien = np.array([banc[g] for g in gws])
    p = np.minimum(0.5, 0.1 + 0.1 * recul)              # le temps de préparer son banc
    prepare = np.array(PREPARE[1:])
    part = np.array(PART_WILDCARD)
    reste_part = 1 - part[1:] / ACTUALISATION ** np.arange(1, 5)
    ib, jf = (jokers.index(j) if j in jokers else None for j in ("bboost", "freehit"))
    actions = [None] + jokers + (["wildcard"] if wild else [])
    somme, votes = dict.fromkeys(actions, 0.0), {a: {} for a in actions}
    flou = rng.standard_normal((len(scenarios), 3, n)) * np.array(FLOU)[None, :, None]
    flou[:, :, 0] = 0                                   # cette semaine, on sait
    vus = np.array([doubles.get(g, 0) for g in gws], float)
    for sc, bruit in zip(scenarios, flou):
        deux = vus + [sc.get(g, 0) for g in gws]
        plus = np.zeros((3, n))
        for k, g in enumerate(gws[1:], 1):
            for clubs, *v in APPORT_DOUBLE:
                if sc.get(g, 0) >= clubs:
                    plus[:, k] = v
        c, b, t = np.stack([cap, plein, trous]) + bruit + plus
        v = {"3xc": c, "bboost": p * b + (1 - p) * sien, "freehit": vrai[0] * t - vrai[1] * deux}
        V = np.array([v[j] for j in jokers]).reshape(len(jokers), n)
        # Après la fenêtre, l'équipe sert encore ; après J38, plus rien.
        trou = np.append(t, np.full(5, ECART_MOYEN if gws[-1] < 38 else 0.0))
        mieux = dict.fromkeys(actions, (-np.inf, None))
        for w in (range(n) if wild else (None,)):
            U, fixe = V, 0.0
            if w is not None:
                U = V.copy()
                m = min(4, n - 1 - w)
                if ib is not None:                      # le wildcard prépare le banc
                    U[ib, w + 1:w + 1 + m] += prepare[:m] * (b[w + 1:w + 1 + m] - U[ib, w + 1:w + 1 + m])
                if jf is not None:                      # et comble une partie de l'écart
                    U[jf, w + 1:w + 1 + m] *= reste_part[:m]
                U[:, w] = -1e3                          # un seul joker par journée
                utiles = min(5, 39 - gws[w])
                fixe = VRAI_ECART * (FIXE_WILDCARD * utiles / 5 + part @ trou[w:w + 5])
            for a in ([None] + jokers if w != 0 else ["wildcard"]):
                autres = [k for k, j in enumerate(jokers) if j != a]
                total = fixe + (U[jokers.index(a), 0] if a in jokers else 0.0)
                l, q = linear_sum_assignment(-U[np.ix_(autres, range(1, n))])
                x = U[np.array(autres, int)[l], q + 1]
                bon = x > -1e2
                total += x[bon].sum()
                if total > mieux[a][0]:
                    plan = {gws[k + 1]: jokers[autres[i]] for i, k, ok in zip(l, q, bon) if ok}
                    if w:
                        plan[gws[w]] = "wildcard"
                    mieux[a] = (total, plan)
        for a in actions:
            somme[a] += mieux[a][0]
            for x in (mieux[a][1] or {}).items():
                votes[a][x] = votes[a].get(x, 0) + 1
    choix = max(actions, key=lambda a: somme[a])
    return choix, {g: j for (g, j), k in votes[choix].items() if 2 * k >= len(scenarios)}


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
        joker, plan = self.planifier(vue, etat)
        portee = HORIZON_LIBRE if joker == "wildcard" or not etat.effectif else HORIZON
        gws = [g for g in range(vue.gw, vue.gw + portee) if g in vue.calendrier]
        ep = self.points_attendus(vue, gws)
        # Refait chaque semaine, comme dans les mails : le calendrier peut changer.
        self.a_venir = [joker] + [plan.get(g) for g in gws[1:]]       # ce que l'effectif doit préparer
        if joker == "freehit":                     # l'équipe ne sert qu'une journée
            ep = {i: v[:1] for i, v in ep.items()}
        effectif, onze = self.choisir(vue, etat, ep, joker)
        return self.ranger(vue, etat, effectif, onze, ep, joker)

    def planifier(self, vue, etat):
        ids, gws, E = self.previsions.longues(vue)
        onze, banc = dict.fromkeys(gws, 0.0), dict.fromkeys(gws, 0.0)
        if etat.effectif:
            pos = {i: k for k, i in enumerate(ids)}
            for h, g in enumerate(gws):
                e = {i: E[pos[i], h] for i in etat.effectif}
                o = [e[i] for i in meilleur_onze(etat.effectif, e, vue.poste)]
                onze[g], banc[g] = sum(o) + max(o), sum(e.values()) - sum(o)
        if not etat.effectif:                           # première équipe : aucun joker
            return None, {}
        return choisir_joker(self.previsions.ideales(vue), onze, banc, vue.gw, etat.jokers,
                             self.scenarios(vue), np.random.default_rng([7, vue.gw]),
                             {g: _doubles(m) for g, m in vue.calendrier.items()},
                             VRAI_FREEHIT.get(vue.saison, VRAI_FREEHIT[""]))

    def scenarios(self, vue):
        """Les journées doubles que le calendrier affiché ne montre peut-être pas encore."""
        fin = regles.FENETRES[regles.fenetre(vue.gw)][1]
        vues = sum(_doubles(m) for g, m in vue.calendrier.items() if vue.gw < g <= fin)
        ailleurs = [d.get(vue.gw, {"total": {}}) for d in self.previsions.doubles]
        moyenne = np.mean([sum(n for g, n in d["total"].items() if g <= fin) for d in ailleurs])
        doute = 1 - min(1.0, vues / moyenne) if moyenne else 0.0
        sans_date = 380 - len(vue.resultats) - sum(map(len, vue.calendrier.values()))
        if vue.gw >= DERNIERE_ANNONCE and sans_date <= 0:
            doute = 0.0
        r = np.random.default_rng([11, vue.gw])
        return [{g: n for g, n in d.items() if g != "total" and g <= fin and r.random() < doute}
                for d in ailleurs for _ in range(TIRAGES)]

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

    def choisir(self, vue, etat, ep, joker):
        """(effectif, onze) : un programme linéaire en nombres entiers."""
        ids = self.candidats(vue, ep, etat)
        n = len(ids)
        poids = ACTUALISATION ** np.arange(1, len(next(iter(ep.values()))))
        e0 = np.array([ep[i][0] for i in ids])                       # cette journée
        futur = np.array([ep[i][1:] * poids for i in ids]).reshape(len(ids), -1)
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
        possede = np.array([i in etat.effectif for i in ids], float)
        valeur = np.array([regles.prix_vente(etat.effectif[i], vue.prix[i])
                           if i in etat.effectif else vue.prix[i] for i in ids], float)
        poste = np.array([vue.poste[i] for i in ids])
        club = np.array([vue.club[i] for i in ids])

        # Variables : effectif, onze, capitaine, onze futur, capitaine futur, payants.
        S, X, C, Y, D = (np.arange(n) + k * n for k in range(5))
        H = 5 * n
        gratuit = not etat.effectif or joker in ("wildcard", "freehit")
        c = np.zeros(H + 1)
        banc = 1.0 if joker == "bboost" else POIDS_BANC
        c[S] -= banc * e0 + POIDS_BANC * e1 + (1 - POIDS_BANC) * e_bb
        c[X] -= (1 - banc) * e0
        c[C] -= e0 * (2 if joker == "3xc" else 1)
        c[Y] -= (1 - POIDS_BANC) * (e1 - e_bb)
        c[D] -= e1 + e_3c
        c[H] = regles.COUT_TRANSFERT
        if not gratuit:                  # un transfert gardé vaut quelque chose
            c[S] += VALEUR_TRANSFERT * (1 - possede)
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
            contrainte(np.append(S, H), np.append(1 - possede, -1), -np.inf, etat.libres)
            contrainte(S, 1 - possede, 0, MAX_TRANSFERTS)
        lignes = np.concatenate([np.full(len(cols), r) for r, (cols, _) in enumerate(L)])
        A = coo_array((np.concatenate([v for _, v in L]),
                       (lignes, np.concatenate([k for k, _ in L]))),
                      shape=(len(L), H + 1)).tocsr()
        borne = np.ones(H + 1)
        borne[H] = MAX_PAYANTS
        r = milp(c, constraints=LinearConstraint(A, bas, haut),
                 integrality=np.ones(H + 1), bounds=Bounds(0, borne),
                 options={"mip_rel_gap": 1e-4, "time_limit": 20})
        if r.x is None:
            raise RuntimeError(f"{vue.saison} GW{vue.gw} : aucune équipe trouvée ({r.message})")
        x = r.x > 0.5
        return ([ids[k] for k in range(n) if x[S[k]]], [ids[k] for k in range(n) if x[X[k]]])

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
