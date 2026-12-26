# -*- coding: utf-8 -*-
"""Diagnostic : où le système en service perd ses points. Mesure seulement, aucun essai.

    python3 -m recherche.diagnostic prep              prévisions gardées sur disque
    python3 -m recherche.diagnostic rejouer NOM...    parties rejouées avec une chose changée
    python3 -m recherche.diagnostic mesurer NOM...    tableaux

Ces mesures lisent l'avenir exprès (« et si on savait… ») : rien ici ne peut servir dans
un essai. Le système mesuré est la référence gelée `references/service_reel.py`, pas
`champion.py`, qui peut changer pendant le calcul. Sorties : data/recherche/diagnostic/."""

import json
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _b in ("OMP", "OPENBLAS", "MKL"):
    os.environ.setdefault(f"{_b}_NUM_THREADS", "1")

import numpy as np

from recherche import calendrier_cache, dates, guichet, marche
from recherche.references import service_reel as S
from simulateur import donnees, regles
from simulateur.classement import intervalle
from simulateur.partie import Decision, jouer

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "data/recherche/diagnostic"
SAISONS = guichet.JOUABLES
H = S.HORIZON
PROCESSUS = 2


# ------------------------------------------------------------------ données ----

class Memo(donnees.Saison):
    """Chaque vue calculée une seule fois."""

    def vue(self, gw):
        d = self.__dict__.setdefault("_vues", {})
        if gw not in d:
            d[gw] = super().vue(gw)
        return d[gw]


class MemoVoilee(calendrier_cache.SaisonVoilee):
    def vue(self, gw):
        d = self.__dict__.setdefault("_vues", {})
        if gw not in d:
            d[gw] = super().vue(gw)
        return d[gw]


_saisons = {}


def saison(nom, voile=False):
    if (nom, voile) not in _saisons:
        s = guichet.charger_jouee(nom)
        if voile:
            s = MemoVoilee(s, calendrier_cache.calendriers(s)[0])
        else:
            s = Memo(**{c: getattr(s, c) for c in donnees.Saison.__dataclass_fields__})
        _saisons[nom, voile] = s
    return _saisons[nom, voile]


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


def lignes(nom, voile=False):
    """Une ligne par (journée de décision, joueur, journée prévue) : variables et réalité."""
    def calcul():
        s = saison(nom, voile)
        out = {k: [] for k in ("t", "i", "g", "n")}
        Xs = []
        for t in s.gws:
            vue = s.vue(t)
            gws = [g for g in range(t, t + H) if g in vue.calendrier]
            cles, X = S.variables(vue, gws)
            Xs.append(X)
            out["t"] += [t] * len(cles)
            out["i"] += [i for i, _ in cles]
            out["g"] += [g for _, g in cles]
            out["n"] += [vue.nombre_matchs(i, g) for i, g in cles]
        d = {k: np.array(v) for k, v in out.items()}
        d["X"] = np.concatenate(Xs)
        l = [s.lignes[g].get(i) for i, g in zip(d["i"], d["g"])]
        d["vu"] = np.array([x is not None for x in l])
        d["y"] = np.array([x["points"] if x else 0 for x in l], float)          # total du jour
        d["m"] = np.array([x["matchs"] if x else 0 for x in l], float)
        d["min"] = np.array([x["minutes"] if x else 0 for x in l], float)
        return d
    return garde(f"lignes-{nom}{'-voile' if voile else ''}", calcul)


def entrainement(nom, saisons=None):
    noms = [s for s in (saisons or S.SAISONS_ENTRAINEMENT) if s != nom]
    ds = [lignes(s) for s in noms]
    k = [d["vu"] for d in ds]
    X = np.asfortranarray(np.concatenate([d["X"][a] for d, a in zip(ds, k)]))
    y = np.concatenate([(d["y"][a] / d["m"][a]) for d, a in zip(ds, k)])
    mn = np.concatenate([(d["min"][a] / d["m"][a]) for d, a in zip(ds, k)])
    return X, y, mn


def etat_jeu(minutes):
    return np.where(minutes <= 0, 0, np.where(minutes < 60, 1, 2))


def prevoir(nom):
    """Prévisions par match, sans blessés ; et le modèle à trois états (0, 1-59, 60 et plus)."""
    def calcul():
        from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
        X, y, mn = entrainement(nom)
        ms = [m.fit(X, y) for m in S.modeles()]
        e = etat_jeu(mn)
        r = dict(max_iter=150, learning_rate=0.08, max_leaf_nodes=24, min_samples_leaf=300,
                 l2_regularization=10.0, max_features=0.5, random_state=0)
        cl = HistGradientBoostingClassifier(**r).fit(X, e)
        mu = [HistGradientBoostingRegressor(**{**r, "max_iter": 120}).fit(X[e == k], y[e == k])
              for k in (1, 2)]
        out = {}
        for voile in (False, True):
            Z = np.asfortranarray(lignes(nom, voile)["X"])
            out[voile] = {"lin": ms[0].predict(Z), "arb": ms[1].predict(Z), "p": cl.predict_proba(Z),
                          "mu1": mu[0].predict(Z), "mu2": mu[1].predict(Z)}
        return out
    return garde(f"prev-{nom}", calcul)


def _prep(nom):
    t = time.time()
    lignes(nom), lignes(nom, True)
    return nom, time.time() - t


def _prep2(nom):
    t = time.time()
    prevoir(nom)
    return nom, time.time() - t


def prep():
    with ProcessPoolExecutor(PROCESSUS) as ex:
        for f in (_prep, _prep2):
            for r in ex.map(f, SAISONS):
                print(f.__name__, *r, flush=True)


# --------------------------------------------------- le monde vu à chaque décision ----

_mondes = {}


def monde(nom, voile=False):
    """{t: tableaux (joueur, horizon)} : prévision en service, réalité, états de jeu."""
    if (nom, voile) in _mondes:
        return _mondes[nom, voile]
    s, d, p = saison(nom, voile), lignes(nom, voile), prevoir(nom)[voile]
    out = {}
    for t in s.gws:
        vue = s.vue(t)
        gws = [g for g in range(t, t + H) if g in vue.calendrier]
        ids = vue.joueurs
        k = np.flatnonzero(d["t"] == t)
        place, col = {i: a for a, i in enumerate(ids)}, {g: a for a, g in enumerate(gws)}
        a = np.array([place[i] for i in d["i"][k]])
        b = np.array([col[g] for g in d["g"][k]])

        def carte(v):
            z = np.zeros((len(ids), len(gws)))
            z[a, b] = v
            return z
        n = carte(d["n"][k])
        pres = np.ones((len(ids), len(gws)))
        r = dates.presence(nom, t, gws)
        for x, i in enumerate(ids):
            pres[x] = r[i]
        brut = carte((p["lin"][k] + p["arb"][k]) / 2 * d["n"][k])
        jour = np.array([[s.lignes[g].get(i, {}).get("points", 0) for g in gws] for i in ids], float)
        mn = np.array([[s.lignes[g].get(i, {}).get("minutes", 0) for g in gws] for i in ids], float)
        sel = np.array([vue.selection[i] for i in ids], float)
        out[t] = {"ids": ids, "gws": gws, "E": brut * pres, "brut": brut, "pres": pres, "n": n,
                  "Y": jour, "MIN": mn, "lin": carte(p["lin"][k] * d["n"][k]),
                  "arb": carte(p["arb"][k] * d["n"][k]),
                  "P": np.stack([carte(p["p"][k, e]) for e in range(3)], 2),
                  "mu1": carte(p["mu1"][k]), "mu2": carte(p["mu2"][k]),
                  "poste": np.array([vue.poste[i] for i in ids]),
                  "prix": np.array([vue.prix[i] for i in ids], float),
                  "club": np.array([vue.club[i] for i in ids]),
                  "part": sel / (sel.sum() / 15)}
    _mondes[nom, voile] = out
    return out


def variance():
    """Variance de l'erreur selon la prévision (par tranches), toutes saisons, journée en cours."""
    def calcul():
        e, r = [], []
        for nom in SAISONS:
            for w in monde(nom).values():
                k = w["n"][:, 0] > 0
                e.append(w["E"][k, 0])
                r.append((w["Y"][k, 0] - w["E"][k, 0]) ** 2)
        e, r = np.concatenate(e), np.concatenate(r)
        q = np.unique(np.quantile(e, np.r_[np.linspace(0, .9, 19), .95, .98, .995, 1]))
        b = np.clip(np.digitize(e, q) - 1, 0, len(q) - 2)
        return (np.array([e[b == x].mean() for x in range(len(q) - 1)]),
                np.array([r[b == x].mean() for x in range(len(q) - 1)]))
    return garde("variance", calcul)


def tirage(nom, v, cle, joueurs, gws):
    """Un bruit normal fixe par (partie, joueur, journée) : le même à chaque décision."""
    z = _bruits.get((nom, v, cle))
    if z is None:
        z = np.random.default_rng([v, SAISONS.index(nom), cle]).standard_normal((1000, 60))
        _bruits[nom, v, cle] = z
    return z[np.ix_(np.asarray(joueurs) % 1000, gws)]


