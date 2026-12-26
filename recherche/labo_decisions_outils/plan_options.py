# -*- coding: utf-8 -*-
"""LE fichier modifiable. Au départ, exactement le système en service.

Tout peut changer ici : variables, cible, modèle, transferts, capitaine, banc, jokers.
Une seule obligation, la classe `Politique(variation=v)` avec `commencer(saison)` et
`decider(vue, etat) -> Decision`. Mode d'emploi : recherche/rapports/banc-essai.md.

  1. RÉGLAGES      les nombres
  2. PRÉVISIONS    vue -> points attendus par joueur et par journée
  3. DÉCISIONS     points attendus -> transferts, onze, capitaine, banc, joker"""

import lightgbm as lgb
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import coo_array, vstack
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from recherche import dates, guichet, marche
from simulateur import regles
from simulateur.partie import Decision

# =============================================================== 1. RÉGLAGES ====

HORIZON = 5                         # journées regardées à chaque décision
BLESSES = True                      # la règle des mails : prévision × présence annoncée
# La saison jouée en est toujours retirée.
SAISONS_ENTRAINEMENT = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26")
MEMOIRES = (0.55, 0.80, 0.94)       # oubli rapide, moyen, lent

ACTUALISATION = 0.85                # valeur d'une journée plus lointaine
POIDS_BANC = 0.08                   # part des points du banc qui finit par compter
VALEUR_TRANSFERT = 1.0              # points que vaut un transfert gardé
MAX_PAYANTS = 2
SEUIL = 1.0                         # points demandés en plus à tout transfert gratuit
VALEUR_FINALE = 1.0                 # points d'un transfert encore en réserve au bout du plan
ECART_PLAN = 2e-3                   # précision du plan, en part de l'objectif
PLACES = None                       # poids du gardien remplaçant, puis 1er, 2e, 3e du banc
PLACES_FUTUR = None                 # les mêmes pour les semaines suivantes
SEUIL_PAYANT = 0.0                  # points demandés en plus à un transfert payant
SEUIL_FUTUR = None                  # seuil des transferts des semaines suivantes
FIN = 0                             # seuils ramenés à zéro sur les FIN dernières journées
HORIZON_DEPART = 0                  # horizon de la première équipe
HORIZON_LIBRE = 0                   # horizon d'un wildcard
JOKERS_PREVUS = False               # les semaines suivantes comptent les jokers déjà prévus
VOISINS = 15                        # joueurs gardés en plus de ceux du plan en fractions
DOMINE = 2                          # joueurs meilleurs et moins chers qui font oublier un candidat
MAX_TRANSFERTS = regles.MAX_TRANSFERTS + 2

# ============================================================= 2. PRÉVISIONS ====

BASES = ("minutes", "points", "titulaire", "menace", "creation", "bps", "bonus", "xg", "xa",
         "buts", "passes", "arrets", "jaunes")
# Force d'un club en août (attaque, défense) selon : buts marqués et encaissés la saison
# d'avant (log), promu, prix de l'effectif (log), constante. Stable d'une saison à l'autre.
A_PRIORI = np.array([[0.23, -0.05], [0.0, 0.27], [-0.16, 0.11], [1.25, -0.80], [0.03, 0.01]])
# Poids d'une cote et d'un xG face à un score, demi-vie en journées, poids de l'a priori.
POIDS_COTE, POIDS_XG, DEMI_VIE, PRIOR_CLUB = 12.0, 1.5, 12.0, 20.0


# --- les clubs ---

def journees_xg(vue):
    """Journées où les xG existent vraiment : ceux de 2022-23 J1 à J16 valent zéro partout."""
    return {g for g, j in vue.passe.items()
            if any(l["a_xg"] for l in j.values()) and sum(l["xg"] for l in j.values()) > 0}


def description_clubs(vue):
    """(clubs, X) : ce qu'on sait d'un club avant qu'il joue."""
    clubs, prec = sorted(vue.clubs), vue.clubs_precedents
    moyenne = np.mean([b[0] / b[2] for b in prec.values()]) if prec else 1.4
    prix = {c: [] for c in clubs}
    for i in vue.joueurs:
        prix[vue.club[i]].append(vue.prix[i])
    somme = np.array([sum(sorted(prix[c])[-14:]) if len(prix[c]) >= 14 else np.nan for c in clubs])
    ecart = np.log(somme / np.nanmean(somme))
    X = []
    for c, p in zip(clubs, ecart):
        b = prec.get(c)
        att, dfn = (np.log(b[0] / b[2] / moyenne), np.log(b[1] / b[2] / moyenne)) if b else (0, 0)
        if np.isnan(p):                                 # club au repos à la 1re journée
            p = 0.2 * (att - dfn) if b else -0.13
        X.append([att, dfn, float(not b), p, 1.0])
    return clubs, np.array(X)


