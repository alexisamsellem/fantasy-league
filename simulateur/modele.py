# -*- coding: utf-8 -*-
"""Modèle de prévision entraîné sur les saisons passées (étape 2).

Une ligne d'entraînement = un joueur, une date, un horizon. La cible est le
nombre de points par match. Les variables ne viennent que de la `Vue`, donc de
ce qui était connu avant la deadline.

Une saison n'est jamais prévue par un modèle qui l'a vue à l'entraînement."""

import hashlib
import os
import pickle
from pathlib import Path

import numpy as np

from . import donnees

HORIZON = 5
MATCHS_PRIOR = 15.0                 # même dosage que le conseiller (A14)
MEMOIRES = (0.55, 0.80, 0.94)       # oubli rapide, moyen, lent
CACHE = Path("data/simulateur/modeles")

BASES = ("minutes", "points", "titulaire", "menace", "creation", "bps", "bonus", "xg", "xa")
FOULE = ("part", "part_achats", "elan", "ventes_relatives", "rang_part")
NOMS = (["poste", "prix", "hausse", "journee", "horizon", "domicile", "force_att",
         "force_def", "adv_att", "adv_def", "dernier_minutes", "avant_dernier_minutes",
         "matchs_vus", "prec_minutes", "prec_points90", "prec_xg90", "prec_xa90",
         "prec_bonus90", "rang_prix"]
        + [f"{b}_{m}" for m in MEMOIRES for b in ("minutes", "points", "titulaire")]
        + [f"{b}90" for b in BASES if b not in ("minutes", "titulaire")]
        + list(FOULE))


def _forces(vue):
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
        a0, d0 = (b[0] / b[2] / mp, b[1] / b[2] / mc) if b else (0.82, 1.18)
        out[c] = ((p / moy + MATCHS_PRIOR * a0) / (n + MATCHS_PRIOR),
                  (k / moy + MATCHS_PRIOR * d0) / (n + MATCHS_PRIOR))
    return out


def _rang(valeurs, groupes):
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

    cols = {}
    prix = np.array([vue.prix[i] for i in ids], float)
    poste = np.array([vue.poste[i] for i in ids])
    club = np.array([vue.club[i] for i in ids])
    cols["poste"], cols["prix"], cols["hausse"] = poste, prix, prix - premier_prix
    cols["journee"] = np.full(n, vue.gw)
    cols["rang_prix"] = _rang(prix, club * 10 + poste)

    matchs = np.nan_to_num(M[:, :, -1])
    cols["matchs_vus"] = matchs.sum(0)
    for m in MEMOIRES:
        w = m ** np.arange(len(passees) - 1, -1, -1)[:, None] if passees else np.zeros((0, 1))
        den = (w * matchs).sum(0)
        for b in ("minutes", "points", "titulaire"):
            num = (w * np.nan_to_num(M[:, :, BASES.index(b)])).sum(0)
            cols[f"{b}_{m}"] = np.divide(num, den, out=np.full(n, np.nan), where=den > 0)
    w = MEMOIRES[-1] ** np.arange(len(passees) - 1, -1, -1)[:, None] if passees else np.zeros((0, 1))
    mn = (w * np.nan_to_num(M[:, :, 0])).sum(0)
    for b in BASES:
        if b in ("minutes", "titulaire"):
            continue
        v = M[:, :, BASES.index(b)]
        connu = ~np.isnan(v).all(0) if passees else np.zeros(n, bool)
        # Ramené vers zéro sous 90 minutes jouées : un but en 5 minutes n'est
        # pas 18 buts par match.
        cols[f"{b}90"] = np.where(connu, 90 * (w * np.nan_to_num(v)).sum(0) / (mn + 90), np.nan)
    for nom, r in (("dernier_minutes", 1), ("avant_dernier_minutes", 2)):
        cols[nom] = M[-r, :, 0] if len(passees) >= r else np.full(n, np.nan)

    prec = [vue.saison_precedente.get(i) for i in ids]
    cols["prec_minutes"] = np.array([p["minutes"] if p else np.nan for p in prec])
    for nom, cle in (("points", "points"), ("xg", "xg"), ("xa", "xa"), ("bonus", "bonus")):
        cols[f"prec_{nom}90"] = np.array(
            [90 * p[cle] / (p["minutes"] + 90) if p else np.nan for p in prec])

    sel = np.array([vue.selection[i] for i in ids], float)
    managers = sel.sum() / 15 or 1.0
    achats = np.array([vue.achats.get(i, 0) for i in ids], float)
    ventes = np.array([vue.ventes.get(i, 0) for i in ids], float)
    total = achats.sum()
    cols["part"] = sel / managers
    cols["part_achats"] = achats / total if total else np.full(n, np.nan)
    cols["elan"] = (achats - ventes) / total if total else np.full(n, np.nan)
    cols["ventes_relatives"] = np.where(total > 0, ventes / (sel + ventes + managers * 1e-3), np.nan)
    cols["rang_part"] = _rang(sel, club * 10 + poste)

    f = _forces(vue)
    cles, blocs = [], []
    fixes = {c: v for c, v in cols.items()}
    for h, g in enumerate(gws):
        adv = {c: [] for c in vue.clubs}
        for d, e in vue.calendrier.get(g, ()):
            adv[d].append((e, 1.0))
            adv[e].append((d, 0.0))
        joue = np.array([bool(adv[c]) for c in club], bool)
        if not joue.any():
            continue
        v = dict(fixes)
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