_bruits = {}


# --------------------------------------------- ce qu'on change dans la prévision ----

def info(x, horizons=H, cle=7):
    """Prévision dont l'erreur quadratique baisse d'une part x, sans biais (signal bruité)."""
    def f(nom, voile, t, v, w):
        a, b = variance()
        s2 = np.interp(w["E"], a, b)
        obs = w["Y"] + tirage(nom, v, cle, w["ids"], w["gws"]) * np.sqrt(s2 * (1 - x) / x)
        k = np.zeros_like(w["E"])
        k[:, :horizons] = x
        return np.where(w["n"] > 0, w["E"] + k * (obs - w["E"]), 0)
    return f


_blocs = {}


def info_durable(x, taille=10, cle=8):
    """Même chose, mais on n'apprend que l'erreur MOYENNE d'un joueur sur un bloc de journées :
    ce que corrigerait un meilleur modèle du niveau des joueurs."""
    def f(nom, voile, t, v, w):
        if (nom, voile, taille) not in _blocs:
            som, nb, var = np.zeros((1000, 60)), np.zeros((1000, 60)), np.zeros((1000, 60))
            a, b = variance()
            for g, z in monde(nom, voile).items():
                k = z["n"][:, 0] > 0
                i, c = np.array(z["ids"])[k] % 1000, (g - 1) // taille
                som[i, c] += (z["Y"] - z["E"])[k, 0]
                var[i, c] += np.interp(z["E"][k, 0], a, b)
                nb[i, c] += 1
            nb = np.maximum(nb, 1)
            _blocs[nom, voile, taille] = som / nb, var / nb ** 2
        moy, var = _blocs[nom, voile, taille]
        c = (np.array(w["gws"]) - 1) // taille
        i = np.array(w["ids"]) % 1000
        z = tirage(nom, v, cle, w["ids"], c)
        obs = moy[np.ix_(i, c)] + z * np.sqrt(var[np.ix_(i, c)] * (1 - x) / x)
        return np.where(w["n"] > 0, w["E"] + x * obs, 0)
    return f


def etats(connu=0.0, horizons=H, absents=False, cle=9):
    """Modèle à trois états ; avec probabilité `connu`, l'état réel est révélé."""
    def f(nom, voile, t, v, w):
        p = w["P"].copy()
        p[:, :, 1:] *= w["pres"][:, :, None]
        p[:, :, 0] = 1 - p[:, :, 1:].sum(2)
        e = etat_jeu(w["MIN"] / np.maximum(w["n"], 1))
        vrai = np.eye(3)[e]
        if absents:                      # on n'apprend que « joue » ou « ne joue pas »
            q = p[:, :, 1:] / np.maximum(p[:, :, 1:].sum(2, keepdims=True), 1e-9)
            vrai = np.concatenate([(e == 0)[:, :, None], q * (e > 0)[:, :, None]], 2)
        if connu:
            from scipy.stats import norm
            su = norm.cdf(tirage(nom, v, cle, w["ids"], w["gws"])) < connu
            su[:, horizons:] = False
            p = np.where(su[:, :, None], vrai, p)
        return np.where(w["n"] > 0, w["n"] * (p[:, :, 1] * w["mu1"] + p[:, :, 2] * w["mu2"]), 0)
    return f


def en_plus(f, sans):
    """Le service, plus ce que l'information change dans le modèle à trois états."""
    def g(*x):
        return x[-1]["E"] + f(*x) - sans(*x)
    return g


# --------------------------------------------------------------- rejouer ----

class Rejeu(S.Politique):
    nom = "rejeu"

    def __init__(self, nom, voile, v, modif):
        super().__init__(v)
        self.s, self.voile, self.modif = nom, voile, modif

    def commencer(self, saison):
        pass

    def previsions(self, vue, gws):
        w = monde(self.s, self.voile)[vue.gw]
        E = self.modif(self.s, self.voile, vue.gw, self.variation, w) if self.modif else w["E"]
        return {i: E[k, :len(gws)] for k, i in enumerate(w["ids"])}


def une(x):
    nom_conf, nom, v = x
    c = CONFIGS[nom_conf]
    avant = {k: getattr(S, k) for k in c.get("reglages", {})}
    budget = regles.BUDGET
    plan = S.plan_jokers
    try:
        for k, z in c.get("reglages", {}).items():
            setattr(S, k, z)
        regles.BUDGET = c.get("budget", budget)
        if c.get("plan"):
            S.plan_jokers = c["plan"](nom, v)
        voile = c.get("voile", False)
        s = saison(nom, voile)
        p = jouer(s, (c.get("classe") or Rejeu)(nom, voile, v, c.get("modif")))
    finally:
        S.plan_jokers, regles.BUDGET = plan, budget
        for k, z in avant.items():
            setattr(S, k, z)
    return nom, v, detail(p, s)


def detail(p, s):
    js = []
    for j in p.journees:
        e, d, vue = p.etats[j.gw], j.decision, s.vue(j.gw)
        js.append({"gw": j.gw, "points": j.points, "cout": j.cout, "banque": j.banque,
                   "equipe": d.equipe, "cap": d.capitaine, "vice": d.vice, "joker": d.joker,
                   "entrants": d.entrants, "sortants": d.sortants, "libres": e.libres,
                   "avant": dict(e.effectif),
                   "valeur": e.banque + sum(vue.prix[i] for i in e.effectif)})
    return js


class _Decisions:
    nom = "juge"

    def __init__(self, ds):
        self.d = {d["gw"]: Decision(**{k: z for k, z in d.items() if k != "gw"}) for d in ds}

    def commencer(self, saison):
        pass

    def decider(self, vue, etat):
        return self.d[vue.gw]


def depuis_le_juge(fichier, voile):
    """Les 12 parties déjà jouées par le juge, relues sans rien recalculer."""
    r = json.loads((RACINE / f"data/recherche/juge/resultats/{fichier}.json").read_text())
    out = {}
    for n, ps in r["decisions"].items():
        s = saison(n, voile)
        out[n] = [detail(jouer(s, _Decisions(ps[str(v)])), s) for v in range(len(ps))]
        assert [sum(j["points"] - j["cout"] for j in p) for p in out[n]] == [
            sum(p) for p in r["saisons"][n]["points"]]
    return out


def bases():
    for nom, f, voile in (("base", "062e1007c4fb12f7efc185d6", False),
                          ("base-cache", "819f1ea95e56828ab4f42930", True),
                          ("sans-blesses", "b39eff6ca5ad5556b097a637", False),
                          ("sans-blesses-cache", "828eb629f3b2517d4a60db9d", True)):
        garde(f"parties/{nom}", lambda: depuis_le_juge(f, voile))
        print(nom, resume(nom), flush=True)


def rejouer(noms, parties=None):
    """{conf: {saison: [partie]}} ; déjà joué : relu."""
    from multiprocessing import get_context
    a_faire = []
    for n in noms:
        k = parties or CONFIGS[n].get("parties", 4)
        ss = CONFIGS[n].get("saisons", SAISONS)
        if not (SORTIE / f"parties/{n}.pkl").exists():
            a_faire.append((n, [(n, s, v) for s in ss for v in range(k)]))
    if a_faire:
        # Tâches groupées par saison : chaque processus garde ses mondes en mémoire.
        t0 = time.time()
        with ProcessPoolExecutor(PROCESSUS, get_context("fork")) as ex:
            fs = {n: ex.map(une, xs, chunksize=max(1, CONFIGS[n].get("parties", 4))) for n, xs in a_faire}
            for n, it in fs.items():
                r = {}
                for s, v, js in it:
                    r.setdefault(s, []).append(js)
                garde(f"parties/{n}", lambda: r)
                print(f"{n:<28} {time.time() - t0:5.0f} s  {resume(n)}", flush=True)
    return {n: garde(f"parties/{n}", lambda: None) for n in noms}


def nets(n, k=None):
    """{saison: points nets par journée, moyenne des parties}."""
    r = garde(f"parties/{n}", lambda: None)
    return {s: np.mean([[j["points"] - j["cout"] for j in p] for p in ps[:k]], axis=0)
            for s, ps in r.items()}


def contre(a, ref="base"):
    """Écart par saison (points), IC 90 %, saisons gagnées ; mêmes parties des deux côtés."""
    ra = garde(f"parties/{a}", lambda: None)
    k = min(len(p) for p in ra.values())
    x, y = nets(a, k), nets(ref, k)
    e = [x[s] - y[s] for s in x]
    j = np.mean([len(z) for z in e])
    b, h = intervalle(e)
    return (np.concatenate(e).mean() * j, b * j, h * j, sum(z.sum() > 0 for z in e), len(e))


