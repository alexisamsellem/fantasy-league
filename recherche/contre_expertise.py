# -*- coding: utf-8 -*-
"""Contre-expertise du diagnostic : le plafond de 2600 est-il bien calculé ? Mesure, aucun essai.

    OMP_NUM_THREADS=1 python3 -m recherche.contre_expertise mesurer NOM...
    OMP_NUM_THREADS=1 python3 -m recherche.contre_expertise rejouer NOM...

Presque tout ici regarde l'avenir exprès : rien ne peut servir dans un essai. Un seul
processus. Lit les tables de `recherche.diagnostic` ; écrit dans data/recherche/contre-expertise/."""

import os
import pickle
import sys
import time

for _b in ("OMP", "OPENBLAS", "MKL"):
    os.environ.setdefault(f"{_b}_NUM_THREADS", "1")

import numpy as np

from recherche import diagnostic as D
from simulateur import regles
from simulateur.classement import intervalle
from simulateur.partie import jouer

SORTIE = D.RACINE / "data/recherche/contre-expertise"
SAISONS = D.SAISONS
H = D.H


def garde(nom, calcul):
    f = SORTIE / f"{nom}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    v = calcul()
    f.parent.mkdir(parents=True, exist_ok=True)
    t = f.with_suffix(f".{os.getpid()}")
    t.write_bytes(pickle.dumps(v, protocol=5))
    t.replace(f)
    return v


# ---------------------------------------------- 1. combien d'erreur n'est PAS du hasard ----

def cubes():
    """{saison: tableaux (journée t, joueur, horizon)} pour les joueurs achetables à t.

    L'idée : la prévision faite en t pour t…t+4 est figée. Si le modèle juge mal le niveau
    d'un joueur, ses erreurs sur DEUX matchs différents vont dans le même sens. La chance
    d'un match, elle, ne se répète pas. Leur covariance mesure donc le niveau mal vu, sans
    le bruit. (Le diagnostic comparait des prévisions REFAITES chaque semaine : elles ont
    déjà digéré l'erreur d'avant, leur covariance est nulle même si le niveau reste mal vu.)"""
    def calcul():
        out = {}
        for nom in SAISONS:
            W, s = D.monde(nom), D.saison(nom)
            adv = {}
            for z in s.matchs:
                adv.setdefault((z.gw, z.domicile), []).append(z.exterieur)
                adv.setdefault((z.gw, z.exterieur), []).append(z.domicile)
            forme = (39, 1000, H)
            C = {k: np.full(forme, np.nan) for k in ("E", "Y", "mu", "MIN", "p2", "adv")}
            C["prix"], C["poste"], C["club"] = (np.full(forme[:2], np.nan) for _ in range(3))
            C["niveau"] = np.full(forme[:2], np.nan)         # note par match, même semaine
            for t, w in W.items():
                tot = w["E"].sum(1)
                bon = np.zeros(len(tot), bool)
                bon[np.argsort(-w["part"])[:150]] = True
                bon[np.argsort(-tot)[:150]] = True
                ids = np.array(w["ids"]) % 1000
                et = D.etat_jeu(w["MIN"] / np.maximum(w["n"], 1))
                mu = np.where(et == 0, 0, np.where(et == 1, w["mu1"], w["mu2"]))
                for b, g in enumerate(w["gws"]):
                    k = bon & (w["n"][:, b] == 1)
                    for c, v in (("E", w["E"][:, b]), ("Y", w["Y"][:, b]), ("mu", mu[:, b]),
                                 ("MIN", w["MIN"][:, b]), ("p2", w["P"][:, b, 2] * w["pres"][:, b])):
                        C[c][t, ids[k], g - t] = v[k]
                    C["adv"][t, ids[k], g - t] = [adv[g, c][0] for c in w["club"][k]]
                for c in ("prix", "poste", "club"):
                    C[c][t, ids[bon]] = w[c][bon]
                nb = (w["n"] > 0).sum(1)
                C["niveau"][t, ids] = np.where(nb > 0, (w["E"] / np.maximum(w["n"], 1)).sum(1) / np.maximum(nb, 1), np.nan)
            out[nom] = C
        return out
    return garde("cubes", calcul)


def _centrer(r, k=None):
    """Retire la moyenne de chaque (décision, horizon) : l'effet commun de la journée."""
    r = r.copy()
    if k is not None:
        r[~k] = np.nan
    with np.errstate(all="ignore"):
        return r - np.nanmean(r, axis=1, keepdims=True)


def _boot(num, den, f=lambda a, b: a / b, tirages=2000):
    """num, den : tableaux (bloc, ...) sommés par bloc de journées ; IC 90 %."""
    r = np.random.default_rng(0).integers(0, len(num), (tirages, len(num)))
    q = np.array([f(num[k].sum(0), den[k].sum(0)) for k in r])
    return f(num.sum(0), den.sum(0)), *np.quantile(q, (.05, .95), axis=0)


BLOC = 5


def covariance(serie, filtre=None, ecarts=range(1, H)):
    """Covariance des erreurs d'un même joueur entre deux horizons d'une même décision,
    par blocs de cinq journées. Renvoie (somme, nombre) par bloc et (somme², nombre)."""
    A, B, V, N = [], [], [], []
    for nom, C in cubes().items():
        r = _centrer(serie(C), None if filtre is None else filtre(C))
        a, b = np.zeros(39), np.zeros(39)
        for e in ecarts:
            p = r[:, :, :-e] * r[:, :, e:]
            a += np.nansum(p, (1, 2))
            b += np.sum(~np.isnan(p), (1, 2))
        v, n = np.nansum(r ** 2, (1, 2)), np.sum(~np.isnan(r), (1, 2))
        bl = np.arange(39) // BLOC
        for x, L in ((a, A), (b, B), (v, V), (n, N)):
            L.append(np.bincount(bl, x, 8))
    return [np.concatenate(x) for x in (A, B, V, N)]


