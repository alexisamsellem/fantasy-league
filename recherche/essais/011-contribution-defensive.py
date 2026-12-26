# -*- coding: utf-8 -*-
"""LE fichier modifiable. Au départ, exactement le système en service.

Tout peut changer ici : variables, cible, modèle, transferts, capitaine, banc, jokers.
Une seule obligation, la classe `Politique(variation=v)` avec `commencer(saison)` et
`decider(vue, etat) -> Decision`. Mode d'emploi : recherche/rapports/banc-essai.md.

  1. RÉGLAGES      les nombres
  2. PRÉVISIONS    vue -> points attendus par joueur et par journée
  3. DÉCISIONS     points attendus -> transferts, onze, capitaine, banc, joker"""

from dataclasses import replace

import numpy as np
from scipy.stats import nbinom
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


# ------------------------------------------------ contribution défensive ----
# 2 points par match à partir de 10 (défenseur) ou 12 actions (milieu, attaquant), depuis 2025-26.
SEUILS = {2: 10, 3: 12, 4: 12}
POINTS_DEFENSE = 2.0
MATCHS_POSTE = 2.0                  # matchs « moyens pour le poste » ajoutés à ceux du joueur
DISPERSION = 10.0                   # binomiale négative : variance = m + m² / 10
ACTIONS_ADVERSAIRE = 200.0          # actions d'un adversaire moyen ajoutées à celles déjà vues
EXTERIEUR = 0.05                    # un défenseur en fait 5 % de plus dehors, 5 % de moins chez lui
PASSE, PASSE_MAX = 0.3, 10.0        # un match de la saison passée en vaut 0,3, dix au plus
# Chance de jouer 60 minutes, une ligne par semaine d'avance : constante, puis part des matchs à 60
# minutes (oubli 0,5 ; 0,8 ; 0,95) et minutes / 90 (oubli 0,7). Apprise sur 2020-21 à 2024-25.
SOIXANTE = (
    (-2.76, 3.04, -7.26, 3.43, 6.34),
    (-2.36, 1.93, -5.43, 3.20, 4.93),
    (-2.14, 1.24, -4.25, 3.05, 4.06),
    (-2.00, 0.89, -3.50, 2.95, 3.41),
    (-1.90, 0.74, -3.09, 2.92, 2.95))


def actions(l, poste):
    """Actions qui comptent, sur toute la journée. None si le jeu ne les comptait pas."""
    d = l.get("defense")
    return None if d is None or poste not in SEUILS else d[0] + d[1] + (d[2] if poste != 2 else 0)


def points_contribution(l, poste):
    """Points de contribution défensive déjà contenus dans `points`."""
    if "defcon" in l:                                   # saison en cours : donné match par match
        return l["defcon"]
    a = actions(l, poste)
    if not a or not l["matchs"]:
        return 0
    # Journée double : l'archive ne donne que la somme, on suppose les matchs semblables.
    atteints = l["matchs"] if a / l["matchs"] >= SEUILS[poste] else int(a >= SEUILS[poste])
    return POINTS_DEFENSE * atteints


def regle_defense(vue):
    return any("defense" in l for j in vue.passe.values() for l in j.values())


def chance_seuil(moyenne, seuil):
    return nbinom.sf(seuil - 1, DISPERSION, DISPERSION / (DISPERSION + moyenne))


def sans_defense(vue):
    """La même vue, sans ces points : le modèle a appris sans eux, on ne les compte qu'une fois."""
    passe = {g: {i: {**l, "points": l["points"] - points_contribution(l, vue.poste[i])}
                 for i, l in j.items()} for g, j in vue.passe.items()}
    avant = {}
    for i, p in vue.saison_precedente.items():
        if p.get("defense") and vue.poste[i] in SEUILS:
            n = p["minutes"] / 90
            p = {**p, "points": p["points"] - POINTS_DEFENSE * n * chance_seuil(
                p["defense"] / n, SEUILS[vue.poste[i]])}
        avant[i] = p
    return replace(vue, passe=passe, saison_precedente=avant)