def resume(n):
    ref = CONFIGS[n].get("ref", "base")
    t = np.mean([z.sum() for z in nets(n).values()])
    if n == ref or not (SORTIE / f"parties/{ref}.pkl").exists():
        return f"{t:6.0f}"
    e, b, h, g, m = contre(n, ref)
    return f"{t:6.0f}  {e:+5.0f} ({b:+.0f} ; {h:+.0f}) par saison, {g}/{m} contre {ref}"


_plan = S.plan_jokers


def sans(*interdits):
    """Le même plan, où ces jokers ne sont jamais joués."""
    def f(nom, v):
        def plan(cal, depuis, dispo):
            return {g: j for g, j in _plan(cal, depuis, dispo).items() if j not in interdits}
        return plan
    return f


def au_hasard(*lesquels):
    """Ces jokers à des dates tirées au sort (fixes pour une partie), les autres au calendrier."""
    def f(nom, v):
        r = np.random.default_rng([v, SAISONS.index(nom), 77])
        dates_ = {}
        for f_, (a, b) in enumerate(regles.FENETRES):
            gws = [g for g in saison(nom).gws if max(2, a) <= g <= b]
            dates_[f_] = dict(zip(lesquels, r.permutation(gws)))

        def plan(cal, depuis, dispo):
            p = {g: j for g, j in _plan(cal, depuis, dispo).items() if j not in lesquels}
            for f_, d in dates_.items():
                for j, g in d.items():
                    if (f_, j) in dispo and g >= depuis:
                        p.setdefault(int(g), j)      # case prise : le joker saute
            return p
        return plan
    return f


def foule(nom, voile, t, v, w):
    return (1 + 6 * np.sqrt(w["part"]))[:, None] * w["n"]


_calages = {}


def calage(par="poste"):
    """Corrige biais et pente par poste et horizon, appris sur les cinq AUTRES saisons."""
    def f(nom, voile, t, v, w):
        if nom not in _calages:
            P = panneau()
            m = P["achetable"] & (P["s"] != SAISONS.index(nom)) & (P["E"] > 1)
            c = {}
            for q in (1, 2, 3, 4):
                for h in range(H):
                    k = m & (P["poste"] == q) & (P["h"] == h)
                    c[q, h] = np.polyfit((P["E"] / P["n"])[k], (P["Y"] / P["n"])[k], 1)
            _calages[nom] = c
        E = w["E"].copy()
        for q in (1, 2, 3, 4):
            for h in range(E.shape[1]):
                k = (w["poste"] == q) & (w["n"][:, h] > 0) & (E[:, h] > 1)
                a, b = _calages[nom][q, h]
                E[k, h] = a * E[k, h] + b * w["n"][k, h]
        return E
    return f


def defense(nom, voile, t, v, w):
    """2025-26 : ajoute les points de contribution défensive attendus, d'après le passé du joueur."""
    s, E = saison(nom), w["E"].copy()
    cle = (nom, t, "dc")
    if cle not in _calages:
        tot, nb = {}, {}
        par_poste = {q: [0.0, 3.0] for q in (1, 2, 3, 4)}
        for g in s.gws:
            if g < t:
                for i, l in s.lignes[g].items():
                    if l["minutes"] >= 60 and "defense" in l and l["matchs"] == 1:
                        cbi, tac, rec = l["defense"]
                        q = s.postes[i]
                        ok = q == 2 and cbi + tac >= 10 or q in (3, 4) and cbi + tac + rec >= 12
                        tot[i], nb[i] = tot.get(i, 0) + 2 * ok, nb.get(i, 0) + 1
                        par_poste[q][0] += 2 * ok
                        par_poste[q][1] += 1
        moy = {q: a / b for q, (a, b) in par_poste.items()}
        _calages[cle] = np.array([(tot.get(i, 0) + 6 * moy[s.postes[i]]) / (nb.get(i, 0) + 6) for i in w["ids"]])
    return E + _calages[cle][:, None] * w["P"][:, :, 2] * w["pres"] * w["n"]


def autre_modele(cle):
    def f(nom, voile, t, v, w):
        if (cle, nom) not in _calages:
            _calages[cle, nom] = garde(f"variante-{cle}-{nom}", lambda: None)
        d = lignes(nom)
        z = np.zeros_like(w["E"])
        k = np.flatnonzero(d["t"] == t)
        pos, col = {i: a for a, i in enumerate(w["ids"])}, {g: a for a, g in enumerate(w["gws"])}
        z[[pos[i] for i in d["i"][k]], [col[g] for g in d["g"][k]]] = _calages[cle, nom][k]
        return z * w["n"] * w["pres"]
    return f


def _variante(x):
    """Modèles volontairement moins bons, pour vérifier la courbe erreur -> points."""
    cle, nom = x

    def calcul():
        noms, X_, cols = None, None, list(range(len(S.NOMS)))
        if cle == "sans-foule":
            cols = [k for k, n in enumerate(S.NOMS) if n not in ("part", "part_achats", "elan", "ventes_relatives", "rang_part")]
        if cle == "une-saison":
            noms = [[n for n in S.SAISONS_ENTRAINEMENT if n != nom][SAISONS.index(nom) % 4]]
        X, y, _ = entrainement(nom, noms)
        X, Z = np.asfortranarray(X[:, cols]), np.asfortranarray(lignes(nom)["X"][:, cols])
        return np.mean([m.fit(X, y).predict(Z) for m in S.modeles()], axis=0)
    garde(f"variante-{cle}-{nom}", calcul)


def variantes():
    par_saisons(_variante, [(c, s) for c in ("sans-foule", "une-saison") for s in SAISONS])


CONFIGS = {
    "base": {"parties": 12},
    "base-cache": {"parties": 12, "voile": True},
    "sans-blesses": {}, "sans-blesses-cache": {"ref": "base-cache"},
    **{f"info-{x}": {"modif": info(x / 100)} for x in (1, 2, 5, 10, 20)},
    "info1-10": {"modif": info(.10, 1)},
    **{f"durable-{x}": {"modif": info_durable(x / 100)} for x in (5, 20)},
    "etats": {"modif": etats()},
    **{f"min-{x}": {"modif": etats(x / 100), "ref": "etats"} for x in (100,)},
    **{f"min1-{x}": {"modif": etats(x / 100, 1), "ref": "etats"} for x in (50, 100)},
    "absents1-100": {"modif": etats(1.0, 1, True), "ref": "etats"},
    **{f"{a}{b}": {"modif": en_plus(etats(*c), etats())} for a, b, c in (
        ("minutes", "1", (1.0, 1)), ("minutes", "5", (1.0, H)), ("minutes", "1-moitie", (.5, 1)),
        ("minutes", "1-quart", (.25, 1)), ("absents", "1", (1.0, 1, True)))},
    "lineaire": {"modif": lambda n, vo, t, v, w: w["lin"] * w["pres"]},
    "arbres": {"modif": lambda n, vo, t, v, w: w["arb"] * w["pres"]},
    "sans-foule": {"modif": autre_modele("sans-foule")},
    "une-saison": {"modif": autre_modele("une-saison")},
    "foule": {"modif": foule}, "foule-cache": {"modif": foule, "voile": True, "ref": "base-cache"},
    "calage": {"modif": calage()},
    "defense": {"modif": defense, "saisons": ("2025-26",), "parties": 12},
    "horizon-1": {"reglages": {"HORIZON": 1}}, "horizon-3": {"reglages": {"HORIZON": 3}},
    "sans-payants": {"reglages": {"MAX_PAYANTS": 0}},
    "budget-102": {"budget": 1020},
    **{f"{n}{c}": {"plan": p, "voile": bool(c), "ref": "base" + c} for c in ("", "-cache") for n, p in (
        ("aucun-joker", sans(*regles.JOKERS)), ("sans-wildcard", sans("wildcard")), ("sans-freehit", sans("freehit")),
        ("sans-bboost", sans("bboost")), ("sans-3xc", sans("3xc")),
        ("jokers-hasard", au_hasard("bboost", "3xc", "freehit", "wildcard")), ("wildcard-hasard", au_hasard("wildcard")))},
}


# ==================================================================== mesures ====

def ic(par_saison):
    """Moyenne par saison et IC 90 % à partir de {saison: [valeur par journée]}."""
    v = [np.asarray(z, float) for z in par_saison.values()]
    j = np.mean([len(z) for z in v])
    b, h = intervalle(v)
    return f"{np.concatenate(v).mean() * j:+7.0f} ({b * j:+.0f} ; {h * j:+.0f})"


def _fiches(s, gw, equipe):
    l = s.lignes[gw]
    return {i: regles.Fiche(s.postes[i], l[i]["points"], l[i]["minutes"] + l[i]["cartons"])
            if i in l else regles.Fiche(s.postes[i], 0, 0) for i in equipe}


def _ranger(quinze, note, poste):
    onze = S.meilleur_onze(quinze, note, poste)
    onze = sorted(onze, key=lambda i: (-note[i], i))
    return onze + sorted((i for i in quinze if i not in onze),
                         key=lambda i: (poste[i] != 1, -note[i], i))