def part_durable(serie, filtre=None, ecarts=range(1, H), ref=None):
    """Covariance, et sa part de l'erreur² totale en %, avec IC 90 %."""
    a, b, v, n = covariance(serie, filtre, ecarts)
    X = np.column_stack([a, b, v, n])
    f = lambda s, _: np.array([s[0] / s[1], 100 * (s[0] / s[1]) / (ref or s[2] / s[3]), s[2] / s[3]])  # noqa: E731
    return _boot(X, X, f)


def mesure_niveau():
    err = lambda C: C["Y"] - C["E"]                      # noqa: E731
    minu = lambda C: C["mu"] - C["E"]                    # noqa: E731
    jeu = lambda C: C["Y"] - C["mu"]                     # noqa: E731
    tot = part_durable(err)[0][2]
    print(f"erreur² totale (achetables, cinq horizons, un match) : {tot:.2f}")

    def ligne(t, s, f=None, e=range(1, H), ref=None):
        m, lo, hi = part_durable(s, f, e, ref)
        print(f"{t:<46} covariance {m[0]:+.3f} ({lo[0]:+.3f} ; {hi[0]:+.3f})   {m[1]:+5.2f} % de l'erreur ({lo[1]:+.2f} ; {hi[1]:+.2f})   variance {m[2]:.2f}")
    ligne("erreur totale", err)
    for e in range(1, H):
        ligne(f"  deux matchs à {e} journée(s) d'écart", err, None, (e,))
    ligne("part minutes", minu, ref=tot)
    for e in range(1, H):
        ligne(f"  à {e} journée(s) d'écart", minu, None, (e,), tot)
    ligne("part jeu", jeu, ref=tot)
    ligne("part jeu, 60 minutes et plus", jeu, lambda C: C["MIN"] >= 60)
    for q, n in ((1, "gardiens"), (2, "défenseurs"), (3, "milieux"), (4, "attaquants")):
        ligne(f"erreur totale, {n}", err, lambda C: np.broadcast_to((C["poste"] == q)[:, :, None], C["E"].shape))
    for a, b in ((0, 50), (50, 65), (65, 80), (80, 200)):
        ligne(f"erreur totale, prix {a / 10} à {b / 10}", err, lambda C: np.broadcast_to(((C["prix"] >= a) & (C["prix"] < b))[:, :, None], C["E"].shape))
        ligne("  dont jeu, 60 minutes et plus", jeu, lambda C: np.broadcast_to(((C["prix"] >= a) & (C["prix"] < b))[:, :, None], C["E"].shape) & (C["MIN"] >= 60))
    for a, b in ((1, 1), (2, 5), (6, 12), (13, 24), (25, 38)):
        z = lambda C: np.broadcast_to(((np.arange(39) >= a) & (np.arange(39) <= b))[:, None, None], C["E"].shape)   # noqa: E731
        ligne(f"erreur totale, décidé de J{a} à J{b}", err, z)
    for a, b in ((0, 2), (2, 3), (3, 4), (4, 20)):
        ligne(f"erreur totale, note {a} à {b}", err, lambda C: np.broadcast_to(((C["niveau"] >= a) & (C["niveau"] < b))[:, :, None], C["E"].shape))


def mesure_clubs():
    """Coéquipiers et adversaires : même match (chance commune) ou matchs différents (club mal jugé)."""
    for titre, qs, champ in (("défense du club (gardiens, défenseurs)", (1, 2), "club"),
                             ("attaque du club (milieux, attaquants)", (3, 4), "club"),
                             ("adversaire, vu par les défenseurs", (1, 2), "adv"),
                             ("adversaire, vu par les attaquants", (3, 4), "adv")):
        M, N = [], []
        for nom, C in cubes().items():
            r = _centrer(C["Y"] - C["E"], np.isin(C["poste"], qs)[:, :, None] & np.ones(H, bool) & (C["MIN"] >= 60))
            m, n = np.zeros((8, 3)), np.zeros((8, 3))
            for t in range(1, 39):
                k = ~np.isnan(C["club"][t])
                c = np.broadcast_to(C["club"][t][k][:, None], (k.sum(), H)) if champ == "club" else C["adv"][t][k]
                x = r[t][k]
                S_, K = np.zeros((40, H)), np.zeros((40, H))
                S2 = np.zeros((40, H))
                for h in range(H):
                    z = ~np.isnan(x[:, h])
                    ci = c[z, h].astype(int)
                    S_[:, h] = np.bincount(ci, x[z, h], 40)
                    K[:, h] = np.bincount(ci, None, 40)
                    S2[:, h] = np.bincount(ci, x[z, h] ** 2, 40)
                b = t // BLOC
                m[b, 0] += ((S_ ** 2 - S2)).sum()                      # deux joueurs, même match
                n[b, 0] += (K ** 2 - K).sum()
                xx = np.nansum(np.where(np.isnan(x), 0, x), 1) ** 2 - np.nansum(x ** 2, 1)   # même joueur, 2 matchs
                nn = np.sum(~np.isnan(x), 1) ** 2 - np.sum(~np.isnan(x), 1)
                memes, nm = (xx.sum(), nn.sum()) if champ == "club" else (0, 0)
                m[b, 1] += (S_.sum(1) ** 2 - (S_ ** 2).sum(1)).sum() - memes   # deux joueurs, matchs différents
                n[b, 1] += (K.sum(1) ** 2 - (K ** 2).sum(1)).sum() - nm
                m[b, 2] += np.nansum(x ** 2)
                n[b, 2] += np.sum(~np.isnan(x))
            M.append(m), N.append(n)
        M, N = np.concatenate(M), np.concatenate(N)
        X = np.concatenate([M, N], 1)
        f = lambda s, _: np.r_[s[:3] / s[3:], 100 * s[0] / s[3] / (s[2] / s[5]), 100 * s[1] / s[4] / (s[2] / s[5])]   # noqa: E731
        v, lo, hi = _boot(X, X, f)
        print(f"{titre:<42} même match {v[3]:5.1f} % ({lo[3]:.1f} ; {hi[3]:.1f})   autre match {v[4]:+5.2f} % ({lo[4]:+.2f} ; {hi[4]:+.2f})   variance {v[2]:.2f}")