def exemples(saison, horizon=HORIZON):
    """(X, y) : toutes les dates d'une saison, points réels par match."""
    Xs, ys = [], []
    for gw in saison.gws:
        gws = [g for g in range(gw, gw + horizon) if g in saison.lignes]
        cles, X = variables(saison.vue(gw), gws)
        l = [saison.lignes[g].get(i) for i, g in cles]
        ok = np.array([x is not None for x in l])
        Xs.append(X[ok])
        ys.append([x["points"] / x["matchs"] for x in l if x])
    return np.concatenate(Xs), np.concatenate(ys)


def _colonnes(foule):
    return [k for k, c in enumerate(NOMS) if foule or c not in FOULE]


def _estimateur(genre):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    if genre == "lineaire":
        return make_pipeline(SimpleImputer(keep_empty_features=True), StandardScaler(), Ridge(100.0))
    return HistGradientBoostingRegressor(
        max_iter=250, learning_rate=0.05, max_leaf_nodes=24, min_samples_leaf=300,
        l2_regularization=10.0, max_features=0.5, random_state=0)


def entrainer(saisons, genre="arbres", foule=True, horizon=HORIZON):
    paires = [s if isinstance(s, tuple) else exemples(s, horizon) for s in saisons]
    X = np.concatenate([p[0] for p in paires])
    y = np.concatenate([p[1] for p in paires])
    c = _colonnes(foule)
    return {"colonnes": c, "estimateur": _estimateur(genre).fit(X[:, c], y)}


def prevoir(m, vue, gws):
    cles, X = variables(vue, gws)
    out = {i: np.zeros(len(gws)) for i in vue.joueurs}
    if not cles:
        return out
    rang = {g: k for k, g in enumerate(gws)}
    for (i, g), p in zip(cles, m["estimateur"].predict(X[:, m["colonnes"]])):
        out[i][rang[g]] = p * vue.nombre_matchs(i, g)
    return out


def saisons_entrainement(saison, passe_seul=False):
    """Toutes les saisons ouvertes sauf celle qu'on prévoit."""
    return tuple(s for s in donnees.SAISONS
                 if s != saison and (not passe_seul or s < saison))


def _empreinte():
    h = hashlib.sha256()
    for f in ("modele.py", "donnees.py", "empreintes.json"):
        h.update(Path(__file__).with_name(f).read_bytes())
    return h.hexdigest()[:12]


def _garde(nom, calcul):
    """Calcule une fois, relit ensuite. L'empreinte du code invalide le cache."""
    f = CACHE / f"{nom}-{_empreinte()}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    v = calcul()
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(f".{os.getpid()}")
    tmp.write_bytes(pickle.dumps(v))
    tmp.replace(f)
    return v


def exemples_gardes(saison):
    return _garde(f"exemples-{saison}", lambda: exemples(donnees.charger(saison)))


class Modele:
    def __init__(self, nom, genre="arbres", foule=True, passe_seul=False, entraine=None):
        self.nom, self.genre, self.foule = nom, genre, foule
        self.passe_seul, self.impose, self.m = passe_seul, entraine, entraine

    def preparer(self, saison):
        """Entraîne (ou relit) le modèle qui n'a pas vu `saison`."""
        s = saisons_entrainement(saison, self.passe_seul)
        if not s:
            raise ValueError(f"{self.nom} : aucune saison avant {saison}")
        return _garde(f"{self.nom}-{saison}", lambda: entrainer(
            [exemples_gardes(x) for x in s], self.genre, self.foule))

    def commencer(self, saison):
        self.m = self.impose or self.preparer(saison.nom)

    def __call__(self, vue, gws):
        return prevoir(self.m, vue, gws)


class Melange:
    """Moyenne de plusieurs modèles : leurs erreurs se compensent en partie."""

    def __init__(self, nom, *modeles):
        self.nom, self.modeles = nom, modeles

    def commencer(self, saison):
        for m in self.modeles:
            m.commencer(saison)

    def __call__(self, vue, gws):
        p = [m(vue, gws) for m in self.modeles]
        return {i: np.mean([x[i] for x in p], axis=0) for i in vue.joueurs}


MODELES = {m.nom: m for m in (
    Modele("lineaire", genre="lineaire"),
    Modele("arbres"),
    Modele("arbres-sans-foule", foule=False),
    Melange("melange", Modele("lineaire", genre="lineaire"), Modele("arbres")))}