def _notes(nom, v, w, tirages=8):
    """Façons de classer les joueurs d'une même équipe, pour la journée en cours."""
    k = w["n"][:, 0] > 0
    e = w["E"][:, 0]
    out = {"service": [e], "foule": [w["part"] * k], "prix": [w["prix"] * k + 1e-3 * e],
           "linéaire": [w["lin"][:, 0] * w["pres"][:, 0]], "arbres": [w["arb"][:, 0] * w["pres"][:, 0]],
           "sans blessés": [w["brut"][:, 0]], "minutes parfaites": [etats(1.0, 1)(nom, 0, 0, v, w)[:, 0]],
           "absents connus": [etats(1.0, 1, True)(nom, 0, 0, v, w)[:, 0]],
           "trois états": [etats()(nom, 0, 0, v, w)[:, 0]], "après coup": [w["Y"][:, 0]]}
    for x in (5, 10, 20):
        out[f"erreur -{x} %"] = [info(x / 100, 1, 100 + q)(nom, 0, 0, v, w)[:, 0] for q in range(tirages)]
    return out


def _jour(x):
    """Capitaine, onze et banc d'une saison : gain contre le service, à effectif identique."""
    nom, base = x
    s, W = saison(nom, base.endswith("cache")), monde(nom, base.endswith("cache"))
    parties = garde(f"parties/{base}", lambda: None)[nom]
    G = {}
    for v, p in enumerate(parties):
        for a, j in enumerate(p):
            w = W[j["gw"]]
            pos = {i: k for k, i in enumerate(w["ids"])}
            eq, fi = j["equipe"], _fiches(s, j["gw"], j["equipe"])
            poste = {i: s.postes[i] for i in eq}
            mult = 2 if j["joker"] == "3xc" else 1

            def brassard(c, vi):
                return mult * fi[c if fi[c].presence > 0 else vi].points

            def onze(e):
                return sum(fi[i].points for i in (e if j["joker"] == "bboost" else regles.onze_final(e, fi)))
            c0, o0 = brassard(j["cap"], j["vice"]), onze(eq)
            for cle, notes in _notes(nom, v, w).items():
                gc, go = 0, 0
                for note in notes:
                    z = {i: note[pos[i]] for i in eq}
                    r = sorted(eq[:11], key=lambda i: (-z[i], i))
                    gc += (brassard(r[0], r[1]) - c0) / len(notes)
                    go += (onze(_ranger(eq, z, poste)) - o0) / len(notes)
                G.setdefault(("capitaine", cle), np.zeros((len(parties), len(p))))[v, a] = gc
                G.setdefault(("onze et banc", cle), np.zeros((len(parties), len(p))))[v, a] = go
            banc = eq[11:]
            from itertools import permutations
            ordres = [onze(eq[:12] + list(q)) for q in permutations(banc[1:])]
            for cle, g in (("meilleur ordre après coup", max(ordres)), ("ordre au hasard", np.mean(ordres)),
                           ("pire ordre", min(ordres)), ("aucun banc", sum(fi[i].points for i in eq[:11]))):
                G.setdefault(("ordre du banc", cle), np.zeros((len(parties), len(p))))[v, a] = g - o0
            G.setdefault(("niveau", "points du brassard"), np.zeros((len(parties), len(p))))[v, a] = c0
            G.setdefault(("niveau", "points du onze"), np.zeros((len(parties), len(p))))[v, a] = o0
            G.setdefault(("niveau", "points laissés sur le banc"), np.zeros((len(parties), len(p))))[v, a] = (
                sum(fi[i].points for i in eq) - o0)
            G.setdefault(("niveau", "transferts payés"), np.zeros((len(parties), len(p))))[v, a] = -j["cout"]
    return nom, {k: z.mean(0) for k, z in G.items()}


def par_saisons(f, taches):
    from multiprocessing import get_context
    with ProcessPoolExecutor(PROCESSUS, get_context("fork")) as ex:
        return list(ex.map(f, taches))


def mesure_jour(base="base"):
    variance()
    r = garde(f"jour-{base}", lambda: dict(par_saisons(_jour, [(s, base) for s in SAISONS])))
    for k in r[SAISONS[0]]:
        print(f"{k[0]:<15}{k[1]:<28}{ic({s: r[s][k] for s in SAISONS})}")


def mesure_transferts(base="base"):
    """Chaque transfert, apparié au vendu du même poste : points réels et prévus, 1 à 10 journées."""
    T = []
    for nom in SAISONS:
        s, W = saison(nom, base.endswith("cache")), monde(nom, base.endswith("cache"))
        pts = lambda i, g: s.lignes[g].get(i, {}).get("points", 0) if g in s.lignes else 0   # noqa: E731
        for v, p in enumerate(garde(f"parties/{base}", lambda: None)[nom]):
            for j in p:
                if not j["avant"] or not j["entrants"]:
                    continue
                t, w = j["gw"], W[j["gw"]]
                pos = {i: k for k, i in enumerate(w["ids"])}
                pr = lambda i: float((w["E"][pos[i]] * S.ACTUALISATION ** np.arange(len(w["gws"]))).sum())  # noqa: E731
                paires = []
                for po in (1, 2, 3, 4):
                    e = sorted((i for i in j["entrants"] if s.postes[i] == po), key=lambda i: -pr(i))
                    o = sorted((i for i in j["sortants"] if s.postes[i] == po), key=lambda i: -pr(i))
                    paires += list(zip(e, o))
                paires.sort(key=lambda x: -(pr(x[0]) - pr(x[1])))
                payes = j["cout"] // 4
                for r, (e, o) in enumerate(paires):
                    T.append({"s": nom, "v": v, "gw": t, "joker": j["joker"] or "", "poste": s.postes[e],
                              "paye": r >= len(paires) - payes, "cout": j["cout"], "nb": len(paires),
                              "prevu": pr(e) - pr(o), "libres": j["libres"],
                              "blesse": w["pres"][pos[o], 0] < .5,
                              **{f"g{n}": sum(pts(e, g) - pts(o, g) for g in range(t, t + n)) for n in (1, 3, 5, 10)},
                              **{f"e{n}": sum(pts(e, g) for g in range(t, t + n)) for n in (5,)},
                              "restant": sum(g >= t for g in s.gws)})
    return T


def montrer_transferts(base="base"):
    T = garde(f"transferts-{base}", lambda: mesure_transferts(base))
    np.random.seed(0)

    def ligne(titre, f):
        t = [x for x in T if f(x)]
        n = len({(x["s"], x["v"]) for x in T})
        # incertitude : on retire des saisons-journées entières
        gr = {}
        for x in t:
            gr.setdefault((x["s"], x["gw"]), []).append(x)
        gr = list(gr.values())
        out = f"{titre:<36}{len(t) / n:6.1f}/saison  prévu {np.mean([x['prevu'] for x in t]):+5.2f}"
        for c in ("g1", "g3", "g5", "g10"):
            a = np.array([[sum(x[c] for x in g), len(g)] for g in gr], float)
            k = np.random.randint(0, len(a), (1000, len(a)))
            b = a[k].sum(1)
            q = np.quantile(b[:, 0] / b[:, 1], (.05, .95))
            out += f"  {c} {a[:, 0].sum() / a[:, 1].sum():+5.2f} ({q[0]:+.1f};{q[1]:+.1f})"
        print(out)
    normal = lambda x: x["joker"] not in ("wildcard", "freehit")                   # noqa: E731
    ligne("tous, hors wildcard et free hit", normal)
    ligne("gratuits", lambda x: normal(x) and not x["paye"])
    ligne("payants (−4, non déduit)", lambda x: normal(x) and x["paye"])
    ligne("wildcard", lambda x: x["joker"] == "wildcard")
    ligne("vendu blessé (présence < 50 %)", lambda x: normal(x) and x["blesse"])
    ligne("vendu disponible", lambda x: normal(x) and not x["blesse"])
    for a, b in ((-9, 1.5), (1.5, 3), (3, 5), (5, 99)):
        ligne(f"gain prévu {a} à {b}", lambda x: normal(x) and a <= x["prevu"] < b)
    for a, b in ((2, 10), (11, 19), (20, 29), (30, 38)):
        ligne(f"J{a} à J{b}", lambda x: normal(x) and a <= x["gw"] <= b)
    for q in (1, 2, 3, 4):
        ligne(f"poste {q}", lambda x: normal(x) and x["poste"] == q)
    r = garde(f"parties/{base}", lambda: None)
    for s in SAISONS:
        print(s, "valeur d'effectif J2, J20, J38 :", [round(np.mean([[j["valeur"] for j in p if j["gw"] == g][0]
              for p in r[s]]) / 10, 1) for g in (2, 20, 38)],
              "payé par saison", np.mean([sum(j["cout"] for j in p) for p in r[s]]))


# ------------------------------------------------------- qualité des prévisions ----