def defense_attendue(vue, gws):
    """{joueur: [points de contribution défensive attendus par journée]}, d'après le passé seulement."""
    ids, passees = vue.joueurs, sorted(vue.passe)
    n, pos = len(ids), {i: k for k, i in enumerate(ids)}
    poste = np.array([vue.poste[i] for i in ids])
    out = np.zeros((n, len(gws)))

    # 1. Actions par match d'au moins 60 minutes, ramenées vers la moyenne du poste.
    face = {}                                           # (journée, club) -> adversaires
    for m in vue.resultats:
        face.setdefault((m.gw, m.domicile), []).append(m.exterieur)
        face.setdefault((m.gw, m.exterieur), []).append(m.domicile)
    vus = []                                            # joueur, actions, matchs, journée, club
    M = np.full((len(passees), n, 2), np.nan)           # 60 minutes, minutes / 90
    for t, g in enumerate(passees):
        for i, l in vue.passe[g].items():
            if not l["matchs"]:
                continue
            minutes = l["minutes"] / l["matchs"]
            M[t, pos[i]] = minutes >= 60, minutes / 90
            a = actions(l, vue.poste[i])
            if a is not None and minutes >= 60:
                vus.append((pos[i], a, l["matchs"], g, l["club"]))
    if not vus:
        return {i: out[k] for k, i in enumerate(ids)}
    k, a, m = (np.array([v[c] for v in vus], float) for c in range(3))
    k = k.astype(int)
    somme, nombre = np.bincount(k, a, n), np.bincount(k, m, n)
    moyen = np.zeros(n)
    for q in SEUILS:
        z = poste[k] == q
        moyen[poste == q] = a[z].sum() / max(m[z].sum(), 1)
    for i, p in vue.saison_precedente.items():          # la saison passée, si on l'a
        if p.get("defense") and i in pos and vue.poste[i] in SEUILS:
            nb = p["minutes"] / 90
            w = min(PASSE_MAX, PASSE * nb)
            somme[pos[i]] += w * p["defense"] / nb
            nombre[pos[i]] += w
    niveau = (somme + MATCHS_POSTE * moyen) / (nombre + MATCHS_POSTE)

    # 2. L'adversaire, pour les défenseurs seulement : actions subies contre actions attendues.
    recu, prevu = dict.fromkeys(vue.clubs, 0.0), dict.fromkeys(vue.clubs, 0.0)
    for j, x, nb, g, c in vus:
        adv = face.get((g, c), ())
        if poste[j] == 2 and len(adv) == 1 and nb == 1:
            recu[adv[0]] += x
            prevu[adv[0]] += niveau[j]
    effet = {c: (recu[c] + ACTIONS_ADVERSAIRE) / (prevu[c] + ACTIONS_ADVERSAIRE) for c in vue.clubs}

    # 3. Chance de jouer 60 minutes, à chaque semaine d'avance.
    vu, plein = ~np.isnan(M[:, :, 0]), np.nan_to_num(M)
    age = np.arange(len(passees) - 1, -1, -1)[:, None]
    F = [np.ones(n)]
    for memoire, c in ((0.5, 0), (0.8, 0), (0.95, 0), (0.7, 1)):
        w = memoire ** age * vu
        F.append((w * plein[:, :, c]).sum(0) / (w.sum(0) + 0.3))
    logit = np.column_stack(F) @ np.array(SOIXANTE).T
    soixante = 1 / (1 + np.exp(-logit))

    # 4. Les trois ensemble, match par match.
    club = np.array([vue.club[i] for i in ids])
    compte, defenseur = np.isin(poste, list(SEUILS)) & (F[3] > 0), poste == 2
    seuil = np.array([SEUILS.get(q, 99) for q in poste])
    for h, g in enumerate(gws):
        loin = min(g - vue.gw, len(SOIXANTE) - 1)
        for d, e in vue.calendrier.get(g, ()):
            for c, adv, lieu in ((d, e, -1), (e, d, 1)):
                j = np.flatnonzero((club == c) & compte)
                x = niveau[j] * np.where(defenseur[j], effet[adv] * (1 + EXTERIEUR * lieu), 1)
                out[j, h] += POINTS_DEFENSE * chance_seuil(x, seuil[j]) * soixante[j, loin]
    return {i: out[k] for k, i in enumerate(ids)}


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
        if not regle_defense(vue):
            return self._sans_defense(vue, gws)
        out, plus = self._sans_defense(sans_defense(vue), gws), defense_attendue(vue, gws)
        if BLESSES and vue.saison in dates.SAISONS:
            present = dates.presence(vue.saison, vue.gw, gws)
            plus = {i: v * np.array(present[i], float) for i, v in plus.items()}
        return {i: v + plus[i] for i, v in out.items()}

    def _sans_defense(self, vue, gws):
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

    def choisir(self, vue, etat, ep, joker):
        """(effectif, onze) : un programme linéaire en nombres entiers."""
        ids = self.candidats(vue, ep, etat)
        n = len(ids)
        poids = ACTUALISATION ** np.arange(1, len(next(iter(ep.values()))))
        e0 = np.array([ep[i][0] for i in ids])                       # cette journée
        e1 = np.array([(ep[i][1:] * poids).sum() for i in ids])      # les suivantes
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
        c[S] -= banc * e0 + POIDS_BANC * e1
        c[X] -= (1 - banc) * e0
        c[C] -= e0 * (2 if joker == "3xc" else 1)
        c[Y] -= (1 - POIDS_BANC) * e1
        c[D] -= e1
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