# --------------------------------------------------- matrice h × h', titulaires, repères ----

def mesure_matrice():
    """Covariance (h, h') : ce qui était déjà mal jugé au moment de décider se lit avec h = 0."""
    for titre, serie in (("total", lambda C: C["Y"] - C["E"]), ("minutes", lambda C: C["mu"] - C["E"]),
                         ("jeu", lambda C: C["Y"] - C["mu"])):
        R = [_centrer(serie(C)) for C in cubes().values()]
        print(titre)
        for h in range(H):
            print("   ", "  ".join(f"{np.nansum([np.nansum(r[:, :, h] * r[:, :, e]) for r in R]) / np.sum([np.sum(~np.isnan(r[:, :, h] * r[:, :, e])) for r in R]):6.3f}" for e in range(H)))


def mesure_moities():
    """Le calcul du diagnostic (niveau futur ajouté à la prévision), avec et sans correction du bruit.

    Matchs t+5 et suivants, coupés en pairs et impairs : deux mesures indépendantes a et b du même
    niveau. Part expliquée de l'erreur : brute = cov(e,a)²/var(a) ; corrigée = cov(e,a)·cov(e,b)/cov(a,b)."""
    L = {k: [] for k in ("e", "a", "b", "bl", "prix", "na", "nb", "m", "E")}
    for s_, (nom, C) in enumerate(cubes().items()):
        W, s = D.monde(nom), D.saison(nom)
        pts = np.full((40, 1000), np.nan)
        for g, w in W.items():
            k = w["n"][:, 0] == 1
            ids = np.array(w["ids"])[k] % 1000
            pts[g, ids] = w["Y"][k, 0]
        ex = _centrer(C["Y"] - C["E"])
        for t in range(1, 39):
            fut = [pts[t + H + d:min(t + H + 14, 40):2] for d in (0, 1)]
            na, nb = (np.sum(~np.isnan(x), 0) for x in fut)
            with np.errstate(all="ignore"):
                a, b = (np.nanmean(x, 0) if len(x) else np.full(1000, np.nan) for x in fut)
            k = (na >= 3) & (nb >= 3) & ~np.isnan(ex[t]).all(1) & ~np.isnan(C["prix"][t])
            niv = C["niveau"][t]
            with np.errstate(all="ignore"):
                e = np.nanmean(ex[t], 1)
            for c, v in (("e", ex[t][k, 0]), ("m", e[k]), ("a", a[k] - niv[k]), ("b", b[k] - niv[k]), ("prix", C["prix"][t][k]),
                         ("na", na[k]), ("nb", nb[k]), ("E", niv[k]), ("bl", np.full(k.sum(), s_ * 100 + t // BLOC))):
                L[c].append(v)
    L = {k: np.concatenate(v) for k, v in L.items()}
    for titre, k in (("tous", L["prix"] > 0), ("moins de 8 M", L["prix"] < 80), ("8 M et plus", L["prix"] >= 80)):
        k = k & ~np.isnan(L["e"])
        e, a, b = (L[c][k].copy() for c in "eab")
        for v in (e, a, b):                     # à prévision égale
            v -= np.polyval(np.polyfit(L["E"][k], v, 1), L["E"][k])
        bl = L["bl"][k]
        u, inv = np.unique(bl, return_inverse=True)
        X = np.column_stack([np.bincount(inv, z) for z in (e * a, e * b, a * b, a * a, b * b, e * e, np.ones(len(e)))])

        def f(s, _):
            ea, eb, ab, aa, bb, ee, n = s
            return np.array([100 * (ea ** 2 / aa + eb ** 2 / bb) / 2 / ee, 100 * ea * eb / ab / ee, ab / np.sqrt(aa * bb), ab / n, ee / n])
        v, lo, hi = _boot(X, X, f)
        print(f"{titre:<14} n={k.sum():6d}  brut {v[0]:.2f} % ({lo[0]:.2f} ; {hi[0]:.2f})   corrigé du bruit {v[1]:.2f} % ({lo[1]:.2f} ; {hi[1]:.2f})"
              f"   fiabilité d'une moitié {v[2]:.2f}   variance du niveau {v[3]:.2f}   erreur² {v[4]:.2f}")


def mesure_reperes():
    """R² sur un échantillon comparable à celui de FPL Review, onze prévus, chance d'une saison."""
    W, s = D.monde("2022-23"), D.saison("2022-23")
    for cb in (150, 187, 220):
        e, y = [], []
        for t, w in W.items():
            if t <= 21:
                k = np.argsort(-w["E"][:, 0])[:cb]
                e.append(w["E"][k, 0]), y.append(w["Y"][k, 0])
        e, y = np.concatenate(e), np.concatenate(y)
        print(f"2022-23 J1-21, {cb} mieux prévus : n={len(e)} prévu {e.mean():.2f} réel {y.mean():.2f} RMSE {np.sqrt(((y - e) ** 2).mean()):.3f}"
              f" MAE {np.abs(y - e).mean():.3f} écart-type {y.std():.3f} R² {1 - ((y - e) ** 2).sum() / ((y - y.mean()) ** 2).sum():.3f} corr² {np.corrcoef(e, y)[0, 1] ** 2:.3f}")
    for nom in SAISONS:                          # onze titulaires prévus par le modèle, par club
        W, s = D.monde(nom), D.saison(nom)
        ok, n, okd, der = 0, 0, 0, {}
        for t, w in W.items():
            tit = np.array([s.lignes[t].get(i, {}).get("titulaire", 0) for i in w["ids"]], float)
            mn = w["MIN"][:, 0]
            p = w["P"][:, 0, 2] * w["pres"][:, 0]
            for c in np.unique(w["club"]):
                k = np.flatnonzero((w["club"] == c) & (w["n"][:, 0] == 1))
                if tit[k].sum() != 11 or t < 5:
                    if len(k) and tit[k].sum() == 11:
                        der[c] = {w["ids"][x] for x in k if tit[x]}
                    continue
                g = [x for x in k[np.argsort(-p[k])] if w["poste"][x] == 1][:1]
                j = [x for x in k[np.argsort(-p[k])] if w["poste"][x] != 1][:10]
                ok += tit[g + j].sum()
                n += 1
                okd += len(der.get(c, set()) & {w["ids"][x] for x in k if tit[x]})
                der[c] = {w["ids"][x] for x in k if tit[x]}
        print(f"{nom} : {n} onze, erreurs par onze : modèle {11 - ok / n:.2f}, « même onze que la dernière fois » {11 - okd / n:.2f}")
    for b in ("base", "base-cache"):
        r = pickle.loads((D.SORTIE / f"parties/{b}.pkl").read_bytes())
        ec, tot, cap = [], [], {}
        for nom in SAISONS:
            W, s = D.monde(nom, b.endswith("cache")), D.saison(nom, b.endswith("cache"))
            for p in r[nom]:
                x, c2 = [], 0
                for j in p:
                    w = W[j["gw"]]
                    pos = {i: k for k, i in enumerate(w["ids"])}
                    q = j["equipe"] if j["joker"] == "bboost" else j["equipe"][:11]
                    prevu = sum(w["E"][pos[i], 0] for i in q) + w["E"][pos[j["cap"]], 0] * (2 if j["joker"] == "3xc" else 1)
                    x.append(j["points"] - prevu)
                    y = lambda i: s.lignes[j["gw"]].get(i, {"points": 0, "minutes": 0})   # noqa: E731
                    c2 += y(j["cap"] if y(j["cap"])["minutes"] else j["vice"])["points"] * (3 if j["joker"] == "3xc" else 2)
                ec.append(np.std(x) * len(x) ** .5)
                tot.append(sum(j["points"] - j["cout"] for j in p))
                cap.setdefault(nom, []).append(c2)
        print(b, f"écart-type d'une saison dû à la chance ≈ {np.mean(ec):.0f} points ; totaux joués {min(tot)} à {max(tot)}",
              "points du capitaine :", {k: round(np.mean(v)) for k, v in cap.items()},
              "transferts payés :", round(np.mean([sum(j['cout'] for j in p) / 4 for n in SAISONS for p in r[n]]), 1))
        L = [j["libres"] for n in SAISONS for p in r[n] for j in p if j["gw"] > 1]
        print("   transferts gratuits en main (part des journées) :", {k: round(np.mean(np.array(L) == k), 3) for k in range(1, 6)})


# ------------------------------------------------------------------- 2. rejouer ----

_u, _pts = {}, {}


def _echelle(nom):
    """Écart-type de l'erreur par (joueur, journée), vu à la journée même."""
    if nom not in _pts:
        a, b = D.variance()
        z = np.zeros((1000, 60))
        for g, w in D.monde(nom).items():
            z[np.array(w["ids"]) % 1000, g] = np.sqrt(np.interp(w["E"][:, 0], a, b)) * (w["n"][:, 0] > 0)
        _pts[nom] = z
    return _pts[nom]


# Variance du niveau de jeu mal jugé, par prix (mesure « niveau », 60 minutes et plus)
NIVEAU = ((50, .108), (65, .185), (80, .224), (999, 1.062))


def surplus(nom, v, genre, x):
    """Le même monde, où chaque joueur vaut un peu plus ou un peu moins que ce que le modèle croit.

    joueur : écart qui dure (il se renouvelle lentement) ; match : écart d'un seul match ;
    club : écart qui dure, commun aux défenseurs ou aux attaquants d'un club."""
    cle = (nom, v, genre, x)
    if cle in _u:
        return _u[cle]
    r = np.random.default_rng([v, SAISONS.index(nom), 991])
    z = r.standard_normal((1000, 60))
    if genre != "match":
        for g in range(1, 60):
            z[:, g] = .97 * z[:, g - 1] + (1 - .97 ** 2) ** .5 * z[:, g]
    if genre == "club":
        grp = np.zeros(1000, int)
        for w in D.monde(nom).values():
            grp[np.array(w["ids"]) % 1000] = w["club"] * 2 + (w["poste"] > 2)
        z = z[grp]
    if genre == "niveau":
        sd = np.zeros((1000, 60))
        for g, w in D.monde(nom).items():
            var = np.select([w["prix"] < p for p, _ in NIVEAU], [y for _, y in NIVEAU])
            sd[np.array(w["ids"]) % 1000, g] = np.sqrt(var * x)
        z = z * sd
    else:
        z = z * _echelle(nom) * x ** .5
    _u[cle] = z
    return z


def monde_change(genre, x, su=True):
    def modif(nom, voile, t, v, w):
        u = surplus(nom, v, genre, x)[np.ix_(np.array(w["ids"]) % 1000, w["gws"])]
        p = w["P"][:, :, 2] * w["pres"] if genre == "niveau" else 1
        return w["E"] + u * p * (w["n"] > 0)

    def monde_(s, nom, v):
        u = surplus(nom, v, genre, x)
        lignes = {g: {i: {**l, "points": l["points"] + (u[i % 1000, g] if genre != "niveau" or l["minutes"] >= 60 else 0)}
                      for i, l in d.items()} for g, d in s.lignes.items()}
        n = type(s)(**{**{c: getattr(s, c) for c in D.donnees.Saison.__dataclass_fields__}, "lignes": lignes})
        n.__dict__["_vues"] = s.__dict__.setdefault("_vues", {})       # la vue ne lit pas ces points
        return n
    return {"modif": modif, "monde": monde_}


_fut = {}


def futur(mini=0, seulement=None, voir="points"):
    """Oracle : la moyenne de points du joueur de t+5 à t+18, APRÈS la fenêtre de décision.

    voir="jeu" : ses seuls matchs d'une heure et plus ; voir="minutes" : sa part de matchs d'une heure.
    Donc aucune chance des matchs décidés n'est dévoilée. Poids appris sur les cinq autres saisons."""
    def table(nom):
        if (voir, nom) in _fut:
            return _fut[voir, nom]
        out = {}
        pts = np.full((60, 1000), np.nan)
        for g, w in D.monde(nom).items():
            k = w["n"][:, 0] == 1
            y, h = w["Y"][k, 0], w["MIN"][k, 0] >= 60
            pts[g, np.array(w["ids"])[k] % 1000] = {"points": y, "jeu": np.where(h, y, np.nan), "minutes": 1. * h}[voir]
        for t, w in D.monde(nom).items():
            ids = np.array(w["ids"]) % 1000
            x = pts[t + H:t + H + 14, ids]
            n = np.sum(~np.isnan(x), 0)
            nb = (w["n"] > 0).sum(1)
            niv = (w["E"] / np.maximum(w["n"], 1)).sum(1) / np.maximum(nb, 1)
            if voir == "minutes":
                niv = (w["P"][:, :, 2] * w["pres"] * (w["n"] > 0)).sum(1) / np.maximum(nb, 1)
            elif voir == "jeu":
                niv = (w["mu2"] * (w["n"] > 0)).sum(1) / np.maximum(nb, 1)
            sig = np.where(n > 0, np.nansum(x, 0) / np.maximum(n, 1) - niv, 0) * n / (n + 8)
            out[t] = (sig, n, niv)
        _fut[voir, nom] = out
        return out

    def colonnes(sig, n, niv, prix):
        ch = prix >= 80
        return np.column_stack([sig, sig * ch, niv * (n > 0), ch * (n > 0), n > 0, np.ones(len(n))])

    def poids(nom):
        if ("poids", voir, nom) not in _fut:
            A, B = [], []
            for autre in SAISONS:
                if autre == nom:
                    continue
                T, C = table(autre), cubes()[autre]
                for t, w in D.monde(autre).items():
                    ids = np.array(w["ids"]) % 1000
                    X = colonnes(*T[t], w["prix"])
                    e = C["Y"][t][ids] - C["E"][t][ids]
                    for h in range(H):
                        k = ~np.isnan(e[:, h])
                        A.append(X[k].T @ X[k]), B.append(X[k].T @ e[k, h])
            _fut["poids", voir, nom] = np.linalg.solve(np.sum(A, 0) + 1e-6 * np.eye(6), np.sum(B, 0))
        return _fut["poids", voir, nom]

    def modif(nom, voile, t, v, w):
        if seulement and t not in seulement:
            return w["E"]
        X = colonnes(*table(nom)[t], w["prix"])
        X[:, 2:] = 0                                      # seul le signal, pas le recalage
        d = X @ poids(nom) * (w["prix"] >= mini)
        jeu = np.maximum(w["pres"], 0)
        return np.where(w["n"] > 0, w["E"] + d[:, None] * w["n"] * jeu, 0)
    return {"modif": modif}


def deadline():
    """Réaliste : la présence annoncée juste avant la deadline, au lieu de 16 h avant."""
    memo = {}

    def modif(nom, voile, t, v, w):
        if (nom, t) not in memo:
            r = D.dates.presence(nom, t, w["gws"], avance_h=0)
            memo[nom, t] = np.array([r[i] for i in w["ids"]], float)
        return w["brut"] * memo[nom, t]
    return {"modif": modif}


def somme(*cs):
    def modif(nom, voile, t, v, w):
        return w["E"] + sum(c["modif"](nom, voile, t, v, w) - w["E"] for c in cs)
    return {"modif": modif}


CONFIGS = {
    **{f"{g}-{x}": monde_change(g, x / 100) for g in ("joueur", "match", "club") for x in (1, 2, 3, 5)},
    "niveau-100": monde_change("niveau", 1.0), "niveau-50": monde_change("niveau", .5), "niveau-25": monde_change("niveau", .25),
    "futur": futur(), "futur-chers": futur(80), "futur-depart": futur(seulement=(1,)),
    "futur-jeu": futur(voir="jeu"), "futur-minutes": futur(voir="minutes"),
    "melange3": {"modif": lambda nom, voile, t, v, w: .33 * w["lin"] * w["pres"] + .21 * w["arb"] * w["pres"]
                 + .45 * D.etats()(nom, voile, t, v, w)},       # poids de « melange » : réaliste
    "deadline": deadline(),
    "minutes5-moitie": {"modif": D.en_plus(D.etats(.5, H), D.etats())},
    "minutes5-quart": {"modif": D.en_plus(D.etats(.25, H), D.etats())},
    "minutes5-futur": somme({"modif": D.en_plus(D.etats(1.0, H), D.etats())}, futur()),
    "garder-2": {"reglages": {"VALEUR_TRANSFERT": 2.0}}, "garder-3": {"reglages": {"VALEUR_TRANSFERT": 3.0}},
}


def une(n, nom, v):
    """(points de la configuration, points du service) journée par journée, dans le même monde."""
    c, s = CONFIGS[n], D.saison(nom)
    monde = c["monde"](s, nom, v) if "monde" in c else s
    avant = {k: getattr(D.S, k) for k in c.get("reglages", {})}
    try:
        for k, z in c.get("reglages", {}).items():
            setattr(D.S, k, z)
        p = jouer(monde, D.Rejeu(nom, False, v, c.get("modif")))
    finally:
        for k, z in avant.items():
            setattr(D.S, k, z)
    base = pickle.loads((D.SORTIE / "parties/base.pkl").read_bytes())[nom][v]
    q = jouer(monde, D._Decisions([{k: j[k] for k in ("gw", "entrants", "sortants", "equipe")}
                                   | {"capitaine": j["cap"], "vice": j["vice"], "joker": j["joker"]} for j in base]))
    net = lambda p: [j.points - j.cout for j in p.journees]                       # noqa: E731
    return net(p), net(q), D.detail(p, s)


PARTIES = 4


def rejouer(noms):
    faits = {n: {} for n in noms}
    for nom in SAISONS:                          # une saison à la fois : la mémoire est comptée
        for n in noms:
            faits[n][nom] = garde(f"parties/{n}-{nom}", lambda: [une(n, nom, v) for v in range(PARTIES)])
            print(f"   {n} {nom} {time.time() - t0:.0f} s", flush=True)
        D._mondes.pop((nom, False), None) if not any("futur" in n for n in noms) else None
        _u.clear()
    for n in noms:
        montrer(n)


def lire(n):
    return {s: garde(f"parties/{n}-{s}", lambda: None) for s in SAISONS}


def montrer(n):
    r = lire(n)
    e = [np.mean([np.subtract(a, b) for a, b, _ in r[s]], 0) for s in SAISONS]
    b, h = intervalle(e)
    j = np.mean([len(z) for z in e])
    tot = np.mean([np.sum(a) for s in SAISONS for a, _, _ in r[s]])
    print(f"{n:<18} {tot:6.0f}  {np.concatenate(e).mean() * j:+5.0f} ({b * j:+.0f} ; {h * j:+.0f}) par saison, "
          f"{sum(z.sum() > 0 for z in e)}/6", flush=True)


def mesure_oracle_erreur():
    """Baisse d'erreur² obtenue par chaque oracle sur les vrais points (sans rejouer)."""
    for n in ("futur", "minutes5-quart", "minutes5-futur", "deadline", "melange3"):
        x = np.zeros(4)
        for nom in SAISONS:
            for t, w in D.monde(nom).items():
                z = w["E"].sum(1)
                bon = np.zeros(len(z), bool)
                bon[np.argsort(-w["part"])[:150]] = bon[np.argsort(-z)[:150]] = True
                k = bon[:, None] & (w["n"] > 0)
                E = CONFIGS[n]["modif"](nom, False, t, 0, w)
                a, b = (w["Y"] - w["E"]) ** 2 * k, (w["Y"] - E) ** 2 * k
                x += [a[:, 0].sum(), b[:, 0].sum(), a.sum(), b.sum()]
        print(f"{n:<18} erreur en moins : jour même {100 * (1 - x[1] / x[0]):+.2f} %, cinq journées {100 * (1 - x[3] / x[2]):+.2f} %", flush=True)


def mesure_managers():
    """Repère humain sans biais de sélection : choisis sur trois saisons, notés sur les trois AUTRES.

    managers.json : historiques publics (API officielle) de managers tirés au hasard parmi les
    100 000 premiers du classement provisoire de 2026-27 ; 2020-21 et après seulement, sans nom."""
    import json
    L = [x["passe"] for x in json.loads((SORTIE / "managers.json").read_text())]
    A, B = ("2020/21", "2021/22", "2022/23"), ("2023/24", "2024/25", "2025/26")
    plein = [p for p in L if all(s in p for s in A + B)]
    print(f"{len(L)} managers, {len(plein)} avec les six saisons")
    r = np.random.default_rng(0)
    for titre, X, Y in (("choisis sur 2020-23, notés sur 2023-26", A, B), ("choisis sur 2023-26, notés sur 2020-23", B, A)):
        print(titre)
        moy = np.array([[np.mean([p[s][0] for s in X]), np.mean([p[s][0] for s in Y]), max(p[s][1] for s in X),
                         np.exp(np.mean([np.log(p[s][1]) for s in X]))] for p in plein])
        for t, k in (("tous", moy[:, 2] > 0), ("trois fois dans les 500 000 premiers", moy[:, 2] <= 5e5),
                     ("trois fois dans les 200 000", moy[:, 2] <= 2e5), ("trois fois dans les 100 000", moy[:, 2] <= 1e5),
                     ("rang moyen (géométrique) sous 50 000", moy[:, 3] <= 5e4),
                     ("5 % aux meilleurs points", moy[:, 0] >= np.quantile(moy[:, 0], .95)),
                     ("1 % aux meilleurs points", moy[:, 0] >= np.quantile(moy[:, 0], .99))):
            if k.sum() < 4:
                print(f"  {t:<40} n={k.sum()}")
                continue
            z = moy[k, 1]
            q = np.quantile(r.choice(z, (2000, len(z))).mean(1), (.05, .95))
            print(f"  {t:<40} n={k.sum():4d}  saisons de choix {moy[k, 0].mean():.0f}, autres saisons {z.mean():.0f} ({q[0]:.0f} ; {q[1]:.0f})")
        print(f"  corrélation entre les deux moitiés {np.corrcoef(moy[:, 0], moy[:, 1])[0, 1]:.2f}")
    M = np.array([[p[s][0] for s in A + B] for p in plein], float)
    print("moyenne par saison :", dict(zip(A + B, M.mean(0).round().astype(int).tolist())), "ensemble", M.mean().round())
    M -= M.mean(0)
    cov = np.cov(M.T)
    hors = cov[~np.eye(6, dtype=bool)].mean()
    tal, ch = hors ** .5, (np.diag(cov).mean() - hors) ** .5
    print(f"écart-type du talent {tal:.0f} points ; chance d'une saison à talent égal {ch:.0f} points")
    for s in A + B:
        z = sorted((p[s][1], p[s][0]) for p in L if s in p)
        rg = np.log([a for a, _ in z])
        print(f"   {s} points au rang 10 000 / 100 000 / 1 million :",
              [round(float(np.interp(np.log(q), rg, [b for _, b in z]))) for q in (1e4, 1e5, 1e6)])


def mesure_melange():
    """Météorologue : ce que gagne un mélange de prévisions, poids appris sur les cinq autres saisons."""
    from scipy.optimize import nnls
    F = {}
    for a, nom in enumerate(SAISONS):
        for t, w in D.monde(nom).items():
            z = w["E"].sum(1)
            bon = np.zeros(len(z), bool)
            bon[np.argsort(-w["part"])[:150]] = bon[np.argsort(-z)[:150]] = True
            k = bon[:, None] & (w["n"] > 0)
            for c, v in (("service", w["E"]), ("linéaire", w["lin"] * w["pres"]), ("arbres", w["arb"] * w["pres"]),
                         ("trois états", D.etats()(nom, False, t, 0, w)), ("foule", D.foule(nom, False, t, 0, w) * w["pres"]),
                         ("Y", w["Y"]), ("s", np.full(w["Y"].shape, a))):
                F.setdefault(c, []).append(v[k])
        D._mondes.clear()
    F = {c: np.concatenate(v) for c, v in F.items()}
    y, noms = F["Y"], ["linéaire", "arbres", "trois états", "foule"]
    print("corrélation des erreurs :", np.corrcoef(np.array([F[c] - y for c in noms])).round(3).tolist())
    ref = ((y - F["service"]) ** 2).mean()
    for c in noms:
        print(f"{c:<14} erreur en moins {100 * (1 - ((y - F[c]) ** 2).mean() / ref):+.2f} %")
    for titre, cs in (("recalage du service", ["service"]), ("linéaire + arbres", noms[:2]), ("+ trois états", noms[:3]), ("+ foule", noms)):
        X = np.column_stack([F[c] for c in cs] + [np.ones(len(y))])
        pr, W = np.zeros(len(y)), []
        for a in range(6):
            tr = F["s"] != a
            c = nnls(X[tr], y[tr])[0]
            W.append(c)
            pr[~tr] = X[~tr] @ c
        print(f"mélange {titre:<20} erreur en moins {100 * (1 - ((y - pr) ** 2).mean() / ref):+.2f} %  poids {np.mean(W, 0).round(2)}")


def mesure_hypotheses():
    """À effectif identique : capitaine et onze choisis en comptant ceux qui ne joueront pas."""
    parties = pickle.loads((D.SORTIE / "parties/base.pkl").read_bytes())
    G = {}
    for nom in SAISONS:
        s, W = D.saison(nom), D.monde(nom)
        for p in parties[nom]:
            x = {"capitaine et vice": [], "onze": []}
            for j in p:
                w = W[j["gw"]]
                pos = {i: k for k, i in enumerate(w["ids"])}
                eq, fi = j["equipe"], D._fiches(s, j["gw"], j["equipe"])
                po = {i: s.postes[i] for i in eq}
                e = {i: w["E"][pos[i], 0] for i in eq}
                absent = {i: (1 - w["P"][pos[i], 0, 1:].sum() * w["pres"][pos[i], 0]) ** w["n"][pos[i], 0] for i in eq}
                mult = 2 if j["joker"] == "3xc" else 1

                def br(c, v):
                    return mult * fi[c if fi[c].presence > 0 else v].points
                r = sorted(eq[:11], key=lambda i: -e[i])
                val = {(c, v): e[c] + absent[c] * e[v] for c in r[:4] for v in r[:5] if c != v}
                x["capitaine et vice"].append(br(*max(val, key=val.get)) - br(r[0], r[1]))
                if j["joker"] == "bboost":
                    x["onze"].append(0)
                    continue
                ref = D._ranger(eq, e, po)             # la place d'un absent va aux remplaçants
                b = np.mean([e[i] for i in ref[12:14]])
                z = {i: e[i] + absent[i] * b * (po[i] != 1) for i in eq}

                def pts(q):
                    return sum(fi[i].points for i in regles.onze_final(q, fi))
                x["onze"].append(pts(D._ranger(eq, z, po)) - pts(ref))
            for k, u in x.items():
                G.setdefault(k, {}).setdefault(nom, []).append(u)
        D._mondes.clear()
    for k, g in G.items():
        print(f"{k:<20}{D.ic({s: np.mean(v, 0) for s, v in g.items()})}")


def mesure_conversion():
    """« 1 % d'erreur = 30 points » : vrai pour un indice propre, vrai pour un vrai modèle ?"""
    noms = ("lineaire", "arbres", "etats", "sans-foule", "une-saison", "calage", "foule", "info-1", "info-2", "info-5", "info-10",
            "durable-5", "durable-20")
    tot = {n: np.zeros(4) for n in noms}
    for nom in SAISONS:
        for n in noms:
            tot[n] += D._erreurs((n, nom))[2]
        D._mondes.clear()
    for n in noms:
        t = tot[n]
        e, b, h, g, m = D.contre(n, "base")
        x = 100 * (1 - t[3] / t[2])
        print(f"{n:<12} erreur en moins : jour même {100 * (1 - t[1] / t[0]):+6.2f} %, cinq journées {x:+6.2f} %   points {e:+5.0f} ({b:+.0f} ; {h:+.0f})   règle des 30 points : {30 * x:+5.0f}")


def mesure_onze2020():
    """Erreurs par onze sur la première moitié de 2020-21, là où un comparateur public existe."""
    W, s = D.monde("2020-21"), D.saison("2020-21")
    for a, b in ((2, 17), (5, 17), (18, 38)):
        f, n = 0, 0
        for t, w in W.items():
            if not a <= t <= b:
                continue
            tit = np.array([s.lignes[t].get(i, {}).get("titulaire", 0) for i in w["ids"]], float)
            p = w["P"][:, 0, 2] * w["pres"][:, 0]
            for c in np.unique(w["club"]):
                k = np.flatnonzero((w["club"] == c) & (w["n"][:, 0] == 1))
                if tit[k].sum() == 11:
                    o = k[np.argsort(-p[k])]
                    f += 11 - tit[[x for x in o if w["poste"][x] == 1][:1] + [x for x in o if w["poste"][x] != 1][:10]].sum()
                    n += 1
        print(f"J{a} à J{b} : {f / n:.2f} erreurs par onze ({n} onze)")


def mesure_club11():
    """Spécialiste des compositions : un club aligne onze joueurs, le modèle l'ignore-t-il ?

    Chance de 60 minutes recalée club par club pour que la somme soit la même partout (réaliste)."""
    from scipy.optimize import brentq
    from scipy.special import expit, logit
    for h in (0, 4):
        a, b, som, reel, bl = [], [], [], [], []
        for x, nom in enumerate(SAISONS):
            for t, w in D.monde(nom).items():
                if t < 3 or h >= len(w["gws"]):
                    continue
                p = np.clip(w["P"][:, h, 2] * w["pres"][:, h], 1e-4, 1 - 1e-4)
                y = w["MIN"][:, h] >= 60
                z = D.etats()(nom, False, t, 0, w)[:, h]
                bon = (w["part"] >= np.sort(w["part"])[-150]) | (z >= np.sort(z)[-150])
                for c in np.unique(w["club"]):
                    k = np.flatnonzero((w["club"] == c) & (w["n"][:, h] == 1))
                    if not len(k) or y[k].sum() < 7:
                        continue
                    som.append(p[k].sum()), reel.append(y[k].sum())
                    d = brentq(lambda d: expit(logit(p[k]) + d).sum() - 9.6, -9, 9)
                    q = expit(logit(p[k]) + d)
                    j = bon[k]
                    a.append(((p[k] - y[k]) ** 2)[j].sum()), b.append(((q - y[k]) ** 2)[j].sum()), bl.append(x * 100 + t)
            D._mondes.clear()
        a, b = np.array(a), np.array(b)
        d, lo, hi = D.boot(np.array(bl), a - b, a, f=lambda u, v: 100 * u / v)
        print(f"dans {h} journée(s) : somme prévue par club {np.mean(som):.2f} (écart-type {np.std(som):.2f}), réelle {np.mean(reel):.2f} ({np.std(reel):.2f}) ; "
              f"erreur sur les 60 minutes en moins {d:+.2f} % ({lo:+.2f} ; {hi:+.2f})")


def mesure_elite():
    """Managers choisis sur cinq saisons, notés sur la sixième ; et la chance d'un 2600."""
    import json
    from scipy.stats import norm
    K = ("2020/21", "2021/22", "2022/23", "2023/24", "2024/25", "2025/26")
    L = [x["passe"] for x in json.loads((SORTIE / "managers.json").read_text())]
    P = [p for p in L if all(s in p for s in K)]
    M = np.array([[p[s][0] for s in K] for p in P], float)
    r = np.random.default_rng(0)
    for q in (.9, .95, .98, .99):
        v, hauts, e = [], [], []
        for j in range(6):
            o = [k for k in range(6) if k != j]
            z = (M[:, o] - M[:, o].mean(0)).mean(1)
            x = M[z >= np.quantile(z, q), j]
            v.append(x.mean()), hauts.append((x >= 2600).mean())
            e.append([r.choice(x, len(x)).mean() for _ in range(1000)])
        lo, hi = np.quantile(np.mean(e, 0), (.05, .95))
        print(f"{100 * (1 - q):.0f} % meilleurs : {np.round(v).astype(int).tolist()}  moyenne {np.mean(v):.0f} ({lo:.0f} ; {hi:.0f}), au moins 2600 : {100 * np.mean(hauts):.0f} % des saisons")
    g = (M - M.mean(0)).mean(1)
    g = g >= np.quantile(g, .9)
    print(f"d'une saison à l'autre, un bon manager varie de {np.sqrt((M - M.mean(0))[g].var(1, ddof=1).mean()):.0f} points (écart-type)")
    for m in (2307, 2350, 2400, 2450, 2500, 2550, 2600):
        print(f"   niveau moyen {m} : {100 * norm.sf((2600 - m) / 100):.1f} % de chances de finir une saison à 2600")


def collecter(pages=76, graine=0):
    """Historiques publics de managers, un par un et sans nom. Saisons d'avant 2020-21 jamais gardées."""
    import json
    import urllib.request
    base = "https://fantasy.premierleague.com/api/"

    def lire_(u):
        q = urllib.request.Request(base + u, headers={"User-Agent": "Mozilla/5.0"})
        return json.load(urllib.request.urlopen(q, timeout=20))
    K, L = ("2020/21", "2021/22", "2022/23", "2023/24", "2024/25", "2025/26"), []
    for p in np.random.default_rng(graine).choice(np.arange(1, 2000), pages, replace=False):
        for e in lire_(f"leagues-classic/314/standings/?page_standings={p}")["standings"]["results"]:
            h = lire_(f"entry/{e['entry']}/history/")
            L.append({"rang_actuel": e["rank"], "passe": {
                x["season_name"]: [x["total_points"], x["rank"]] for x in h["past"] if x["season_name"] in K}})
            time.sleep(.03)
    (SORTIE / "managers.json").write_text(json.dumps(L))


if __name__ == "__main__":
    genre, noms = sys.argv[1], sys.argv[2:]
    t0 = time.time()
    if genre == "collecter":                     # refait l'échantillon (autres pages que le 26/12/2026)
        collecter()
    if genre == "rejouer":
        rejouer(noms)
        noms = []
    for n in noms:
        if genre == "mesurer":
            print(f"\n=== {n}", flush=True)
            globals()[f"mesure_{n}"]()
        print(f"[{n} : {time.time() - t0:.0f} s]", flush=True)