def panneau(voile=False):
    """Une ligne par (saison, décision, joueur, horizon) dont le club joue."""
    def calcul():
        C = {k: [] for k in ("s", "t", "i", "h", "E", "brut", "lin", "arb", "pres", "n", "Y", "MIN",
                             "poste", "prix", "part", "club", "etats", "p2", "achetable")}
        for a, nom in enumerate(SAISONS):
            for t, w in monde(nom, voile).items():
                tot = w["E"].sum(1)
                bon = np.zeros(len(tot), bool)
                bon[np.argsort(-w["part"])[:150]] = True
                bon[np.argsort(-tot)[:150]] = True
                et = etats()(nom, voile, t, 0, w)
                x, h = np.nonzero(w["n"] > 0)
                C["s"].append(np.full(len(x), a)), C["t"].append(np.full(len(x), t))
                C["i"].append(np.array(w["ids"])[x])
                C["h"].append(np.array(w["gws"])[h] - t)
                for k in ("E", "brut", "lin", "arb", "pres", "n", "Y", "MIN"):
                    C[k].append(w[k][x, h])
                for k in ("poste", "prix", "part", "club"):
                    C[k].append(w[k][x])
                C["etats"].append(et[x, h])
                C["p2"].append(w["P"][x, h, 2] * w["pres"][x, h])
                C["achetable"].append(bon[x])
        return {k: np.concatenate(v) for k, v in C.items()}
    return garde(f"panneau{'-voile' if voile else ''}", calcul)


def boot(grappes, *v, f=None, tirages=300):
    """IC 90 % en tirant des grappes (saison-journée) avec remise ; v : sommes par ligne."""
    u, inv = np.unique(grappes, return_inverse=True)
    S_ = np.stack([np.bincount(inv, z, len(u)) for z in v])
    r = np.random.default_rng(0).integers(0, len(u), (tirages, len(u)))
    q = np.array([f(*S_[:, k].sum(1)) for k in r])
    return f(*S_.sum(1)), *np.quantile(q, (.05, .95), axis=0)


def biais(P, m, g=None):
    """biais (réel − prévu) avec IC, pente réel/prévu, par match."""
    e, y = P["E"][m], P["Y"][m]
    gr = P["s"][m] * 100 + P["t"][m] + P["h"][m]
    b, lo, hi = boot(gr, y - e, np.ones(len(e)), f=lambda a, n: a / n)
    pente = np.cov(e, y)[0, 1] / e.var()
    r2 = 1 - ((y - e) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return f"n={m.sum():7d} prévu {e.mean():5.2f} réel {y.mean():5.2f}  écart {b:+.2f} ({lo:+.2f};{hi:+.2f})  pente {pente:.2f}  R² {r2:.3f}"


def mesure_previsions(cache=""):
    P = panneau(cache == "cache")
    A = P["achetable"]
    h0 = P["h"] == 0
    joue = P["E"] > 1.0
    M = A & joue
    noms = {1: "gardiens", 2: "défenseurs", 3: "milieux", 4: "attaquants"}

    def t(titre, m):
        if m.sum() > 50:
            print(f"{titre:<34}{biais(P, m)}")
    print("-- toutes lignes, h0"), t("tous", h0), t("achetables", h0 & A), t("achetables prévus > 1", h0 & M)
    print("-- horizon")
    for h in range(H):
        t(f"dans {h} journée(s)", M & (P["h"] == h))
    print("-- poste (h0) puis horizon 1-4")
    for q in noms:
        t(noms[q], M & h0 & (P["poste"] == q))
    for q in noms:
        t(noms[q] + " h1-4", M & ~h0 & (P["poste"] == q))
    print("-- poste × saison (h0)")
    for a, s in enumerate(SAISONS):
        for q in noms:
            t(f"{s} {noms[q]}", M & h0 & (P["poste"] == q) & (P["s"] == a))
    print("-- prix")
    for q in noms:
        for a, b in ((0, 45), (45, 55), (55, 70), (70, 90), (90, 200)):
            t(f"{noms[q]} {a / 10}-{b / 10}", M & h0 & (P["poste"] == q) & (P["prix"] >= a) & (P["prix"] < b))
    print("-- niveau prévu, match simple")
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 8), (8, 20)):
        for hh, k in (("h0", h0), ("h1-4", ~h0)):
            t(f"prévu {a}-{b} {hh}", A & k & (P["n"] == 1) & (P["E"] >= a) & (P["E"] < b))
    print("-- journées doubles")
    for hh, k in (("h0", h0), ("h1-4", ~h0)):
        t("double " + hh, M & k & (P["n"] == 2)), t("simple " + hh, M & k & (P["n"] == 1))
        t("double, prévu > 6 " + hh, M & k & (P["n"] == 2) & (P["E"] > 6))
    print("-- moment")
    for a, b in ((1, 1), (2, 4), (5, 10), (11, 19), (20, 29), (30, 38)):
        t(f"J{a}-{b}", M & h0 & (P["t"] >= a) & (P["t"] <= b))
        t(f"J{a}-{b} E>4", M & h0 & (P["t"] >= a) & (P["t"] <= b) & (P["E"] > 4) & (P["n"] == 1))
    print("-- présence annoncée")
    for x in (.25, .5, .75):
        t(f"annoncé {x:.0%}", A & h0 & (np.abs(P["pres"] - x) < .01) & (P["brut"] > 1.5))
    t("annoncé 0 %, puis retour h1-4", A & ~h0 & (P["pres"] < 1) & (P["pres"] > 0) & (P["brut"] > 1.5))
    print("-- part des managers")
    for a, b in ((0, .01), (.01, .05), (.05, .15), (.15, .3), (.3, 2)):
        t(f"part {a}-{b}", M & h0 & (P["part"] >= a) & (P["part"] < b))
    print("-- R² des composantes, achetables, h0")
    for c in ("E", "brut", "lin", "arb", "etats"):
        m = A & h0
        e, y = P[c][m], P["Y"][m]
        print(f"  {c:<6} R² {1 - ((y - e) ** 2).sum() / ((y - y.mean()) ** 2).sum():.4f}  err² {((y - e) ** 2).mean():.3f}"
              f"  parmi ceux qui jouent : {np.corrcoef(e[P['MIN'][m] > 0], y[P['MIN'][m] > 0])[0, 1] ** 2:.4f}")


def malediction(base="base"):
    """Ce que le système croit de ce qu'il choisit, contre ce qui arrive."""
    L = {}
    for nom in SAISONS:
        s, W = saison(nom, base.endswith("cache")), monde(nom, base.endswith("cache"))
        for v, p in enumerate(garde(f"parties/{base}", lambda: None)[nom]):
            for j in p:
                w = W[j["gw"]]
                pos = {i: k for k, i in enumerate(w["ids"])}
                k = lambda q: np.array([pos[i] for i in q], int)                  # noqa: E731
                for cle, q in (("onze", j["equipe"][:11]), ("banc", j["equipe"][11:]), ("capitaine", [j["cap"]]),
                               ("achetés", j["entrants"] if j["avant"] else []), ("vendus", j["sortants"]),
                               ("effectif J1", [] if j["avant"] else j["equipe"])):
                    for x in k(q):
                        for h, g in enumerate(w["gws"]):
                            if w["n"][x, h]:
                                L.setdefault((cle, "h0" if h == 0 else "h1-4"), []).append(
                                    (w["E"][x, h], w["Y"][x, h], SAISONS.index(nom) * 100 + g, w["poste"][x],
                                     w["MIN"][x, h] == 0))
    for k, x in L.items():
        x = np.array(x, float)
        b, lo, hi = boot(x[:, 2], x[:, 1] - x[:, 0], np.ones(len(x)), f=lambda a, n: a / n)
        print(f"{k[0]:<12}{k[1]:<5} prévu {x[:, 0].mean():5.2f} réel {x[:, 1].mean():5.2f} écart {b:+.2f} ({lo:+.2f};{hi:+.2f})"
              f"  absents {x[:, 4].mean():.1%}  par poste " + " ".join(
                  f"{(x[x[:, 3] == q, 1] - x[x[:, 3] == q, 0]).mean():+.2f}" for q in (1, 2, 3, 4) if (x[:, 3] == q).any()))


# ------------------------------------------ d'où vient l'erreur, information par information ----

