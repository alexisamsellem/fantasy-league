# -*- coding: utf-8 -*-
"""LE fichier modifiable. Au départ, exactement le système en service.

Tout peut changer ici : variables, cible, modèle, transferts, capitaine, banc, jokers.
Une seule obligation, la classe `Politique(variation=v)` avec `commencer(saison)` et
`decider(vue, etat) -> Decision`. Mode d'emploi : recherche/rapports/banc-essai.md.

  1. RÉGLAGES      les nombres
  2. PRÉVISIONS    vue -> points attendus par joueur et par journée
  3. DÉCISIONS     points attendus -> transferts, onze, capitaine, banc, joker"""

import re
import warnings
from datetime import datetime, timezone

import lightgbm as lgb
from dataclasses import replace

import numpy as np
from scipy.stats import nbinom
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import coo_array, vstack
from sklearn.neural_network import MLPRegressor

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
RELAIS = 2.0                        # points de celui qui entre quand un titulaire ne joue pas
RELAIS_BRASSARD = 4.0               # points du vice-capitaine quand le capitaine ne joue pas
# Points de J+5 à J+9 que vaut, au bout du plan, un point de popularité (racine de la part des managers) et un joueur
# qui ne joue plus. Appris sur des parties simulées des cinq AUTRES saisons ; "" : les six, pour toute autre année.
VALEUR_EFFECTIF = {"2020-21": [3.0, -1.31],
                   "2021-22": [3.84, -1.57],
                   "2022-23": [2.2, -1.95],
                   "2023-24": [2.53, -1.47],
                   "2024-25": [3.1, -1.69],
                   "2025-26": [1.97, -1.55],
                   "": [2.78, -1.62]}
ECART_PLAN = 2e-3                   # précision du plan, en part de l'objectif
DOMINE = 2                          # joueurs meilleurs et moins chers qui font oublier un candidat
VOISINS = 15                        # joueurs gardés en plus de ceux du plan en fractions
MAX_TRANSFERTS = regles.MAX_TRANSFERTS + 2

# ============================================================= 2. PRÉVISIONS ====

BASES = ("minutes", "points", "titulaire", "menace", "creation", "bps", "bonus", "xg", "xa",
         "buts", "passes", "arrets", "jaunes")
# Poids d'une cote et d'un xG face à un score, demi-vie en journées, poids de l'a priori.
POIDS_COTE, POIDS_XG, DEMI_VIE, PRIOR_CLUB = 12.0, 1.5, 12.0, 20.0
PRIX_MOYEN = np.array([1, 47, 47, 62, 68.0])           # simple unité, par poste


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


# Les seules colonnes qui dépendent de la force des clubs : remplies après coup, car l'a priori
# des clubs change selon la saison retirée. Tout le reste est calculé une fois pour toutes.
COLONNES_CLUB = ("club_att", "club_def", "buts_pour", "buts_contre", "sans_encaisser")


def dossier_clubs(vue, gws, avec_xg):
    """Tout ce qu'il faut pour ajuster les clubs plus tard, une fois l'a priori connu."""
    clubs, X = description_clubs(vue)
    return clubs, X, observations(vue, avec_xg), marche.buts_attendus(vue.saison, vue.gw), \
        [(g == vue.gw, list(vue.calendrier.get(g, ()))) for g in gws]


def matchs_clubs(dossier, a_priori):
    """{(club, rang de la journée): COLONNES_CLUB}, moyenne des matchs du jour."""
    clubs, X, R, cotes, jours = dossier
    b = ajuster_clubs(clubs, R, X @ a_priori)
    n, pos = len(clubs), {c: k for k, c in enumerate(clubs)}
    out = {}
    for h, (premier, matchs) in enumerate(jours):
        L = {}
        for d, e in matchs:
            if premier and (d, e) in cotes:
                x, y = cotes[d, e]
            else:
                x = np.exp(b[-2] + b[-1] + b[pos[d]] + b[n + pos[e]])
                y = np.exp(b[-2] + b[pos[e]] + b[n + pos[d]])
            L.setdefault(d, []).append((x, y, np.exp(-y)))
            L.setdefault(e, []).append((y, x, np.exp(-x)))
        for c, z in L.items():
            out[c, h] = (b[pos[c]], b[n + pos[c]], *np.mean(z, 0))
    return out


def remplir_clubs(X, noms, lieux, dossier, a_priori):
    """Écrit COLONNES_CLUB dans X ; `lieux` : (club, rang de la journée) de chaque ligne."""
    t = matchs_clubs(dossier, a_priori)
    code = lieux[:, 0] * HORIZON + lieux[:, 1]
    cles, place = np.unique(code, return_inverse=True)
    X[:, [noms.index(c) for c in COLONNES_CLUB]] = np.array([t[divmod(int(k), HORIZON)] for k in cles])[place]


