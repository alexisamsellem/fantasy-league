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
from scipy.optimize import Bounds, LinearConstraint, linear_sum_assignment, milp
from scipy.sparse import coo_array
from sklearn.linear_model import Ridge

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
MAX_TRANSFERTS = regles.MAX_TRANSFERTS + 2

# ============================================================= 2. PRÉVISIONS ====

BASES = ("minutes", "points", "titulaire", "menace", "creation", "bps", "bonus", "xg", "xa",
         "buts", "passes", "arrets", "jaunes")
# Force des clubs : poids d'une cote et d'un xG face à un score, oubli, a priori.
# Force d'un club en août (attaque, défense) selon : buts marqués et encaissés la saison
# d'avant (log), promu, prix de l'effectif (log), constante. Stable d'une saison à l'autre.
A_PRIORI = np.array([[0.23, -0.05], [0.0, 0.27], [-0.16, 0.11], [1.25, -0.80], [0.03, 0.01]])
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


def variables(vue, gws):
    """([(joueur, journée)], X, noms)."""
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
    etat = dates.etat_joueurs(vue.saison, vue.gw) if vue.saison in dates.SAISONS else None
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
        v = dict(c, horizon=np.full(n, float(min(g - vue.gw, HORIZON - 1))), buts_pour=Z[:, 0], buts_contre=Z[:, 1],
                 domicile=Z[:, 2], sans_encaisser=Z[:, 3], presence=P[:, h],
                 nb_matchs=np.array([len(L[k]) for k in club], float))
        noms = list(v)
        blocs.append(np.column_stack([v[k] for k in noms])[joue])
        cles += [(ids[k], g) for k in np.flatnonzero(joue)]
    return cles, (np.concatenate(blocs) if blocs else None), noms


# --- la cible : les points, chance en partie retirée ---

GARDE_CHANCE = 0.3                       # part du but ou de la passe réels gardée dans la cible
PART_CS = 0.6                            # part du match sans but remplacée par sa probabilité


def exemples(nom_saison):
    """(X, points, points sans chance) par match, d'une saison d'entraînement."""
    s = guichet.charger(nom_saison)
    but = {1: 6, 2: 6, 3: 5, 4: 4}
    sans = {1: 4, 2: 4, 3: 1, 4: 0}
    encaisse = {}
    for m in s.matchs:
        encaisse.setdefault((m.gw, m.domicile), []).append(m.buts_ext == 0)
        encaisse.setdefault((m.gw, m.exterieur), []).append(m.buts_dom == 0)
    xg_connus = {g for g, j in s.lignes.items()
                 if any(l["a_xg"] for l in j.values()) and sum(l["xg"] for l in j.values()) > 0}
    Xs, ys, zs = [], [], []
    for gw in s.gws:
        vue = s.vue(gw)
        gws = [g for g in range(gw, gw + HORIZON) if g in s.lignes]
        cles, X, noms = variables(vue, gws)
        k = {c: noms.index(c) for c in ("sans_encaisser", "minutes_0.94", "part", "journee")}
        # Ceux que personne n'achèterait n'apprennent rien d'utile.
        utile = (np.nan_to_num(X[:, k["minutes_0.94"]]) > 0) | (X[:, k["part"]] > 0.003) | (X[:, k["journee"]] <= 2)
        garde = []
        for r, (i, g) in enumerate(cles):
            l = s.lignes[g].get(i) if utile[r] else None
            if l is None:
                continue
            n, p = l["matchs"], vue.poste[i]
            y = l["points"] / n
            if "defense" in l and p > 1:         # règle née en 2025-26 : absente des autres saisons
                a, b, c = l["defense"]
                y -= 2 * (a + b >= 10 * n) if p == 2 else 2 * (a + b + c >= 12 * n)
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
        Xs.append(X[garde])
    return np.concatenate(Xs), np.array(ys), np.array(zs)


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


def arbres(X, y):
    return lgb.train(dict(
        objective="l2", learning_rate=0.04, num_leaves=24, min_child_samples=300, reg_lambda=10,
        feature_fraction=0.5, bagging_fraction=0.7, bagging_freq=1, max_bin=127, seed=0,
        deterministic=True, force_row_wise=True, num_threads=1, verbose=-1), lgb.Dataset(X, y), 300)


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
        X, y, z = (np.concatenate(x) for x in zip(*guichet.par_saison(exemples, noms)))
        # Le linéaire suit les vrais points, les arbres les points sans chance : deux
        # modèles qui se trompent autrement.
        self.modeles = [Lineaire(X, y), arbres(X, z)]
        self.deja, self.reves = {}, {}

    def __call__(self, vue, gws):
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

    def _calculer(self, vue, gws):
        cles, X, noms = variables(vue, gws)
        out = {i: np.zeros(len(gws)) for i in vue.joueurs}
        if not cles:
            return out
        p = np.mean([m.predict(X) for m in self.modeles], axis=0) * X[:, noms.index("nb_matchs")]
        if BLESSES:                      # sans relevé, personne n'est signalé
            present = X[:, noms.index("presence")]
            p = p * np.where(np.isnan(present), 1.0, present)
        place = {g: k for k, g in enumerate(gws)}
        for (i, g), x in zip(cles, p):
            out[i][place[g]] = x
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
# Part d'un écart prévu qui se réalise en points (pente réel / prévu du free hit). Des points
# réels : chaque saison a donc la valeur mesurée sur les cinq AUTRES ; ailleurs, les six réunies.
VRAI_ECART = {"2020-21": 0.70, "2021-22": 0.59, "2022-23": 0.71, "2023-24": 0.80,
              "2024-25": 0.68, "2025-26": 0.75}
VRAI_ECART_AILLEURS = 0.71
# Ce qu'un wildcard récupère des écarts des cinq semaines (régression sur le programme linéaire).
PART_WILDCARD, FIXE_WILDCARD = (0.46, 0.25, 0.21, 0.18, 0.13), 2.4
PREPARE = (0.0, 1.0, 0.85, 0.70, 0.60)     # banc idéal atteint, tant de semaines après un wildcard


def plan_par_valeur(ideales, onze, banc, depuis, disponibles, vrai_ecart):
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
    V, trous = np.zeros((len(jokers), len(gws))), np.zeros(len(gws) + 5)
    # Après la fenêtre, l'équipe sert encore ; après J38, plus rien.
    trous[len(gws):] = ECART_MOYEN if gws[-1] < 38 else 0.0
    for k, g in enumerate(gws):
        cap, ideal, plein = ideales[g]
        a, b = FONTE[min(g - depuis, 4)]
        trous[k] = a * (ideal - onze[g]) + b
        p = min(0.5, 0.1 + 0.1 * (g - depuis))          # le temps de préparer son banc
        v = {"3xc": cap, "bboost": p * plein + (1 - p) * banc[g], "freehit": vrai_ecart * trous[k]}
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
            utiles = min(5, 39 - gws[w])                # semaines qui restent à l'équipe
            fixe = vrai_ecart * (FIXE_WILDCARD * utiles / 5 + np.dot(PART_WILDCARD, trous[w:w + 5]))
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
        plan = self.planifier(vue, etat)
        joker = plan.get(vue.gw)
        self.a_venir = [plan.get(g) for g in gws]       # ce que l'effectif doit préparer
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
        return plan_par_valeur(self.previsions.ideales(vue), onze, banc, vue.gw, etat.jokers,
                               VRAI_ECART.get(vue.saison, VRAI_ECART_AILLEURS))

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