def echelle():
    """Erreur² (journée en cours, joueurs achetables, un match) quand on ajoute une information.

    Régression apprise sur les cinq autres saisons ; une ligne « connue avant » est réaliste,
    une ligne « après coup » est un plafond."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    P = panneau()
    m = P["achetable"] & (P["h"] == 0) & (P["n"] == 1)
    P = {k: v[m] for k, v in P.items()}
    N = len(P["E"])
    X = {k: np.full(N, np.nan) for k in ("lp", "lc", "su", "xgp", "xgc", "bp", "bc", "xg", "xa", "buts", "passes", "dom",
                                         "fa", "fd", "aa", "ad", "niveau")}
    for a, nom in enumerate(SAISONS):
        s = saison(nom)
        cote = {}
        for l in marche._cotes(nom):
            if l["buts_dom"]:
                d, e, su = int(l["club_dom"]), int(l["club_ext"]), 0
                cote[int(l["gw"]), d] = (float(l["buts_dom"]), float(l["buts_ext"]), l)
                cote[int(l["gw"]), e] = (float(l["buts_ext"]), float(l["buts_dom"]), l)
        sus = {g: {c for x in marche.buts_attendus(nom, g) for c in x} for g in s.gws}
        eq = {(l["gw"], l["club"]): (l["xg_pour"], l["xg_contre"]) for l in marche._table("equipes", nom)}
        res = {}
        for z in s.matchs:
            res[z.gw, z.domicile] = (z.buts_dom, z.buts_ext, 1)
            res[z.gw, z.exterieur] = (z.buts_ext, z.buts_dom, 0)
        # Suite de la saison seulement : « tous les matchs sauf celui-ci » donnerait un lien
        # négatif artificiel avec ce match.
        def force(c, g):
            z = [v for (j, d), v in eq.items() if d == c and j > g and None not in v]
            return (np.mean([v[0] for v in z]), np.mean([v[1] for v in z])) if len(z) > 4 else (np.nan, np.nan)
        fz = {(c, g): force(c, g) for c in s.clubs for g in s.gws}
        contre_ = {}
        for z in s.matchs:
            contre_[z.gw, z.domicile], contre_[z.gw, z.exterieur] = z.exterieur, z.domicile
        fj = {}
        for i in {int(x) for x in P["i"][P["s"] == a]}:
            h_ = {g: (l["points"], l["matchs"], l["minutes"]) for g in s.gws if (l := s.lignes[g].get(i))}
            fj[i] = h_
        for k in np.flatnonzero(P["s"] == a):
            g, c = int(P["t"][k]), int(P["club"][k])
            X["fa"][k], X["fd"][k] = fz[c, g]
            X["aa"][k], X["ad"][k] = fz[contre_[g, c], g]
            z = [v for j, v in fj[int(P["i"][k])].items() if j > g]
            X["niveau"][k] = 90 * sum(v[0] for v in z) / (sum(v[2] for v in z) + 90)
            if (g, c) in cote:
                X["lp"][k], X["lc"][k], _ = cote[g, c]
            X["su"][k] = c in sus[g]
            if (g, c) in eq and None not in eq[g, c]:
                X["xgp"][k], X["xgc"][k] = eq[g, c]
            X["bp"][k], X["bc"][k], X["dom"][k] = res[g, c]
            l = s.lignes[g].get(int(P["i"][k]))
            if l:
                X["buts"][k], X["passes"][k] = l["buts"], l["passes"]
                if l["a_xg"]:
                    X["xg"][k], X["xa"][k] = l["xg"], l["xa"]
    et = etat_jeu(P["MIN"])
    base = [P["E"], P["lin"], P["arb"], P["poste"], P["prix"], P["p2"], P["brut"]]
    y = P["Y"]
    suj = np.where(X["su"] == 1, X["lp"], np.nan), np.where(X["su"] == 1, X["lc"], np.nan)
    blocs = {
        "recalibrage seul": [], "cotes connues 16 h avant": list(suj), "toutes les cotes d'avant-match": [X["lp"], X["lc"]],
        "vraie force des clubs, suite de la saison": [X["fa"], X["fd"], X["aa"], X["ad"]],
        "vrai niveau du joueur, suite de la saison": [X["niveau"]],
        "MINUTES (0 / 1-59 / 60+) après coup": [et],
        "xG des deux équipes après coup": [X["xgp"], X["xgc"]],
        "score exact après coup": [X["bp"], X["bc"]],
        "minutes + xG d'équipe": [et, X["xgp"], X["xgc"]],
        "minutes + score": [et, X["bp"], X["bc"]],
        "minutes + score + xG et xA du joueur": [et, X["bp"], X["bc"], X["xg"], X["xa"]],
        "minutes + score + buts et passes du joueur": [et, X["bp"], X["bc"], X["buts"], X["passes"]]}
    print(f"{N} lignes. Erreur² du service : {np.mean((y - P['E']) ** 2):.3f} ; variance totale {y.var():.3f}")
    ref = None
    xg_ok = P["s"] >= 3
    for cle, b in blocs.items():
        Z = np.column_stack(base + b)
        pr = np.zeros(N)
        for a in range(6):
            tr = P["s"] != a
            if "xG et xA du joueur" in cle:
                tr &= xg_ok
            r = HistGradientBoostingRegressor(max_iter=80, learning_rate=0.06, max_leaf_nodes=12, min_samples_leaf=200,
                                              l2_regularization=10, random_state=0).fit(Z[tr], (y - P["E"])[tr])
            k = P["s"] == a
            pr[k] = P["E"][k] + r.predict(Z[k])
        e = (y - pr) ** 2
        if ref is None:
            ref = e
        d, lo, hi = boot(P["s"] * 100 + P["t"], ref - e, ref, f=lambda a, b: 100 * a / b)
        k = P["MIN"] >= 60
        print(f"{cle:<46} erreur² {e.mean():6.3f}  baisse {d:+5.1f} % ({lo:+.1f};{hi:+.1f})"
              f"  2023-26 : {100 * (1 - e[xg_ok].mean() / ref[xg_ok].mean()):+5.1f} %"
              f"  défenseurs+gardiens {100 * (1 - e[P['poste'] < 3].mean() / ref[P['poste'] < 3].mean()):+5.1f} %"
              f"  off. {100 * (1 - e[P['poste'] > 2].mean() / ref[P['poste'] > 2].mean()):+5.1f} %")
    # Part minutes / part jeu : variance expliquée
    mu = etats_moyens(P, et)
    print("erreur² = part minutes + part jeu une fois l'état connu :",
          f"{np.mean((P['E'] - mu) ** 2):.3f} + {np.mean((y - mu) ** 2):.3f} (croisé {2 * np.mean((P['E'] - mu) * (mu - y)):+.3f})")
    for q in (1, 2, 3, 4):
        k = P["poste"] == q
        print(f"  poste {q} : {np.mean((P['E'] - mu)[k] ** 2):.3f} + {np.mean((y - mu)[k] ** 2):.3f}")
    print("P(60 min) prévue / réelle par tranche :", [
        (round(P["p2"][k].mean(), 2), round((P["MIN"][k] >= 60).mean(), 2), int(k.sum()))
        for a in np.arange(0, 1, .1) if (k := (P["p2"] >= a) & (P["p2"] < a + .1)).sum() > 50])
    print("Brier 60 min :", np.mean((P["p2"] - (P["MIN"] >= 60)) ** 2), "sans info", np.var(P["MIN"] >= 60))


def etats_moyens(P, et):
    """Prévision si l'état de jeu est connu : moyennes du modèle à trois états."""
    mu1, mu2 = np.zeros(len(et)), np.zeros(len(et))
    for a, nom in enumerate(SAISONS):
        W = monde(nom)
        for t, w in W.items():
            k = np.flatnonzero((P["s"] == a) & (P["t"] == t))
            pos = {i: z for z, i in enumerate(w["ids"])}
            x = np.array([pos[i] for i in P["i"][k]], int)
            if len(k):
                mu1[k], mu2[k] = w["mu1"][x, 0], w["mu2"][x, 0]
    return np.where(et == 0, 0, np.where(et == 1, mu1, mu2))