def bilan(nom_saison):
    """Ce qu'une saison finie apprend, sans modèle : clubs (description d'août, force réelle),
    puis buts et passes par match plein selon le poste, rapportés au prix."""
    s = guichet.charger(nom_saison)
    clubs, X = description_clubs(s.vue(s.gws[0]))
    fin = s.vue(s.gws[-1])
    b, n = ajuster_clubs(clubs, observations(fin, journees_xg(fin)), np.zeros((len(clubs), 2)), 2.0, 1e6), len(clubs)
    note = np.zeros((5, 4))
    for jour in s.lignes.values():
        for i, l in jour.items():
            p = s.postes[i]
            c, m = l["prix"] / PRIX_MOYEN[p], l["minutes"] / 90
            note[p] += l["buts"], m * c ** 2, l["passes"], m * c ** 1.5
    return X, np.column_stack([b[:n] - b[:n].mean(), b[n:2 * n] - b[n:2 * n].mean()]), note


def reperes(noms):
    """(a priori des clubs, buts et passes attendus par poste), sur les saisons `noms` seulement."""
    X, Y, N = zip(*guichet.par_saison(bilan, noms))
    X, Y, N = np.concatenate(X), np.concatenate(Y), np.sum(N, 0)
    A = np.linalg.solve(X.T @ X + np.diag([0.3, 0.3, 0.3, 0.05, 1e-6]), X.T @ Y)
    v = np.zeros((5, 2))
    v[2:] = N[2:, [0, 2]] / N[2:, [1, 3]]
    return A, v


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
    """([(joueur, journée)], X, noms, lieux, dossier des clubs). COLONNES_CLUB restent vides.
    `sans_releve` : comme si l'état des joueurs manquait."""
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
    dossier = dossier_clubs(vue, gws, avec_xg)
    cles, blocs, lieux = [], [], []
    noms = None
    for h, g in enumerate(gws):
        nb, dom = {}, {}
        for d, e in vue.calendrier.get(g, ()):
            nb[d], nb[e] = nb.get(d, 0) + 1, nb.get(e, 0) + 1
            dom[d] = dom.get(d, 0) + 1
        m = np.array([nb.get(k, 0) for k in club], float)
        joue = m > 0
        if not joue.any():
            continue
        v = dict(c, horizon=np.full(n, float(g - vue.gw)), domicile=_div([dom.get(k, 0.0) for k in club], m),
                 presence=P[:, h], nb_matchs=m, **{k: rien for k in COLONNES_CLUB})
        noms = list(v)
        blocs.append(np.column_stack([v[k] for k in noms])[joue])
        lieux.append(np.column_stack([club[joue], np.full(joue.sum(), h)]))
        cles += [(ids[k], g) for k in np.flatnonzero(joue)]
    if not blocs:
        return cles, None, noms, None, dossier
    return cles, np.concatenate(blocs), noms, np.concatenate(lieux), dossier