def observations(vue, avec_xg):
    """[(attaque, défense, domicile, buts, poids, âge)] : score, xG et cote d'alors, mêlés."""
    par_gw = {}
    for m in vue.resultats:
        par_gw.setdefault(m.gw, []).append(m)
    R = []
    for g, ms in par_gw.items():
        cotes = marche.buts_attendus(vue.saison, g)
        nb, xg = {}, {}
        for m in ms:
            for c in (m.domicile, m.exterieur):
                nb[c] = nb.get(c, 0) + 1
        if g in avec_xg:
            for l in vue.passe[g].values():
                xg[l["club"]] = xg.get(l["club"], 0) + l["xg"]
        for m in ms:
            q = cotes.get((m.domicile, m.exterieur))
            for a, d, dom, y, k in ((m.domicile, m.exterieur, 1, m.buts_dom, 0),
                                    (m.exterieur, m.domicile, 0, m.buts_ext, 1)):
                w = 1.0
                if nb[a] == 1 and a in xg:
                    y, w = (y + POIDS_XG * xg[a]) / (1 + POIDS_XG), 1 + POIDS_XG
                if q:
                    y, w = (y * w + POIDS_COTE * q[k]) / (w + POIDS_COTE), w + POIDS_COTE
                R.append((a, d, dom, y, w, vue.gw - g))
    return R


def ajuster_clubs(clubs, R, a_priori, precision=PRIOR_CLUB, demi=DEMI_VIE):
    """Loi de Poisson : log(buts) = base + domicile + attaque + défense, ramenée vers l'a priori."""
    n, pos = len(clubs), {c: k for k, c in enumerate(clubs)}
    m0 = np.concatenate([a_priori[:, 0], a_priori[:, 1], [np.log(1.32), 0.2]])
    P = np.concatenate([np.full(2 * n, precision), [30.0, 60.0]])
    if not R:
        return m0
    A, y, w = np.zeros((len(R), 2 * n + 2)), np.empty(len(R)), np.empty(len(R))
    for r, (a, d, dom, but, poids, age) in enumerate(R):
        A[r, pos[a]] = A[r, n + pos[d]] = A[r, -2] = 1
        A[r, -1], y[r], w[r] = dom, but, poids * 0.5 ** (age / demi)
    b = m0.copy()
    for _ in range(8):
        l = np.exp(A @ b)
        b += np.linalg.solve((A * (w * l)[:, None]).T @ A + np.diag(P), A.T @ (w * (y - l)) - P * (b - m0))
    return b


def buts_prevus(vue, avec_xg):
    """f(domicile, extérieur, journée) -> (buts dom, buts ext)."""
    clubs, X = description_clubs(vue)
    b = ajuster_clubs(clubs, observations(vue, avec_xg), X @ A_PRIORI)
    n, pos = len(clubs), {c: k for k, c in enumerate(clubs)}
    cotes = marche.buts_attendus(vue.saison, vue.gw)

    def f(d, e, g):
        if g == vue.gw and (d, e) in cotes:
            return cotes[d, e]
        return (np.exp(b[-2] + b[-1] + b[pos[d]] + b[n + pos[e]]),
                np.exp(b[-2] + b[pos[e]] + b[n + pos[d]]))
    force = {c: (b[k], b[n + k]) for c, k in pos.items()}
    return f, force


# --- les joueurs ---

def rang(valeurs, groupes):
    r = np.zeros(len(valeurs))
    for g in np.unique(groupes):
        k = np.flatnonzero(groupes == g)
        r[k[np.argsort(-valeurs[k], kind="stable")]] = np.arange(len(k))
    return r


def _div(a, b, d=np.nan):
    return np.divide(a, b, out=np.full(np.shape(a), d, float), where=np.asarray(b) > 0)