def hasard_pur(base="base", tirages=200):
    """Ce que gagnerait « le meilleur après coup » si nos prévisions étaient PARFAITES.

    Chaque joueur reçoit le vrai score d'un joueur du même poste à qui on prévoyait autant."""
    P = panneau()
    m = (P["h"] == 0) & (P["n"] > 0)
    pools = {}
    for q in (1, 2, 3, 4):
        for d in (1, 2):
            k = m & (P["poste"] == q) & (P["n"] == d)
            o = np.argsort(P["E"][k], kind="stable")
            pools[q, d] = P["E"][k][o], P["Y"][k][o], P["MIN"][k][o]
    r = np.random.default_rng(0)
    out = {}
    for nom in SAISONS:
        s, W = saison(nom), monde(nom)
        z = []
        for v, p in enumerate(garde(f"parties/{base}", lambda: None)[nom][:4]):
            for j in p:
                w = W[j["gw"]]
                pos = {i: k for k, i in enumerate(w["ids"])}
                gc = go = gb = 0
                tirer = {}
                for i in j["equipe"]:
                    q, d = s.postes[i], min(2, int(w["n"][pos[i], 0]))
                    if d == 0:
                        tirer[i] = np.zeros(tirages), np.zeros(tirages)
                        continue
                    E, Y, M_ = pools[q, d]
                    c = np.searchsorted(E, w["E"][pos[i], 0])
                    L = min(60, len(E) // 4)
                    k = r.integers(max(0, c - L), min(len(E), c + L), tirages)
                    tirer[i] = Y[k] + w["E"][pos[i], 0] - E[k], M_[k]
                mult = 2 if j["joker"] == "3xc" else 1
                gc = mult * (np.max([tirer[i][0] for i in j["equipe"][:11]], 0) - tirer[j["cap"]][0]).mean()
                for q in range(min(tirages, 25)):
                    fi = {i: regles.Fiche(s.postes[i], tirer[i][0][q], tirer[i][1][q]) for i in j["equipe"]}
                    if j["joker"] == "bboost":
                        continue
                    best = S.meilleur_onze(j["equipe"], {i: fi[i].points for i in fi}, s.postes)
                    go += (sum(fi[i].points for i in best) - sum(fi[i].points for i in regles.onze_final(j["equipe"], fi))) / 25
                z.append((v, gc, go))
        z = np.array(z)
        out[nom] = [z[z[:, 0] == v][:, 1:].sum(0) for v in np.unique(z[:, 0])]
    a = np.array([np.mean(x, 0) for x in out.values()])
    print("Après coup, avec des prévisions parfaites : capitaine", a[:, 0].round(), a[:, 0].mean().round(),
          " onze", a[:, 1].round(), a[:, 1].mean().round())


def persistance(cache=""):
    """Reste-t-il dans l'erreur quelque chose qui se répète ? Covariance d'une journée à l'autre.

    Une covariance nulle : le modèle a déjà tout tiré du passé du joueur. Le rapport avec la
    variance donne la baisse d'erreur² qu'un modèle parfait sur ce point pourrait encore gagner."""
    P = panneau()
    m = P["achetable"] & (P["h"] == 0) & (P["n"] == 1) & (P["E"] > 1.5)
    s_, t_, i_ = P["s"][m], P["t"][m], P["i"][m]
    et = etat_jeu(P["MIN"][m])
    Q = {k: v[m] for k, v in P.items()}
    mu = etats_moyens(Q, et)
    y, E = Q["Y"], Q["E"]
    joue = et == 2
    series = {"erreur totale": (y - E, np.ones(len(y), bool)), "part minutes": (mu - E, np.ones(len(y), bool)),
              "part jeu (60 min et plus)": (y - mu, joue)}
    for q, n in ((1, "gardiens"), (2, "défenseurs"), (3, "milieux"), (4, "attaquants")):
        series[f"part jeu, {n}"] = (y - mu, joue & (Q["poste"] == q))
    series["part jeu, prix ≥ 8"] = (y - mu, joue & (Q["prix"] >= 80))
    series["part jeu, linéaire, prix ≥ 8"] = (y - Q["lin"], joue & (Q["prix"] >= 80))
    series["part jeu, arbres, prix ≥ 8"] = (y - Q["arb"], joue & (Q["prix"] >= 80))
    for cle, (r, k) in series.items():
        r = r.copy()
        for g in np.unique((s_ * 100 + t_)):                       # effet commun de la journée ôté
            z = k & (s_ * 100 + t_ == g)
            if z.any():
                r[z] -= r[z].mean()
        A = np.full((6, 1000, 40), np.nan)
        A[s_[k], i_[k] % 1000, t_[k]] = r[k]
        out = []
        for a, b in ((1, 1), (2, 4), (5, 9), (10, 18)):
            u = [(A[:, :, :-l] * A[:, :, l:]) for l in range(a, b + 1)]
            par = np.array([[np.nansum(z[q]) for q in range(6)] for z in u]).sum(0)
            nb = np.array([[np.sum(~np.isnan(z[q])) for q in range(6)] for z in u]).sum(0)
            v = par.sum() / nb.sum()
            se = np.std(par / nb) / 6 ** .5
            out.append(f"{a}-{b} j. {100 * v / r[k].var():+5.2f} % (±{100 * 1.65 * se / r[k].var():.2f})")
        print(f"{cle:<32} variance {r[k].var():5.2f}  " + "  ".join(out))


def persistance_clubs():
    """La même question pour les clubs : l'erreur moyenne d'une défense ou d'une attaque se répète-t-elle ?"""
    P = panneau()
    m = (P["h"] == 0) & (P["n"] == 1) & (P["MIN"] >= 60) & P["achetable"]
    for cle, q in (("défenses", (1, 2)), ("attaques", (3, 4))):
        k = m & np.isin(P["poste"], q)
        r = P["Y"] - P["E"]
        A, N = np.zeros((6, 21, 40)), np.zeros((6, 21, 40))
        ix = P["s"][k], P["club"][k].astype(int), P["t"][k]
        np.add.at(A, ix, r[k]), np.add.at(N, ix, 1)
        A = np.where(N > 1, A / np.maximum(N, 1), np.nan)
        A -= np.nanmean(A, 1, keepdims=True)
        for a, b in ((1, 1), (2, 5), (6, 12), (13, 20)):
            z = [np.nansum([np.nansum(A[s, :, :-l] * A[s, :, l:]) for l in range(a, b + 1)])
                 / np.sum([np.sum(~np.isnan(A[s, :, :-l] * A[s, :, l:])) for l in range(a, b + 1)]) for s in range(6)]
            print(f"{cle} écart {a}-{b} journées : covariance {np.mean(z):+.3f} (±{1.65 * np.std(z) / 6 ** .5:.3f}) sur une variance de {np.nanvar(A):.2f}")


def _erreurs(x):
    """Baisse d'erreur² d'une configuration, sans rejouer."""
    n, nom = x
    c, tot, n1 = CONFIGS[n], np.zeros(4), 0
    for t, w in monde(nom).items():
        z = w["E"].sum(1)
        bon = np.zeros(len(z), bool)
        bon[np.argsort(-w["part"])[:150]] = bon[np.argsort(-z)[:150]] = True
        k = bon[:, None] & (w["n"] > 0)
        E = c["modif"](nom, False, t, 0, w) if c.get("modif") else w["E"]
        a, b = ((w["Y"] - w["E"]) ** 2 * k), ((w["Y"] - E) ** 2 * k)
        tot += [a[:, 0].sum(), b[:, 0].sum(), a.sum(), b.sum()]
        n1 += k.sum()
    return n, nom, tot


def courbe(*noms):
    """Erreur² en moins et points en plus, configuration par configuration."""
    noms = noms or [n for n in CONFIGS if (CONFIGS[n].get("modif") and n not in ("foule",) and not CONFIGS[n].get("voile")
                    and "saisons" not in CONFIGS[n] and (SORTIE / f"parties/{n}.pkl").exists())]
    r = {}
    for n, nom, t in par_saisons(_erreurs, [(n, s) for s in SAISONS for n in noms]):
        r[n] = r.get(n, 0) + t
    for n in noms:
        t = r[n]
        e, b, h, g, m = contre(n, "base")
        print(f"{n:<16} erreur² en moins : jour même {100 * (1 - t[1] / t[0]):+6.2f} %, cinq journées {100 * (1 - t[3] / t[2]):+6.2f} %"
              f"   points {e:+5.0f} ({b:+.0f} ; {h:+.0f})  {g}/{m}")


def angles_morts(seuil="2.5"):
    """Ce qui explique encore l'erreur : une variable à la fois, puis stabilité par saison.

    Points gagnés par match entre le quart du haut et le quart du bas de la variable, à
    prévision égale (l'effet de la prévision elle-même est retiré)."""
    P = panneau()
    m = (P["h"] == 0) & (P["n"] == 1) & (P["E"] > float(seuil)) & P["achetable"] & (P["t"] > 4)
    P = {k: v[m] for k, v in P.items()}
    N = len(P["E"])
    V = {}
    for a, nom in enumerate(SAISONS):
        s, d = saison(nom), lignes(nom)
        k = np.flatnonzero(P["s"] == a)
        X = {(t, i): z for t, g, i, z in zip(d["t"], d["g"], d["i"], range(len(d["t"]))) if t == g}
        L = np.array([X[t, i] for t, i in zip(P["t"][k], P["i"][k])])
        for c, n in enumerate(S.NOMS):
            V.setdefault(n, np.full(N, np.nan))[k] = d["X"][L, c]
        for z in k:
            t, i = int(P["t"][z]), int(P["i"][z])
            hist = [s.lignes[g][i] for g in s.gws if g < t and i in s.lignes[g]]
            der = hist[-1]["points"] if hist else np.nan
            moy = np.mean([l["points"] for l in hist]) if hist else np.nan
            for n, x in (("points du dernier match", der), ("moyenne de saison", moy), ("dernier match moins moyenne", der - moy),
                         ("moyenne des 5 derniers", np.mean([l["points"] for l in hist[-5:]]) if hist else np.nan),
                         ("matchs à 60 min sur 5", np.mean([l["minutes"] >= 60 for l in hist[-5:]]) if hist else np.nan)):
                V.setdefault(n, np.full(N, np.nan))[z] = x
        tir = {}
        for t in np.unique(P["t"][k]):
            e = dates.etat_joueurs(nom, int(t))
            tir[t] = {i for i, j in e["joueurs"].items() if j["penalties_order"] == 1} if e else set()
            cor = {i for i, j in e["joueurs"].items() if j["corners_and_indirect_freekicks_order"] == 1} if e else set()
            for z in k[P["t"][k] == t]:
                V.setdefault("tire les penalties", np.zeros(N))[z] = P["i"][z] in tir[t]
                V.setdefault("tire les corners", np.zeros(N))[z] = P["i"][z] in cor
        for z in k:
            c = int(P["club"][z])
            V.setdefault("club promu", np.zeros(N))[z] = c not in s.clubs_precedents
    V["linéaire − arbres"] = P["lin"] - P["arb"]
    V["écart des deux modèles"] = np.abs(P["lin"] - P["arb"])
    r = P["Y"] - P["E"]
    gr = P["s"] * 100 + P["t"]
    for g in np.unique(gr):
        r[gr == g] -= r[gr == g].mean()
    r = r - np.polyval(np.polyfit(P["E"], r, 1), P["E"])
    L = []
    for n, x in V.items():
        ok = ~np.isnan(x)
        if ok.sum() < 2000:
            continue
        if len(np.unique(x[ok])) <= 3:
            hi_, lo_ = ok & (x == np.nanmax(x)), ok & (x == np.nanmin(x))
        else:
            q = np.nanquantile(x, (.25, .75))
            lo_, hi_ = ok & (x <= q[0]), ok & (x >= q[1])
        f = lambda a, b, c, e: a / max(b, 1) - c / max(e, 1)                     # noqa: E731
        d, bas, haut = boot(gr, r * hi_, hi_ * 1., r * lo_, lo_ * 1., f=f)
        par = [r[hi_ & (P["s"] == a)].mean() - r[lo_ & (P["s"] == a)].mean() for a in range(6)]
        L.append((abs(d) / (haut - bas), n, d, bas, haut, par))
    print(f"{N} lignes, prévu > {seuil}, un match, après J4")
    for _, n, d, bas, haut, par in sorted(L, reverse=True)[:26]:
        print(f"{n:<30} {d:+.2f} ({bas:+.2f} ; {haut:+.2f})   par saison " + " ".join(f"{x:+.2f}" for x in par))


def jokers(voile="0"):
    """Banc renforcé, triple capitaine, free hit : à la date jouée, moyenne, prévue et après coup.

    Lit les valeurs semaine par semaine calculées par `labo_jokers_mesures` (3 parties)."""
    d = pickle.loads((RACINE / f"data/recherche/labo-jokers/mesures-{voile}.pkl").read_bytes())
    base = garde("parties/base" + ("-cache" if voile == "1" else ""), lambda: None)
    for nom, c in (("bboost", "bb"), ("3xc", "tc"), ("freehit", "fh")):
        L, cor = {}, []
        for s in SAISONS:
            for v in range(3):
                for f, (a, b) in enumerate(regles.FENETRES):
                    x = [l for l in d if l["saison"] == s and l["v"] == v and a <= l["gw"] <= b]
                    r = np.array([l[c + "_r"] + (l["cout"] if c == "fh" else 0) for l in x], float)
                    p = np.array([l[c + "_p"] for l in x], float)
                    joue = [k for k, l in enumerate(x) if l["joker"] == nom]
                    if not joue:
                        continue
                    k = joue[0]
                    vec = [r[k], r.mean(), r[np.argmax(p)], r.max(), p[k], p.mean(), p.max()]
                    L.setdefault((f, s), []).append(vec)
                    cor.append(np.corrcoef(p, r)[0, 1])
        A = np.array([[np.mean(L[f, s], 0) for s in SAISONS] for f in (0, 1)])       # fenêtre, saison, mesure
        T = A.sum(0)
        se = T.std(0, ddof=1) / 6 ** .5 * 1.65
        print(f"{nom:<8} deux jokers par saison : joué {T[:, 0].mean():.0f} (±{se[0]:.0f}), date moyenne {T[:, 1].mean():.0f} (±{se[1]:.0f}), "
              f"date au plus fort gain PRÉVU cette semaine-là {T[:, 2].mean():.0f} (±{se[2]:.0f}), après coup {T[:, 3].mean():.0f}")
        print(f"         prévu : joué {T[:, 4].mean():.0f}, moyenne {T[:, 5].mean():.0f}, maximum {T[:, 6].mean():.0f} ; "
              f"corrélation prévu/réel dans une fenêtre {np.mean(cor):.2f}")
        print("         par fenêtre, joué :", A[:, :, 0].mean(1).round(1), " moyenne :", A[:, :, 1].mean(1).round(1),
              " plus fort prévu :", A[:, :, 2].mean(1).round(1))


def moments(base="base", ref="foule", par=((1, 1), (2, 5), (6, 10), (11, 19), (20, 25), (26, 32), (33, 38))):
    """Écart avec la foule selon le moment de la saison."""
    x, y = nets(base), nets(ref)
    g = {s: saison(s).gws for s in SAISONS}
    for a, b in par:
        e = {s: np.array([p - q if a <= j <= b else 0 for p, q, j in zip(x[s], y[s], g[s])]) for s in SAISONS}
        niveau = np.mean([p for s in SAISONS for p, j in zip(x[s], g[s]) if a <= j <= b])
        print(f"J{a:>2}-{b:<2}  {niveau:5.1f} par journée ; contre {ref} {ic(e)} par saison, soit "
              f"{sum(z.sum() for z in e.values()) / sum(a <= j <= b for s in SAISONS for j in g[s]):+.1f} par journée ; "
              + " ".join(f"{z.sum():+.0f}" for z in e.values()))


MODELES = ("service", "lineaire", "arbres", "etats", "sans-foule", "une-saison", "calage")


def _hors_jeu(nom):
    out = {}
    for n in MODELES:
        f = CONFIGS[n]["modif"] if n != "service" else (lambda *x: x[-1]["E"])
        z = []
        for t, w in monde(nom).items():
            E = f(nom, False, t, 0, w)
            tot = w["E"].sum(1)
            bon = np.zeros(len(tot), bool)
            bon[np.argsort(-w["part"])[:150]] = bon[np.argsort(-tot)[:150]] = True
            k = bon & (w["n"][:, 0] > 0)
            haut = np.zeros(len(tot), bool)                 # préférés, mêmes quotas par poste
            haut5 = haut.copy()
            for q, c in ((1, 2), (2, 7), (3, 8), (4, 4)):
                a = np.flatnonzero(w["poste"] == q)
                haut[a[np.argsort(-E[a, 0], kind="stable")[:c]]] = True
                haut5[a[np.argsort(-E[a].sum(1), kind="stable")[:c]]] = True
            h = min(5, E.shape[1])
            cher = k & (w["prix"] >= 80)
            z.append([((w["Y"] - E)[k, 0] ** 2).mean(), w["Y"][haut, 0].mean(), w["Y"][haut5].mean(),
                      w["Y"][np.argsort(-E[:, 0], kind="stable")[:3], 0].mean(),
                      ((w["Y"] - E)[cher, 0] ** 2).mean() if cher.sum() > 5 else np.nan, h])
        out[n] = np.nanmean(z, 0)
    return nom, out


def hors_jeu():
    """Quelle mesure sans jouer annonce les points ? Sept modèles, du meilleur au moins bon."""
    r = dict(par_saisons(_hors_jeu, SAISONS))
    T = {n: np.mean([r[s][n] for s in SAISONS], 0) for n in MODELES}
    pts = {}
    for n in MODELES:
        c = "base" if n == "service" else n
        if (SORTIE / f"parties/{c}.pkl").exists():
            pts[n] = 0 if c == "base" else contre(c)[0]
        x = T[n]
        print(f"{n:<12} erreur² {x[0]:.3f}  21 préférés du jour {x[1]:.3f}  21 préférés sur 5 journées {x[2]:.3f}"
              f"  3 premiers {x[3]:.2f}  erreur² joueurs ≥ 8 M {x[4]:.2f}   points {pts.get(n, float('nan')):+.0f}")
    ns = list(pts)
    for k, c in enumerate(("erreur²", "21 préférés du jour", "21 préférés 5 journées", "3 premiers", "erreur² chers")):
        print(f"  corrélation avec les points ({len(ns)} modèles) : {c:<24} {np.corrcoef([T[n][k] for n in ns], [pts[n] for n in ns])[0, 1]:+.2f}")


if __name__ == "__main__":
    if sys.argv[1] == "prep":
        prep()
        bases()
        variantes()
    elif sys.argv[1] == "rejouer":
        rejouer(sys.argv[2:])
    elif sys.argv[1] == "mesurer":
        for _n in sys.argv[2:]:
            _f, *_a = _n.split(":")
            print(f"\n== {_n}")
            {"jour": mesure_jour, "transferts": montrer_transferts,
             "previsions": mesure_previsions, "malediction": malediction,
             "echelle": echelle, "hasard": hasard_pur,
             "persistance": persistance, "courbe": courbe, "angles": angles_morts, "jokers": jokers,
             "moments": moments, "horsjeu": hors_jeu, "clubs": persistance_clubs}[_f](*_a)