def _nombre(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return np.nan


def signaux(vue, gws, sans_releve=False):
    """Lignes de `variables`, mêmes joueurs et même ordre : coups de pied arrêtés, prévision
    officielle, histoire des blessures, points laissés par l'adversaire, rotation du club."""
    n = len(vue.joueurs)
    F = np.full((n, 6), np.nan)
    releve = vue.saison in dates.SAISONS and not sans_releve
    etat = dates.etat_joueurs(vue.saison, vue.gw) if releve else None
    if etat:
        avant = [e["joueurs"] for e in (dates.etat_joueurs(vue.saison, g)
                                        for g in range(max(1, vue.gw - 5), vue.gw)) if e]
        limite = dates.deadline(vue.saison, vue.gw)
        touche = lambda f: float((f.get("status") or "a") != "a")           # noqa: E731
        for k, i in enumerate(vue.joueurs):
            f = etat["joueurs"].get(i, {})
            jadis = [touche(e.get(i, {})) for e in avant]
            jours = np.nan
            if f.get("news_added"):
                quand = datetime.fromisoformat(f["news_added"].replace("Z", "+00:00"))
                quand = quand if quand.tzinfo else quand.replace(tzinfo=timezone.utc)
                jours = (limite - quand).total_seconds() / 86400
            F[k] = (_nombre(f.get("corners_and_indirect_freekicks_order")),
                    _nombre(f.get("direct_freekicks_order")), _nombre(f.get("ep_next")), jours,
                    float(any(jadis[-2:]) and not touche(f)), sum(jadis))
    # Points laissés à chaque poste, ramenés vers la moyenne.
    contre = {}
    for m in vue.resultats:
        contre.setdefault((m.gw, m.domicile), []).append(m.exterieur)
        contre.setdefault((m.gw, m.exterieur), []).append(m.domicile)
    cede, tous, onze = {}, {p: [3.0, 1.0] for p in (1, 2, 3, 4)}, {}
    for g in sorted(vue.passe):
        w = 0.95 ** (vue.gw - g)
        for i, l in vue.passe[g].items():
            a, p = contre.get((g, l["club"]), []), vue.poste[i]
            if len(a) == 1 and l["minutes"] >= 45:
                for c in (cede.setdefault((a[0], p), [0.0, 0.0]), tous[p]):
                    c[0] += w * l["points"]
                    c[1] += w
            if l["matchs"] == 1 and l["minutes"] >= 60 and g >= vue.gw - 7:
                onze.setdefault(l["club"], {}).setdefault(g, set()).add(i)
    change = {}
    for c, d in onze.items():
        z = [d[g] for g in sorted(d)]
        change[c] = np.mean([len(a - b) for a, b in zip(z, z[1:])]) if len(z) > 1 else np.nan
    out = []
    for g in gws:
        adv = {}
        for d, e in vue.calendrier.get(g, ()):
            adv.setdefault(d, []).append(e)
            adv.setdefault(e, []).append(d)
        for k, i in enumerate(vue.joueurs):
            c, p = vue.club[i], vue.poste[i]
            if c in adv:
                mu = tous[p][0] / tous[p][1]
                v = [cede.get((a, p), (0.0, 0.0)) for a in adv[c]]
                out.append([*F[k], np.mean([(x + 40 * mu) / (y + 40) for x, y in v]) - mu,
                            change.get(c, np.nan)])
    return np.array(out).reshape(-1, 8)


NOMS_TITULAIRE = ("tt_dispo", "tt_dispo_n", "tt_avant_absence", "tt_reste", "tt_rang", "tt_marge", "tt_places",
        "tt_rivaux_absents", "tt_nouveau_rival", "tt_nouveau", "tt_depuis_retour", "tt_absences",
        "tt_repos", "tt_suivant", "tt_enchaine", "tt_prec", "tt_melange", "tt_entre_tot", "tt_sorties", "tt_prix_club")


def titulaire(vue, sans_releve=False):
    """Une ligne par joueur : son vrai statut (matchs commencés quand il était disponible), sa place
    face aux concurrents valides de son poste, son retour de blessure daté, le rythme du calendrier."""
    ids = vue.joueurs
    n, pos = len(ids), {i: k for k, i in enumerate(ids)}
    gs = sorted(vue.passe)
    T = len(gs)
    poste = np.array([vue.poste[i] for i in ids])
    club = np.array([vue.club[i] for i in ids])
    prix = np.array([vue.prix[i] for i in ids], float)
    groupe = club * 10 + poste
    releve = vue.saison in dates.SAISONS and not sans_releve
    N, tit, mn = np.zeros((T, n)), np.zeros((T, n)), np.zeros((T, n))
    absent = np.zeros((T, n), bool)          # annoncé forfait ou douteux ce jour-là
    vu = np.zeros((T, n), bool)
    for t, g in enumerate(gs):
        for i, l in vue.passe[g].items():
            k = pos[i]
            if l["club"] != club[k]:
                continue                     # titulaire ailleurs : ne dit rien d'ici
            vu[t, k] = True
            N[t, k], mn[t, k] = l["matchs"], l["minutes"]
            tit[t, k] = l["titulaire"] if l["a_xg"] and (vue.saison, g > 16) != ("2022-23", False) \
                else min(l["matchs"], l["minutes"] // 60)
        e = dates.etat_joueurs(vue.saison, g) if releve else None
        if e:
            for i, f in e["joueurs"].items():
                if i in pos and (f.get("status") or "a") != "a":
                    c = f.get("chance_of_playing_next_round")
                    absent[t, pos[i]] = c is None or c <= 50
    e = dates.etat_joueurs(vue.saison, vue.gw) if releve else None
    fiche = [(e["joueurs"].get(i) or {}) if e else {} for i in ids]
    touche = np.array([(f.get("status") or "a") != "a" for f in fiche], bool)
    age = np.arange(T - 1, -1, -1)[:, None] if T else np.zeros((0, 1))
    # Part de matchs commencés quand il était disponible : son vrai statut.
    ok = (N > 0) & ~(absent & (mn == 0))
    w = 0.85 ** age
    prec = np.array([(vue.saison_precedente.get(i) or {}).get("titulaire", 0.0) / 38 for i in ids])
    den = (w * N * ok).sum(0)
    statut = ((w * tit * ok).sum(0) + 1.0 * prec) / (den + 1.0)
    F = {"tt_dispo": statut, "tt_dispo_n": den, "tt_prec": prec}
    # Son statut juste avant sa dernière absence d'au moins un match.
    avant, retour, absences = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n)
    for k in range(n):
        j = np.flatnonzero(N[:, k] > 0)
        a = (absent[j, k] & (mn[j, k] == 0))
        absences[k] = a.sum()
        if a.any():
            d = np.flatnonzero(a)[-1]
            retour[k] = len(j) - 1 - d
            while d >= 0 and a[d]:
                d -= 1
            if d >= 0:
                z = j[max(0, d - 4):d + 1]
                avant[k] = tit[z, k].sum() / N[z, k].sum()
    F["tt_avant_absence"], F["tt_depuis_retour"], F["tt_absences"] = avant, retour, absences
    jours = np.full(n, np.nan)
    if e:
        lim = dates.deadline(vue.saison, vue.gw)
        for k, f in enumerate(fiche):
            m = re.search(r"(?:back|until|return)\D{0,12}(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)",
                          f.get("news") or "")
            if m:
                for an in (lim.year, lim.year + 1):
                    try:
                        q = datetime.strptime(f"{m[1]} {m[2]} {an}", "%d %b %Y").replace(tzinfo=timezone.utc)
                    except ValueError:
                        continue
                    if (q - lim).days > -60:
                        jours[k] = (q - lim).days
                        break
    F["tt_reste"] = jours
    # Concurrence : places du poste dans ce club, rang par statut parmi les disponibles.
    rang, marge, places, vides, neuf = (np.zeros(n) for _ in range(5))
    # Tête d'affiche du club : la part du prix dans son poste.
    dispo = statut * np.where(touche, 0.3, 1.0)
    premiere = np.where(vu.any(0), np.argmax(vu, 0), T) if T else np.zeros(n)
    recent = (T > 3) & (premiere >= T - 3)
    F["tt_nouveau"] = recent.astype(float)
    haut = np.zeros(n)
    for g in np.unique(groupe):
        k = np.flatnonzero(groupe == g)
        nm = (0.85 ** age * N[:, k].max(1, keepdims=True)).sum()
        pl = ((0.85 ** age * tit[:, k]).sum() / nm) if nm else {1: 1, 2: 4, 3: 4, 4: 1.5}[int(g % 10)]
        o = k[np.argsort(-(dispo[k] + 1e-4 * prix[k]), kind="stable")]
        rang[o] = np.arange(len(o))
        cumul = np.cumsum(dispo[o])
        marge[o], places[k] = pl - (cumul - dispo[o]), pl
        vides[k] = (statut[k] * touche[k]).sum() - statut[k] * touche[k]
        for a in k:
            neuf[a] = (recent[k] & (prix[k] >= prix[a]) & (k != a)).sum()
        haut[k] = prix[k] / np.sort(prix[k])[::-1][:3].mean()
    F.update(tt_rang=rang, tt_marge=marge, tt_places=places, tt_rivaux_absents=vides, tt_nouveau_rival=neuf,
             tt_prix_club=haut)
    F["tt_melange"] = np.minimum(1.2, np.maximum(0, marge)) * statut
    F["tt_entre_tot"] = _div((w * ((tit == 0) & (mn > 0) & ok)).sum(0), den)
    F["tt_sorties"] = _div((w * tit * np.clip(90 - mn, 0, 90)).sum(0), (w * tit).sum(0))
    # Le rythme : jours avant et après, matchs des dix prochains jours.
    d0 = dates.deadline(vue.saison, vue.gw)
    try:
        repos = (d0 - dates.deadline(vue.saison, vue.gw - 1)).total_seconds() / 86400
    except KeyError:
        repos = 60.0
    F["tt_repos"] = np.full(n, min(repos, 20.0))
    d = [(d0 - dates.deadline(vue.saison, g)).total_seconds() / 86400 for g in gs]
    F["tt_suivant"] = np.full(n, d[-2] - d[-1] if T > 1 else 7.0)
    F["tt_enchaine"] = np.full(n, float(sum(x < 15 for x in d)))
    return np.column_stack([F[c] for c in NOMS_TITULAIRE])


def talent(X, noms, par_match):
    """Notes par 90 minutes ramenées vers l'a priori (prix, poste, saison passée), puis
    multipliées par l'adversaire et le temps de jeu : ce qu'un modèle additif ne voit pas."""
    f = lambda c: X[:, noms.index(c)]                                       # noqa: E731
    z = lambda c: np.nan_to_num(f(c))                                       # noqa: E731
    p = f("poste").astype(int)
    cher = f("prix") / PRIX_MOYEN[p]
    joues = np.minimum(z("matchs_vus"), 16) * z("minutes_0.94") / 90
    avant = 0.25 * z("prec_minutes") / 90
    xg = np.where(np.isnan(f("xg90")), 0.5 * z("buts90") + 0.5 * z("menace90") / 110,
                  0.75 * z("xg90") + 0.25 * z("buts90"))
    xa = np.where(np.isnan(f("xa90")), 0.4 * z("passes90") + 0.6 * z("creation90") / 105,
                  z("xa90") + 0.15 * z("passes90"))
    note_but = (joues * xg + avant * z("prec_xg90")
                + 6 * par_match[p, 0] * cher ** 2) / (joues + avant + 6)
    note_passe = (joues * xa + avant * z("prec_xa90")
                  + 6 * par_match[p, 1] * cher ** 1.5) / (joues + avant + 6)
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
# Mélange de l'essai 10, arbres à signaux, réseaux : trois familles, les réseaux en tête.
POIDS_FAMILLES = (1, 1, 2)
GARDE_CHANCE = 0.3                       # part du but ou de la passe réels gardée dans la cible
PART_CS = 0.6                            # part du match sans but remplacée par sa probabilité


def exemples(nom_saison):
    """Une saison d'entraînement, a priori des clubs non appliqué. Sorties : voir `completer`."""
    s = guichet.charger(nom_saison)
    but = {1: 6, 2: 6, 3: 5, 4: 4}
    sans = {1: 4, 2: 4, 3: 1, 4: 0}
    encaisse = {}
    for m in s.matchs:
        encaisse.setdefault((m.gw, m.domicile), []).append(m.buts_ext == 0)
        encaisse.setdefault((m.gw, m.exterieur), []).append(m.buts_dom == 0)
    xg_connus = {g for g, j in s.lignes.items()
                 if any(l["a_xg"] for l in j.values()) and sum(l["xg"] for l in j.values()) > 0}
    Xs, Ss, Fs, zeros, ys, zs, soixante, joue, dossiers, lieux = [], [], [], [], [], [], [], [], [], []
    for gw in s.gws:
        vue = s.vue(gw)
        gws = [g for g in range(gw, gw + HORIZON) if g in s.lignes]
        # Une journée sur cinq sans relevé : le modèle apprend aussi à s'en passer.
        cles, X, noms, ou, dossier = variables(vue, gws, sans_releve=gw % 5 == 3)
        k = {c: noms.index(c) for c in ("minutes_0.94", "part", "journee")}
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
            c = PART_CS * sans[p] * (l["minutes"] >= 60 * n)
            zeros.append(c)                     # z + c × chance de ne pas encaisser : voir `completer`
            z -= c * np.mean(encaisse[g, vue.club[i]])
            garde.append(r)
            ys.append(y)
            zs.append(z)
            soixante.append(l["minutes"] >= 60 * n)
            joue.append(l["minutes"] > 0)
        Xs.append(X[garde].astype(np.float32))
        Ss.append(signaux(vue, gws, sans_releve=gw % 5 == 3)[garde].astype(np.float32))
        rang_joueur = {i: r for r, i in enumerate(vue.joueurs)}
        Fs.append(titulaire(vue, gw % 5 == 3)[[rang_joueur[cles[r][0]] for r in garde]].astype(np.float32))
        lieux.append(ou[garde])
        dossiers.append(dossier)
    return (Xs, Ss, np.concatenate(Fs), noms, lieux, dossiers, np.array(zeros), np.array(ys), np.array(zs),
            np.array(soixante), np.array(joue))


def completer(exemple, a_priori, par_match):
    """(X, statut, points, points sans chance, a joué 60 min, a joué) : la saison, clubs compris."""
    Xs, Ss, F, noms, lieux, dossiers, zeros, y, z, soixante, joue = exemple
    for X, ou, dossier in zip(Xs, lieux, dossiers):
        remplir_clubs(X, noms, ou, dossier, a_priori)
    X = np.concatenate(Xs)
    z = z + zeros * X[:, noms.index("sans_encaisser")]
    return (np.column_stack([X, talent(X, noms, par_match), np.concatenate(Ss), foule(X, noms)]).astype(np.float32),
            F, y, z, soixante, joue)


class Lineaire:
    """Régression ridge : trous remplis par la moyenne, colonnes réduites. Par paquets, en
    float64 : le résultat ne dépend pas de la place en mémoire."""

    def __init__(self, X, y, pas=50000):
        self.trou = np.nan_to_num(np.nanmean(X, 0, dtype=np.float64))
        p = X.shape[1]
        G, b, s = np.zeros((p, p)), np.zeros(p), np.zeros(p)
        for k in range(0, len(X), pas):
            Z = self._remplir(X[k:k + pas])
            G += Z.T @ Z
            b += Z.T @ y[k:k + pas]
            s += Z.sum(0)
        n = len(X)
        self.m, self.base = s / n, y.mean()
        G = G / n - np.outer(self.m, self.m)
        self.e = np.sqrt(np.maximum(np.diag(G), 0)) + 1e-9
        G = G / np.outer(self.e, self.e) + np.eye(p) * 100.0 / n
        self.w = np.linalg.solve(G, (b / n - self.m * self.base) / self.e)

    def _remplir(self, X):
        return np.where(np.isnan(X), self.trou, X).astype(np.float64)

    def predict(self, X):
        return self.base + ((self._remplir(X) - self.m) / self.e) @ self.w


def foule(X, noms):
    """Achats et possession redressés : quelques joueurs concentrent presque tout."""
    f = lambda c: np.nan_to_num(X[:, noms.index(c)])                        # noqa: E731
    racine = lambda x: np.sign(x) * np.sqrt(np.abs(x))                      # noqa: E731
    jour, temps = 1.0 * (f("horizon") == 0), f("minutes_0.8") / 90
    achats, elan, part = racine(f("part_achats")), racine(f("elan")), racine(f("part"))
    return np.column_stack(
        [achats, elan, part, achats * jour, elan * jour, part * jour, part * f("buts_pour"),
         part * f("sans_encaisser") * (f("poste") <= 2), np.log1p(f("achats_relatifs") * 20),
         np.log1p(f("ventes_relatives") * 20), part * temps, achats * temps]
        + [f("poste") == p for p in (1, 2, 3, 4)])


class Neurones:
    """Plusieurs petits réseaux : des courbes et des croisements, sans les marches des arbres."""

    # (couches, cible sans chance ?, graine)
    FORMES = [((32,), True, g) for g in range(4)] + [((32, 16), True, g) for g in (4, 5, 6)] + \
             [((32,), False, g) for g in (7, 8)]

    def __init__(self, X, y, z):
        self.trou = np.nan_to_num(np.nanmean(X, 0, dtype=np.float64))
        Z = np.where(np.isnan(X), self.trou, X)
        self.m, self.e = Z.mean(0, dtype=np.float64), Z.std(0, dtype=np.float64) + 1e-9
        self.reseaux = []
        for couches, sans_chance, g in self.FORMES:
            k = np.random.default_rng(g).permutation(len(X))[:200000]
            r = MLPRegressor(hidden_layer_sizes=couches, alpha=3.0, batch_size=512,
                             learning_rate_init=5e-4, max_iter=6, random_state=g)
            with warnings.catch_warnings():              # six passages suffisent, exprès
                warnings.simplefilter("ignore")
                self.reseaux.append(r.fit(self._reduire(X[k]), (z if sans_chance else y)[k]))

    def _reduire(self, X):
        return np.clip((np.where(np.isnan(X), self.trou, X) - self.m) / self.e, -5, 5).astype(np.float64)

    def predict(self, X):
        Z = self._reduire(X)
        return np.mean([r.predict(Z) for r in self.reseaux], axis=0)


def arbres(X, y, tours, feuilles=24, pas=0.04, mini=100, graine=0, but="l2", part=0.3):
    """Appris sur une part des lignes : les cinq horizons d'un joueur se répètent, trois
    lignes sur dix donnent la même erreur, quatre fois plus vite."""
    k = np.sort(np.random.default_rng(graine).permutation(len(X))[:int(part * len(X))])
    return lgb.train(dict(
        objective=but, learning_rate=pas, num_leaves=feuilles, min_child_samples=mini, reg_lambda=10,
        feature_fraction=0.4, max_bin=127, seed=graine, deterministic=True, force_col_wise=True,
        num_threads=1, verbose=-1), lgb.Dataset(X[k], y[k]), tours)


class Morceaux:
    """Chances de jouer 60 minutes ou d'entrer, fois les points attendus dans chaque cas."""

    def __init__(self, X, y, z, soixante, joue):
        self.p60 = [arbres(X, soixante, 250, pas=0.05, but="binary"),
                    arbres(X, soixante, 350, 12, 0.05, graine=1, but="binary")]
        self.p1 = arbres(X, joue, 250, pas=0.05, graine=2, but="binary")
        entre = joue & ~soixante
        self.entre = arbres(X[entre], z[entre], 80, graine=3, part=0.8)
        X, y, z = X[soixante], y[soixante], z[soixante]
        self.plein = [arbres(X, z, 200, graine=4, part=0.5), Lineaire(X, y)]

    def predict(self, X):
        p60 = self.soixante = np.mean([m.predict(X) for m in self.p60], axis=0)
        p1 = self.entree = np.maximum(self.p1.predict(X), p60)      # gardé : chance d'entrer en jeu
        return (p60 * np.mean([m.predict(X) for m in self.plein], axis=0)
                + (p1 - p60) * self.entre.predict(X))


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


# ------------------------------------------------------- le match, joué des milliers de fois ----

TIRAGES_MATCH = 2000
POIDS_MATCH = 0.33                       # sa part dans la prévision ; le reste au mélange des modèles
BPS_BUT = np.array([0, 12, 12, 18, 24])
FOND_BPS = np.array([0, 16, 15, 12, 10])                # bps d'un match plein, par poste


def simuler_match(ld, le, J, r):
    """Points moyens de chaque joueur d'un match dont on attend `ld` et `le` buts.
    J : camp, poste, chances de jouer 60 minutes et d'entrer, minutes d'un titulaire, buts et passes
    par 90, arrêts, jaunes, bps de fond. Les buts d'un club se partagent entre ceux qui sont sur le terrain."""
    camp, po, p60, p1, mt, nb, na, sv, ja, bf = J.T
    n, camp, po, sims = len(J), camp.astype(int), po.astype(int), TIRAGES_MATCH
    u = r.random((sims, n))
    mn = np.where(u < p60, mt, np.where(u < p1, 22.0, 0.0)) / 90
    present, plein = mn > 0, u < p60
    buts = np.stack([r.poisson(ld, sims), r.poisson(le, sims)], 1)
    G, A = np.zeros((sims, n)), np.zeros((sims, n))
    for c in (0, 1):
        ici = np.flatnonzero(camp == c)
        wg, wa = np.cumsum(mn[:, ici] * nb[ici], 1), np.cumsum(mn[:, ici] * na[ici], 1)
        for k in range(int(buts[:, c].max())):
            s = np.flatnonzero(buts[:, c] > k)
            for w, M, part in ((wg, G, 0.97), (wa, A, 0.86)):   # contre son camp ; but sans passe comptée
                v = r.random(len(s)) / part
                ok = v < 1
                q = (w[s] < (v * w[s, -1])[:, None]).sum(1).clip(max=len(ici) - 1)
                np.add.at(M, (s[ok], ici[q[ok]]), 1)
    contre = buts[:, 1 - camp]
    blanc = plein * (contre == 0)
    arrets = r.poisson(np.clip(sv * (0.5 + 0.5 * np.array([le, ld])[camp] / 1.35), 0, 9) * mn)
    bps = (bf * mn + G * BPS_BUT[po] + 9 * A + 12 * blanc * (po <= 2)
           + r.normal(0, 6, (sims, n))) * present - 99 * ~present
    ordre, bonus = np.argsort(-bps, 1, kind="stable")[:, :3], np.zeros((sims, n))
    for k in range(3):
        bonus[np.arange(sims), ordre[:, k]] = 3 - k
    pts = (present * 1.0 + plein + G * np.array([0, 10, 6, 5, 4])[po] + 3 * A + blanc * np.array([0, 4, 4, 1, 0])[po]
           - (contre * np.minimum(mn, 1)).astype(int) // 2 * (po <= 2) * plein + arrets // 3 - ja * mn + bonus)
    return pts.mean(0)


def points_par_match(X, noms, notes, lieux, dossier, a_priori, p60, p1, gw):
    """Points attendus de chaque ligne de `variables`, tous matchs de la journée joués et additionnés."""
    z = lambda c: np.nan_to_num(X[:, noms.index(c)].astype(float))          # noqa: E731
    po, p1 = z("poste").astype(int), np.maximum(p1, p60)
    vus = z("matchs_vus") * z("minutes_0.94") / 90
    fond = (vus * z("bps90") + 6 * FOND_BPS[po]) / (vus + 6) - BPS_BUT[po] * notes[:, 0] - 9 * notes[:, 1] \
        - 12 * z("sans_encaisser") * (po <= 2)
    arrets = np.where(po == 1, (z("matchs_vus") * z("arrets90") + 18) / (z("matchs_vus") + 6), 0)
    J = np.column_stack([0 * p60, po, p60, p1, np.clip(z("minutes_titulaire"), 60, 90), notes[:, 0], notes[:, 1],
                         arrets, np.clip(z("jaunes90"), 0.05, 0.35), np.clip(fond, 2, 22)])
    clubs, D, R, cotes, jours = dossier
    b, n, pos = ajuster_clubs(clubs, R, D @ a_priori), len(clubs), {c: k for k, c in enumerate(clubs)}
    out = np.zeros(len(X))
    for h, (premier, matchs) in enumerate(jours):
        r = np.random.default_rng([gw, h])
        ici = np.flatnonzero((lieux[:, 1] == h) & (p1 > 0.04))
        for d, e in matchs:
            x, y = cotes[d, e] if premier and (d, e) in cotes else (
                np.exp(b[-2] + b[-1] + b[pos[d]] + b[n + pos[e]]), np.exp(b[-2] + b[pos[e]] + b[n + pos[d]]))
            q = ici[(lieux[ici, 0] == d) | (lieux[ici, 0] == e)]
            j = J[q]
            j[:, 0] = lieux[q, 0] == e
            if 0 < j[:, 0].sum() < len(q):
                out[q] += simuler_match(x, y, j, r)
    return out


class Previsions:
    """{joueur: [points attendus par journée]}, calculé une fois pour toutes les parties."""

    def __init__(self, saison):
        noms = [s for s in SAISONS_ENTRAINEMENT if s != saison.nom]
        self.reperes = reperes(noms)
        X, F, y, z, soixante, joue = (np.concatenate(x) for x in zip(
            *(completer(e, *self.reperes) for e in guichet.par_saison(exemples, noms))))
        self.neurones = Neurones(np.column_stack([X, F]), y, z)
        self.signaux = [arbres(X[:, :-16], z, 250, f, graine=g) for f, g in ((24, 6), (24, 7), (10, 8))]
        X = X[:, :-24]                   # sans les signaux ni la foule redressée
        # Deux façons de prévoir, qui se trompent autrement : par morceaux, ou d'un bloc.
        self.morceaux = Morceaux(X, y, z, soixante, joue)
        self.directs = [arbres(X, z, 300, graine=5), Lineaire(X, y)]
        self.deja, self.entrees = {}, {}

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
        cles, X, noms, lieux, dossier = variables(vue, gws)
        out = {i: np.zeros(len(gws)) for i in vue.joueurs}
        if not cles:
            return out
        remplir_clubs(X, noms, lieux, dossier, self.reperes[0])
        tout = np.column_stack([X, talent(X, noms, self.reperes[1]), signaux(vue, gws), foule(X, noms)]).astype(np.float32)
        rang_joueur = {i: r for r, i in enumerate(vue.joueurs)}
        statut = titulaire(vue)[[rang_joueur[i] for i, _ in cles]].astype(np.float32)
        present = X[:, noms.index("presence")]
        present = np.where(np.isnan(present), 1.0, present) if BLESSES else np.ones(len(X))
        base = tout[:, :-24]
        # Les morceaux ont déjà appris l'effet d'une annonce ; les autres la reçoivent ici.
        ancien = np.average([self.morceaux.predict(base), *(f.predict(base) * present for f in self.directs)],
                            axis=0, weights=POIDS_MODELES)
        signes = np.mean([f.predict(tout[:, :-16]) for f in self.signaux], axis=0) * present
        p = np.average([ancien, signes, self.neurones.predict(np.column_stack([tout, statut])) * present], axis=0,
                       weights=POIDS_FAMILLES) * X[:, noms.index("nb_matchs")]
        seul = points_par_match(X, noms, tout[:, len(noms):len(noms) + 2].astype(float), lieux, dossier,
                                self.reperes[0], self.morceaux.soixante, self.morceaux.entree, vue.gw)
        for k in (1, 2, 3, 4):           # même niveau moyen que le mélange : il classe, il ne favorise aucun poste
            du = X[:, noms.index("poste")] == k
            vus = du & (p > 2)
            if vus.sum() > 5:
                seul[du] = np.where(seul[du] > 0, seul[du] + p[vus].mean() - seul[vus].mean(), 0)
        p = (1 - POIDS_MATCH) * p + POIDS_MATCH * seul
        place = {g: k for k, g in enumerate(gws)}
        for (i, g), x in zip(cles, p):
            out[i][place[g]] = x
        jouer = self.entrees[vue.gw] = {i: np.zeros(len(gws)) for i in vue.joueurs}
        for (i, g), x, m in zip(cles, self.morceaux.entree, X[:, noms.index("nb_matchs")]):
            jouer[i][place[g]] = 1 - (1 - x) ** m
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
        self.prevus, self.gws = plan_jokers(vue.calendrier, vue.gw, etat.jokers), gws
        joker = self.prevus.get(vue.gw)
        if joker == "freehit":                     # l'équipe ne sert qu'une journée
            ep = {i: v[:1] for i, v in ep.items()}
        # Une seule journée devant soi (free hit, J38) : rien à planifier.
        choisir = self.plan_transferts if len(next(iter(ep.values()))) > 1 else self.choisir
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
        entree = np.array([self.previsions.entrees[vue.gw][i] for i in ids])
        populaire, absent_long = VALEUR_EFFECTIF.get(vue.saison, VALEUR_EFFECTIF[""])
        managers = sum(vue.selection.values()) / 15 or 1.0
        reste = min(5, max(0, 38 - self.gws[-1])) / 5          # journées après le plan, sur cinq
        apres = reste * (populaire * np.sqrt(np.array([vue.selection[i] for i in ids]) / managers)
                         + absent_long * (E[:, -1] < 1))
        for t in range(T):
            a = ACTUALISATION ** t
            e = E[:, t] * a
            prevu = joker if t == 0 else self.prevus.get(self.gws[t])
            if t and prevu == "freehit":            # une autre équipe jouera
                e = 0 * e
            banc = 1.0 if prevu == "bboost" else POIDS_BANC
            # À effectif entier, le meilleur onze sort entier : seul l'effectif du jour l'impose.
            S = variable(1e-7 * N - banc * e - (apres * a if t == T - 1 else 0), ent=int(t == 0))
            # Un titulaire absent est remplacé, un capitaine absent l'est par son vice : à points
            # prévus égaux, celui qui joue moins sûrement rapporte donc un peu plus.
            absent = (1 - entree[:, t]) * a * (prevu != "freehit" or not t)
            X = variable(-(1 - banc) * e - RELAIS * absent * (prevu != "bboost"))
            contrainte([(X, N, 1), (S, N, -1)], -1, 0, n)
            # Le brassard : nos joueurs et les mieux prévus de la semaine suffisent.
            tete = np.flatnonzero((possede > 0) | (np.argsort(np.argsort(-e)) < 12))
            C = variable(-(e + RELAIS_BRASSARD * absent)[tete] * (2 if prevu == "3xc" else 1))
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