def variables(vue, gws, sans_releve=False):
    """([(joueur, journée)], X, noms). `sans_releve` : comme si l'état des joueurs manquait."""
    ids = vue.joueurs
    n, pos = len(ids), {i: k for k, i in enumerate(ids)}
    passees = sorted(vue.passe)
    T = len(passees)
    avec_xg = journees_xg(vue)
    M = np.full((T, n, len(BASES)), np.nan)
    N = np.zeros((T, n))
    vente = np.full((T, n), np.nan)
    prix_passe = np.full((T, n), np.nan)
    defense = np.full((T, n), np.nan)
    club_passe = np.full((T, n), -1)
    ix = BASES.index
    for t, g in enumerate(passees):
        for i, l in vue.passe[g].items():
            k = pos[i]
            M[t, k] = [l[b] for b in BASES]
            N[t, k] = l["matchs"]
            if g not in avec_xg:
                M[t, k, ix("xg")] = M[t, k, ix("xa")] = np.nan
                M[t, k, ix("titulaire")] = min(l["matchs"], l["minutes"] // 60)
            vente[t, k], prix_passe[t, k] = l["selection"], l["prix"]
            club_passe[t, k] = l["club"]
    c = {}
    prix = np.array([vue.prix[i] for i in ids], float)
    poste = np.array([vue.poste[i] for i in ids])
    club = np.array([vue.club[i] for i in ids])
    groupe = club * 10 + poste
    c["poste"], c["prix"], c["journee"] = poste.astype(float), prix, np.full(n, float(vue.gw))
    premier = np.where(np.isnan(prix_passe), np.inf, 1)
    if T:
        debut = np.argmin(premier, 0)
        p0 = prix_passe[debut, np.arange(n)]
        c["hausse"] = np.where(np.isnan(p0), 0.0, prix - p0)
        p3 = prix_passe[max(0, T - 3)]
        c["hausse_recente"] = prix - p3
    else:
        c["hausse"], c["hausse_recente"] = np.zeros(n), np.zeros(n)
    c["rang_prix"] = rang(prix, groupe)

    # --- matchs de la saison ---
    c["matchs_vus"] = N.sum(0)
    age = np.arange(T - 1, -1, -1)[:, None]
    minutes = np.nan_to_num(M[:, :, 0])
    titu = np.nan_to_num(M[:, :, ix("titulaire")])
    for m in MEMOIRES:
        w = m ** age if T else np.zeros((0, 1))
        den = (w * N).sum(0)
        for b in ("minutes", "points", "titulaire"):
            c[f"{b}_{m}"] = _div((w * np.nan_to_num(M[:, :, ix(b)])).sum(0), den)
        c[f"entre_{m}"] = _div((w * ((minutes > 0) & (titu == 0))).sum(0), den)
    for m, nom in ((0.94, "90"), (0.80, "90r")):
        w = m ** age if T else np.zeros((0, 1))
        for b in BASES:
            if b in ("minutes", "titulaire") or (nom == "90r" and b in ("arrets", "jaunes", "buts", "passes")):
                continue
            v = M[:, :, ix(b)]
            connu = ~np.isnan(v)
            mn = (w * minutes * connu).sum(0)
            c[b + nom] = np.where(connu.any(0), 90 * (w * np.nan_to_num(v)).sum(0) / (mn + 90), np.nan)
    # Les derniers matchs de SON club, un par un : les journées blanches ne comptent pas.
    dernier = np.full((4, n), np.nan)
    serie, absence = np.zeros(n), np.zeros(n)
    en_serie, absent = np.ones(n, bool), np.ones(n, bool)
    rangs = np.zeros(n, int)
    for t in range(T - 1, -1, -1):
        a = N[t] > 0
        k = np.flatnonzero(a & (rangs < 4))
        dernier[rangs[k], k] = minutes[t, k] / N[t, k]
        rangs[a] += 1
        en_serie &= ~a | (titu[t] >= N[t])
        serie += a & en_serie
        absent &= ~a | (minutes[t] == 0)
        absence += a & absent
    for r in range(4):
        c[f"minutes_{r + 1}"] = dernier[r]
    c["serie"], c["absence"] = serie, absence
    w = 0.9 ** age if T else np.zeros((0, 1))
    c["minutes_titulaire"] = _div((w * minutes * (titu > 0)).sum(0) + 80, (w * titu).sum(0) + 1)
    c["change_club"] = ((club_passe >= 0) & (club_passe != club)).any(0).astype(float) if T else np.zeros(n)

    # --- sa part dans le jeu du club ---
    w = 0.94 ** age if T else np.zeros((0, 1))
    for b in ("menace", "creation", "xg"):
        v = (w * np.nan_to_num(M[:, :, ix(b)])).sum(0)
        tot = {k: v[club == k].sum() for k in np.unique(club)}
        c[f"part_{b}"] = _div(v, np.array([tot[k] for k in club]))

    # --- saison précédente ---
    prec = [vue.saison_precedente.get(i) for i in ids]
    c["prec_minutes"] = np.array([p["minutes"] if p else np.nan for p in prec])
    for cle in ("points", "xg", "xa", "bonus"):
        c[f"prec_{cle}90"] = np.array([90 * p[cle] / (p["minutes"] + 90) if p else np.nan for p in prec])

    # --- la foule ---
    sel = np.array([vue.selection[i] for i in ids], float)
    managers = sel.sum() / 15 or 1.0
    achats = np.array([vue.achats.get(i, 0) for i in ids], float)
    ventes = np.array([vue.ventes.get(i, 0) for i in ids], float)
    total = achats.sum()
    rien = np.full(n, np.nan)
    c["part"] = sel / managers
    c["part_achats"] = achats / total if total else rien
    c["elan"] = (achats - ventes) / total if total else rien
    c["ventes_relatives"] = ventes / (sel + ventes + managers * 1e-3) if total else rien
    c["achats_relatifs"] = achats / (sel + managers * 1e-3) if total else rien
    c["rang_part"] = rang(sel, groupe)
    for r in (1, 3):
        if T >= r:
            a = vente[-r]
            c[f"part_gagnee_{r}"] = sel / managers - a / (np.nansum(a) / 15)
        else:
            c[f"part_gagnee_{r}"] = rien

    # --- blessures annoncées, et la concurrence ---
    etat = dates.etat_joueurs(vue.saison, vue.gw) if vue.saison in dates.SAISONS and not sans_releve else None
    if etat:
        pres = dates.presence(vue.saison, vue.gw, gws)
        P = np.array([pres[i] for i in ids], float)
        fiche = [etat["joueurs"].get(i) or {} for i in ids]
        c["doute"] = np.array([float((f.get("status") or "a") != "a") for f in fiche])
        c["penalty"] = np.array([float(f["penalties_order"]) if f.get("penalties_order") else 9.0 for f in fiche])
    else:
        P = np.full((n, len(gws)), np.nan)
        c["doute"] = c["penalty"] = rien
    forme = np.nan_to_num(c["minutes_0.8"]) / 90
    dispo = np.where(np.isnan(P[:, 0]), 1.0, P[:, 0])
    c["concurrence"] = np.zeros(n)
    c["place_libre"] = np.zeros(n)
    for g in np.unique(groupe):
        k = groupe == g
        c["concurrence"][k] = (forme * dispo)[k].sum() - (forme * dispo)[k]
        c["place_libre"][k] = (forme * (1 - dispo))[k].sum() - (forme * (1 - dispo))[k]
    c["rang_minutes"] = rang(np.nan_to_num(c["minutes_0.55"]) + 1e-3 * prix, groupe)

    # --- le match ---
    f, force = buts_prevus(vue, avec_xg)
    c["club_att"] = np.array([force[k][0] for k in club])
    c["club_def"] = np.array([force[k][1] for k in club])
    cles, blocs = [], []
    noms = None
    for h, g in enumerate(gws):
        L = {k: [] for k in vue.clubs}
        for d, e in vue.calendrier.get(g, ()):
            a, b = f(d, e, g)
            L[d].append((a, b, 1.0, np.exp(-b)))
            L[e].append((b, a, 0.0, np.exp(-a)))
        joue = np.array([bool(L[k]) for k in club], bool)
        if not joue.any():
            continue
        moy = {k: np.mean(x, 0) if x else np.zeros(4) for k, x in L.items()}
        Z = np.array([moy[k] for k in club])
        v = dict(c, horizon=np.full(n, float(g - vue.gw)), buts_pour=Z[:, 0], buts_contre=Z[:, 1],
                 domicile=Z[:, 2], sans_encaisser=Z[:, 3], presence=P[:, h],
                 nb_matchs=np.array([len(L[k]) for k in club], float))
        noms = list(v)
        blocs.append(np.column_stack([v[k] for k in noms])[joue])
        cles += [(ids[k], g) for k in np.flatnonzero(joue)]
    return cles, (np.concatenate(blocs) if blocs else None), noms


def talent(X, noms):
    """Notes par 90 minutes ramenées vers l'a priori (prix, poste, saison passée), puis
    multipliées par l'adversaire et le temps de jeu : ce qu'un modèle additif ne voit pas."""
    f = lambda c: X[:, noms.index(c)]                                       # noqa: E731
    z = lambda c: np.nan_to_num(f(c))                                       # noqa: E731
    p = f("poste").astype(int)
    cher = f("prix") / np.array([1, 47, 47, 62, 68.0])[p]
    joues = np.minimum(z("matchs_vus"), 16) * z("minutes_0.94") / 90
    avant = 0.25 * z("prec_minutes") / 90
    xg = np.where(np.isnan(f("xg90")), 0.5 * z("buts90") + 0.5 * z("menace90") / 110,
                  0.75 * z("xg90") + 0.25 * z("buts90"))
    xa = np.where(np.isnan(f("xa90")), 0.4 * z("passes90") + 0.6 * z("creation90") / 105,
                  z("xa90") + 0.15 * z("passes90"))
    note_but = (joues * xg + avant * z("prec_xg90")
                + 6 * np.array([0, 0, 0.035, 0.12, 0.30])[p] * cher ** 2) / (joues + avant + 6)
    note_passe = (joues * xa + avant * z("prec_xa90")
                  + 6 * np.array([0, 0, 0.06, 0.12, 0.10])[p] * cher ** 1.5) / (joues + avant + 6)
    match = f("buts_pour") / np.exp(f("club_att") + 0.38)
    attaque = (np.array([0, 6, 6, 5, 4])[p] * note_but + 3 * note_passe) * match
    defend = np.array([0, 4, 4, 1, 0])[p] * f("sans_encaisser")
    temps = np.where(np.isnan(f("minutes_0.8")), 30, f("minutes_0.8")) / 90
    return np.column_stack([note_but, note_passe, match, attaque, defend, attaque + defend,
                            (attaque + defend + 2) * temps, temps * defend, temps * attaque])


def points_defense(l, poste):
    """Points de contribution défensive d'une ligne (règle née en 2025-26)."""
    if "defense" not in l or poste == 1:
        return 0
    a, b, c = l["defense"]
    n = l["matchs"]
    return 2 * n * (a + b >= 10 * n if poste == 2 else a + b + c >= 12 * n)


# --- la cible : les points, chance en partie retirée ---

# Morceaux, arbres d'un bloc, linéaire d'un bloc. Le linéaire pèse le plus : il juge mieux
# les joueurs chers, ceux qui décident du capitaine et des gros achats.
POIDS_MODELES = (2, 1, 3)
PART_SERVICE = 1 / 3                     # le reste corrige le modèle en service
GARDE_CHANCE = 0.3                       # part du but ou de la passe réels gardée dans la cible
PART_CS = 0.6                            # part du match sans but remplacée par sa probabilité


def exemples(nom_saison):
    """(X, points, points sans chance, a joué 60 min, a joué) par match d'entraînement."""
    s = guichet.charger(nom_saison)
    but = {1: 6, 2: 6, 3: 5, 4: 4}
    sans = {1: 4, 2: 4, 3: 1, 4: 0}
    encaisse = {}
    for m in s.matchs:
        encaisse.setdefault((m.gw, m.domicile), []).append(m.buts_ext == 0)
        encaisse.setdefault((m.gw, m.exterieur), []).append(m.buts_dom == 0)
    xg_connus = {g for g, j in s.lignes.items()
                 if any(l["a_xg"] for l in j.values()) and sum(l["xg"] for l in j.values()) > 0}
    Xs, ys, zs, soixante, joue = [], [], [], [], []
    for gw in s.gws:
        vue = s.vue(gw)
        gws = [g for g in range(gw, gw + HORIZON) if g in s.lignes]
        # Une journée sur cinq sans relevé : le modèle apprend aussi à s'en passer.
        cles, X, noms = variables(vue, gws, sans_releve=gw % 5 == 3)
        k = {c: noms.index(c) for c in ("sans_encaisser", "minutes_0.94", "part", "journee")}
        # Ceux que personne n'achèterait n'apprennent rien d'utile.
        utile = (np.nan_to_num(X[:, k["minutes_0.94"]]) > 0) | (X[:, k["part"]] > 0.003) | (X[:, k["journee"]] <= 2)
        garde = []
        for r, (i, g) in enumerate(cles):
            l = s.lignes[g].get(i) if utile[r] else None
            if l is None:
                continue
            n, p = l["matchs"], vue.poste[i]
            y = (l["points"] - points_defense(l, p)) / n       # absents des autres saisons
            if g in xg_connus:
                xg, xa = l["xg"] / n, 1.25 * l["xa"] / n     # FPL donne plus de passes que les xA
            else:
                xg = (0.55 * l["buts"] + 0.45 * l["menace"] / 110) / n
                xa = (0.40 * l["passes"] + 0.60 * l["creation"] / 105) / n
            z = y + (1 - GARDE_CHANCE) * (but[p] * (xg - l["buts"] / n) + 3 * (xa - l["passes"] / n))
            if l["minutes"] >= 60 * n:
                z += PART_CS * sans[p] * (X[r, k["sans_encaisser"]] - np.mean(encaisse[g, vue.club[i]]))
            garde.append(r)
            ys.append(y)
            zs.append(z)
            soixante.append(l["minutes"] >= 60 * n)
            joue.append(l["minutes"] > 0)
        X = X[garde]
        Xs.append(np.column_stack([X, talent(X, noms)]))
    return np.concatenate(Xs), np.array(ys), np.array(zs), np.array(soixante), np.array(joue)


class Lineaire:
    """Régression ridge : trous remplis par la moyenne, colonnes réduites."""

    def __init__(self, X, y):
        self.trou = np.nan_to_num(np.nanmean(X, 0))
        Z = self._remplir(X)
        self.m, self.e = Z.mean(0), Z.std(0) + 1e-9
        self.f = Ridge(100.0).fit((Z - self.m) / self.e, y)

    def _remplir(self, X):
        return np.where(np.isnan(X), self.trou, X)

    def predict(self, X):
        return self.f.predict((self._remplir(X) - self.m) / self.e)


def arbres(X, y, tours, feuilles=24, pas=0.04, mini=300, graine=0, but="l2"):
    return lgb.train(dict(
        objective=but, learning_rate=pas, num_leaves=feuilles, min_child_samples=mini, reg_lambda=10,
        feature_fraction=0.5, bagging_fraction=0.7, bagging_freq=1, max_bin=127, seed=graine,
        deterministic=True, force_row_wise=True, num_threads=1, verbose=-1), lgb.Dataset(X, y), tours)


class Morceaux:
    """Chances de jouer 60 minutes ou d'entrer, fois les points attendus dans chaque cas."""

    def __init__(self, X, y, z, soixante, joue):
        self.p60 = [arbres(X, soixante, 250, pas=0.05, but="binary"),
                    arbres(X, soixante, 350, 12, 0.05, graine=1, but="binary")]
        self.p1 = arbres(X, joue, 250, pas=0.05, but="binary")
        entre = joue & ~soixante
        self.entre = arbres(X[entre], z[entre], 80, mini=200)
        X, y, z = X[soixante], y[soixante], z[soixante]
        self.plein = [arbres(X, z, 200), Lineaire(X, y)]

    def predict(self, X):
        p60 = np.mean([m.predict(X) for m in self.p60], axis=0)
        p1 = np.maximum(self.p1.predict(X), p60)
        return (p60 * np.mean([m.predict(X) for m in self.plein], axis=0)
                + (p1 - p60) * self.entre.predict(X))


# --- le modèle en service, gardé pour un tiers du mélange ---

BASES_S = ("minutes", "points", "titulaire", "menace", "creation", "bps", "bonus", "xg", "xa")
NOMS_S = (["poste", "prix", "hausse", "journee", "horizon", "domicile", "force_att",
         "force_def", "adv_att", "adv_def", "dernier_minutes", "avant_dernier_minutes",
         "matchs_vus", "prec_minutes", "prec_points90", "prec_xg90", "prec_xa90",
         "prec_bonus90", "rang_prix"]
        + [f"{b}_{m}" for m in MEMOIRES for b in ("minutes", "points", "titulaire")]
        + [f"{b}90" for b in BASES_S if b not in ("minutes", "titulaire")]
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
        out[c] = ((p / moy + 15.0 * a0) / (n + 15.0),
                  (k / moy + 15.0 * d0) / (n + 15.0))
    return out


def variables_service(vue, gws):
    """([(joueur, journée)], X). Les clubs au repos n'ont pas de ligne."""
    ids = vue.joueurs
    n, pos = len(ids), {i: k for k, i in enumerate(ids)}
    passees = sorted(vue.passe)
    M = np.full((len(passees), n, len(BASES_S) + 1), np.nan)
    premier_prix = np.array([vue.prix[i] for i in ids], float)
    vus = np.zeros(n, bool)
    for t, g in enumerate(passees):
        for i, l in vue.passe[g].items():
            k = pos[i]
            M[t, k] = [l[b] for b in BASES_S] + [l["matchs"]]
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
            num = (w * np.nan_to_num(M[:, :, BASES_S.index(b)])).sum(0)
            cols[f"{b}_{m}"] = np.divide(num, den, out=np.full(n, np.nan), where=den > 0)
    w = oubli(MEMOIRES[-1])
    mn = (w * np.nan_to_num(M[:, :, 0])).sum(0)
    for b in BASES_S:
        if b in ("minutes", "titulaire"):
            continue
        v = M[:, :, BASES_S.index(b)]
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
        X = np.column_stack([v[c] for c in NOMS_S]).astype(np.float32)
        blocs.append(X[joue])
        cles += [(ids[k], g) for k in np.flatnonzero(joue)]
    return cles, (np.concatenate(blocs) if blocs else np.zeros((0, len(NOMS_S)), np.float32))


def exemples_service(nom_saison):
    """(X, y) d'une saison d'entraînement. La cible : points réels par match."""
    saison = guichet.charger(nom_saison)
    Xs, ys = [], []
    for gw in saison.gws:
        gws = [g for g in range(gw, gw + HORIZON) if g in saison.lignes]
        cles, X = variables_service(saison.vue(gw), gws)
        l = [saison.lignes[g].get(i) for i, g in cles]
        Xs.append(X[np.array([x is not None for x in l])])
        ys.append([x["points"] / x["matchs"] for x in l if x])
    return np.concatenate(Xs), np.concatenate(ys)


def modeles_service():
    """Leur moyenne fait la prévision : les erreurs se compensent en partie."""
    return [make_pipeline(SimpleImputer(keep_empty_features=True), StandardScaler(), Ridge(100.0)),
            HistGradientBoostingRegressor(
                max_iter=250, learning_rate=0.05, max_leaf_nodes=24, min_samples_leaf=300,
                l2_regularization=10.0, max_features=0.5, random_state=0)]


class Previsions:
    """{joueur: [points attendus par journée]}, calculé une fois pour toutes les parties."""

    def __init__(self, saison):
        noms = [s for s in SAISONS_ENTRAINEMENT if s != saison.nom]
        X, y, z, soixante, joue = (np.concatenate(x) for x in zip(*guichet.par_saison(exemples, noms)))
        # Deux façons de prévoir, qui se trompent autrement : par morceaux, ou d'un bloc.
        self.morceaux = Morceaux(X, y, z, soixante, joue)
        self.directs = [arbres(X, z, 300), Lineaire(X, y)]
        # Le service garde ses cinq saisons : il reste celui des mails.
        X, y = (np.concatenate(x) for x in zip(*guichet.par_saison(
            exemples_service, [s for s in noms if s != "2025-26"])))
        X = np.asfortranarray(X)
        self.service = [m.fit(X, y) for m in modeles_service()]
        self.deja = {}

    def __call__(self, vue, gws):
        if vue.gw not in self.deja:
            self.deja[vue.gw] = self._calculer(vue, gws)
        return self.deja[vue.gw]

    def _calculer(self, vue, gws):
        cles, X, noms = variables(vue, gws)
        out = {i: np.zeros(len(gws)) for i in vue.joueurs}
        if not cles:
            return out
        X = np.column_stack([X, talent(X, noms)])
        P = [self.morceaux.predict(X), *(f.predict(X) for f in self.directs)]
        if BLESSES:                      # les morceaux ont déjà appris l'effet d'une annonce
            present = X[:, noms.index("presence")]
            P[1:] = [x * np.where(np.isnan(present), 1.0, present) for x in P[1:]]
        p = np.average(P, axis=0, weights=POIDS_MODELES) * X[:, noms.index("nb_matchs")]
        place = {g: k for k, g in enumerate(gws)}
        for (i, g), x in zip(cles, p):
            out[i][place[g]] = (1 - PART_SERVICE) * x
        cles, X = variables_service(vue, gws)
        X = np.asfortranarray(X)
        present = dates.presence(vue.saison, vue.gw, gws) if vue.saison in dates.SAISONS else None
        for (i, g), x in zip(cles, np.mean([m.predict(X) for m in self.service], axis=0)):
            la = present[i][place[g]] if present else 1.0
            out[i][place[g]] += PART_SERVICE * x * vue.nombre_matchs(i, g) * la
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
        libre = HORIZON_DEPART if not etat.effectif else HORIZON_LIBRE
        self.prevus, self.gws = plan_jokers(vue.calendrier, vue.gw, etat.jokers), gws
        if libre and (not etat.effectif or plan_jokers(vue.calendrier, vue.gw, etat.jokers).get(vue.gw) == "wildcard"):
            gws = [g for g in range(vue.gw, vue.gw + libre) if g in vue.calendrier]
            self.gws = gws
        ep = self.points_attendus(vue, gws)
        # Refait chaque semaine, comme dans les mails : le calendrier peut changer.
        joker = plan_jokers(vue.calendrier, vue.gw, etat.jokers).get(vue.gw)
        if joker == "freehit":                     # l'équipe ne sert qu'une journée
            ep = {i: v[:1] for i, v in ep.items()}
        # Une seule journée devant soi (free hit, J38) : rien à planifier.
        choisir = self.planifier if len(next(iter(ep.values()))) > 1 else self.choisir
        effectif, onze = choisir(vue, etat, ep, joker)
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

    def utiles(self, vue, etat, ep):
        """Les candidats, sans ceux que plusieurs joueurs moins chers battent chaque semaine."""
        ids = self.candidats(vue, ep, etat)
        E = np.array([ep[i] for i in ids])
        prix = np.array([vue.prix[i] for i in ids])
        poste = np.array([vue.poste[i] for i in ids])
        mieux = [((poste == poste[k]) & (prix <= prix[k]) & (E >= E[k] - 1e-9).all(1)).sum() - 1
                 for k in range(len(ids))]
        return [i for i, m in zip(ids, mieux) if i in etat.effectif or m < DOMINE]

    def planifier(self, vue, etat, ep, joker):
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
        baisse = min(1.0, (38 - vue.gw) / FIN) if FIN else 1.0
        for t in range(T):
            a = ACTUALISATION ** t
            e = E[:, t] * a
            prevu = joker if t == 0 else self.prevus.get(self.gws[t]) if JOKERS_PREVUS else None
            if t and prevu == "freehit":            # une autre équipe jouera
                e = 0 * e
            places = (PLACES if t == 0 else PLACES_FUTUR or PLACES) if PLACES and not (prevu == "bboost") else None
            banc = 1.0 if prevu == "bboost" else POIDS_BANC
            if places:
                banc = np.where(poste == regles.GARDIEN, places[0], places[3])
            # À effectif entier, le meilleur onze sort entier : seul l'effectif du jour l'impose.
            S = variable(1e-7 * N - banc * e, ent=int(t == 0))
            X = variable(-(1 - banc) * e)
            if places:
                champ = np.flatnonzero(poste != regles.GARDIEN)
                R1 = variable(-(places[1] - places[3]) * e[champ])
                R2 = variable(-(places[2] - places[3]) * e[champ])
                contrainte([(X, N, 1), (S, N, -1), (R1, champ, 1), (R2, champ, 1)], -1, 0, n)
                contrainte([(R1, 0, 1)], 0, 1)
                contrainte([(R2, 0, 1)], 0, 1)
            else:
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
                    suivant = variable([-VALEUR_FINALE * a * baisse], maxi=regles.MAX_TRANSFERTS)
                    contrainte([(suivant, 0, 1), (stock, 0, -1)], -np.inf, 0)
            else:
                payants = variable([(regles.COUT_TRANSFERT + SEUIL_PAYANT) * a], maxi=MAX_PAYANTS)
                gratuits = variable([(SEUIL if t == 0 or SEUIL_FUTUR is None else SEUIL_FUTUR) * a * baisse], maxi=regles.MAX_TRANSFERTS)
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
                suivant = variable([-VALEUR_FINALE * a * baisse if fin else 0.0], maxi=regles.MAX_TRANSFERTS)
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
