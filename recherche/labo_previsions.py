# -*- coding: utf-8 -*-
"""Banc hors jeu des prévisions : mesure un fichier d'essai sans jouer de partie.

    python3 -m recherche.labo_previsions data/recherche/prev-x.py [--sans-xg] [--sans-blesses]
                                         [--sans-cotes] [--contre data/recherche/prev-y.py]

Chaque saison de 2020-21 à 2025-26 est prévue par le modèle du fichier (`previsions(saison)`),
qui ne s'entraîne pas sur elle. Les mêmes lectures que devant le juge : `guichet`, `dates`,
`marche`, avec la saison jouée fermée à l'entraînement. Mesures, puis écart avec la référence :

  top21   points réels des 21 mieux prévus du jour (2, 7, 8 et 4 par poste) : ce qui annonce le mieux les points en
          partie (rapport diagnostic) ; err8 : erreur sur les joueurs à 8 M et plus
  err     erreur quadratique (points²) sur les joueurs achetables, horizons 1 et 1 à 5
  rang    corrélation de rang par poste, parmi ces mêmes joueurs
  top     points réels des 20 préférés par poste (10 gardiens), horizons 1 et 1 à 5
  cap     points réels des 3 premiers candidats au brassard
  libre   points d'une équipe de 15 refaite de zéro chaque journée à 100 M : le jour même
  tenue   la même équipe gardée cinq journées, par journée. La mesure la plus proche du jeu.

« Achetables » : la réunion des 150 plus possédés et des 150 mieux prévus par la référence.
Les tables sont gardées dans data/recherche/labo-prev/ (clé : contenu du fichier)."""

import argparse
import hashlib
import os
import sys
import tempfile
import time
import types
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

for _b in ("OMP", "OPENBLAS", "MKL"):
    os.environ.setdefault(f"{_b}_NUM_THREADS", "1")

import numpy as np                                                          # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "data/recherche/labo-prev"
REFERENCE = RACINE / "recherche/references/service_reel.py"
SAISONS = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26")
H = 5
VARIATIONS = 6
MESURES = ("top21", "err8", "err1", "err5", "rang1", "rang5", "top1", "top5", "cap", "libre", "tenue")


def _module(chemin, nom="essai_labo"):
    m = types.ModuleType(nom)
    m.__file__ = str(chemin)
    sys.modules[nom] = m
    exec(compile(Path(chemin).read_text(encoding="utf-8"), str(chemin), "exec"), m.__dict__)
    return m


def _priver(saison, options):
    """Le monde des saisons cachées : sans xG, sans blessés ou sans cotes, au test seulement."""
    from dataclasses import replace
    if "xg" in options:
        lignes = {g: {i: {**l, "xg": float(l["buts"]), "xa": float(l["passes"]), "a_xg": False,
                          "titulaire": int(l["minutes"] >= 60 * l["matchs"])} for i, l in j.items()}
                  for g, j in saison.lignes.items()}
        saison = replace(saison, lignes=lignes)
    return saison


def prevoir(x):
    """Table d'une saison : gw, h, joueur, prévision, points réels, minutes, poste, prix, sélection."""
    chemin, nom, options, cache = x
    from recherche import dates, guichet, marche
    from simulateur import donnees
    guichet._cache = cache                       # une chaîne : un Path a un attribut `name`
    s = _priver(donnees.charger(nom, True), options)
    guichet._g.saison = nom                      # `charger` refuse désormais la saison jouée
    if "blesses" in options:
        vrai = dates._derniere
        dates._derniere = lambda genre, sa, *a: ((None, None) if sa == nom and genre == "etats"
                                                 else vrai(genre, sa, *a))
    if "cotes" in options:
        vraies = marche._a_temps
        marche._a_temps = lambda sa, *a: [] if sa == nom else vraies(sa, *a)
    p = _module(chemin).previsions(s)
    T = []
    for gw in s.gws:
        vue = s.vue(gw)
        gws = [g for g in range(gw, gw + H) if g in vue.calendrier]
        ep = p(vue, gws)
        for k, g in enumerate(gws):
            for i in vue.joueurs:
                if not vue.nombre_matchs(i, g):
                    continue
                l = s.lignes.get(g, {}).get(i)
                T.append((gw, g - gw, i, ep[i][k], l["points"] if l else 0,
                          l["minutes"] if l else 0, l["cartons"] if l else 0,
                          vue.poste[i], vue.club[i], vue.prix[i], vue.selection[i]))
    return nom, np.array(T, float)


def cle(chemin, options=()):
    d = hashlib.sha256(Path(chemin).read_bytes()).hexdigest()[:16]
    return "-".join([d, *sorted(options)])


def tables(chemin, options=(), coeurs=4):
    SORTIE.mkdir(parents=True, exist_ok=True)
    f = SORTIE / f"{cle(chemin, options)}.npz"
    if not f.exists():
        with tempfile.TemporaryDirectory(dir=SORTIE) as tmp, \
                ProcessPoolExecutor(coeurs, get_context("spawn"), max_tasks_per_child=1) as ex:
            t = dict(ex.map(prevoir, [(str(chemin), s, tuple(options), tmp) for s in SAISONS]))
        np.savez_compressed(f, **t)
    with np.load(f) as z:
        return {s: z[s] for s in SAISONS}


def _rangs(x):
    r = np.empty(len(x))
    r[np.argsort(x, kind="stable")] = np.arange(len(x))
    _, inv, n = np.unique(x, return_inverse=True, return_counts=True)
    return (np.bincount(inv, r) / n)[inv]


def _correlation(a, b):
    a, b = _rangs(a), _rangs(b)
    return np.corrcoef(a, b)[0, 1] if a.std() and b.std() else 0.0


def _choisir(w, prix, poste, club):
    """Les 15 joueurs (indices) qui maximisent onze + capitaine + 8 % du banc, sous 100 M."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    from simulateur import regles
    garde = []
    for p, q in regles.EFFECTIF.items():         # un joueur battu par q + 3 moins chers ne sert à rien
        k = np.flatnonzero(poste == p)
        k = k[np.lexsort((prix[k], -w[k]))]
        battu = np.tril(prix[k][None] <= prix[k][:, None], -1).sum(1)
        garde += list(k[battu < q + 3])
    k = np.array(sorted(garde))
    n, w, prix, poste, club = len(k), w[k], prix[k], poste[k], club[k]
    un, z, I = np.ones(n), np.zeros(n), np.eye(n)
    L = [(np.concatenate(v), a, b) for v, a, b in
         [((prix, z, z), 0, regles.BUDGET), ((z, un, z), 11, 11), ((z, z, un), 1, 1)]
         + [((1.0 * (poste == p), z, z), q, q) for p, q in regles.EFFECTIF.items()]
         + [((z, 1.0 * (poste == p), z), regles.MINIMUM_ONZE[p], regles.MAXIMUM_ONZE[p])
            for p in regles.EFFECTIF]
         + [((1.0 * (club == c), z, z), 0, regles.MAX_PAR_CLUB) for c in np.unique(club)]]
    A = np.vstack([[v for v, _, _ in L], np.hstack([-I, I, 0 * I]), np.hstack([0 * I, -I, I])])
    for noeuds in (60, 2000, 100000):            # 0,3 % près suffit ; borné en nœuds, donc reproductible
        r = milp(-np.concatenate([0.08 * w, 0.92 * w, w]), integrality=np.ones(3 * n), bounds=Bounds(0, 1),
                 constraints=LinearConstraint(A, [a for _, a, _ in L] + [-1] * 2 * n,
                                              [b for _, _, b in L] + [0] * 2 * n),
                 options={"mip_rel_gap": 3e-3, "node_limit": noeuds})
        if r.x is not None:
            break
    return k[r.x[:n] > 0.5]


def _equipes(T):
    """Une équipe refaite de zéro chaque journée, puis gardée : (points du jour, des 5 jours).

    VARIATIONS tirages où chaque prévision bouge de 12 % : on juge le modèle, pas une équipe."""
    from simulateur import regles
    m = _module(REFERENCE, "decision_labo")
    fiches, jour, garde = {}, {}, {}
    for g in np.unique(T[:, 0]):
        z = T[(T[:, 0] == g) & (T[:, 1] == 0)]
        fiches[int(g)] = {int(l[2]): regles.Fiche(int(l[7]), int(l[4]), int(l[5] + l[6])) for l in z}
    for gw in fiches:
        t = T[T[:, 0] == gw]
        ids, premier, place = np.unique(t[:, 2], return_index=True, return_inverse=True)
        n = int(t[:, 1].max()) + 1
        ep = np.zeros((len(ids), n))
        ep[place, t[:, 1].astype(int)] = t[:, 3]
        poste, club, prix = t[premier, 7].astype(int), t[premier, 8].astype(int), t[premier, 9]
        lui = {int(i): p for i, p in zip(ids, poste)}
        r = np.random.default_rng(gw)
        a, b = [], []
        for _ in range(VARIATIONS):
            e = ep * (1 + 0.12 * r.standard_normal((len(ids), 1)))
            choix = _choisir(e @ 0.85 ** np.arange(n), prix, poste, club)
            pts = []
            for h in range(n):
                if gw + h not in fiches:
                    continue
                eh = {int(ids[k]): e[k, h] for k in choix}
                onze = sorted(m.meilleur_onze(list(eh), eh, lui), key=lambda i: -eh[i])
                reste = sorted((i for i in eh if i not in onze), key=lambda i: (lui[i] != 1, -eh[i]))
                pts.append(regles.points_equipe(onze + reste, onze[0], onze[1], fiches[gw + h]))
            a.append(pts[0])
            b.append(np.mean(pts))
        jour[gw], garde[gw] = np.mean(a), np.mean(b)
    return jour, garde


def _mesurer(x):
    """{mesure: {journée: valeur}} d'une saison."""
    nom, T, R = x
    out = {m: {} for m in MESURES}
    T = T[np.lexsort((T[:, 2], T[:, 1], T[:, 0]))]
    R = R[np.lexsort((R[:, 2], R[:, 1], R[:, 0]))]
    assert np.array_equal(T[:, :3], R[:, :3]), "les deux tables ne parlent pas des mêmes joueurs"
    for gw in np.unique(T[:, 0]):
        par = {k: [] for k in ("err", "rang", "top")}
        for h in range(H):
            q = (T[:, 0] == gw) & (T[:, 1] == h)
            if not q.any():
                continue
            t, r = T[q], R[q]
            pool = np.zeros(len(t), bool)
            pool[np.argsort(-t[:, 10], kind="stable")[:150]] = True
            pool[np.argsort(-r[:, 3], kind="stable")[:150]] = True
            par["err"].append(np.mean((t[pool, 3] - t[pool, 4]) ** 2))
            postes = [np.flatnonzero(t[:, 7] == p) for p in (1, 2, 3, 4)]
            par["rang"].append(np.mean([_correlation(t[k][pool[k], 3], t[k][pool[k], 4]) for k in postes]))
            par["top"].append(np.mean([t[k[np.argsort(-t[k, 3], kind="stable")[:n]], 4].mean()
                                       for k, n in zip(postes, (10, 20, 20, 20))]))
            if h == 0:
                out["top21"][gw] = np.concatenate([t[k[np.argsort(-t[k, 3], kind="stable")[:c]], 4]
                                                   for k, c in zip(postes, (2, 7, 8, 4))]).mean()
                cher = pool & (t[:, 9] >= 80)
                out["err8"][gw] = np.mean((t[cher, 3] - t[cher, 4]) ** 2)
                out["cap"][gw] = t[np.argsort(-t[:, 3], kind="stable")[:3], 4].mean()
        for k, v in par.items():
            out[k + "1"][gw], out[k + "5"][gw] = v[0], np.mean(v)
    out["libre"], out["tenue"] = _equipes(T)
    return nom, out


def mesurer(chemin, options=(), coeurs=4, reference=REFERENCE):
    """{mesure: {saison: {gw: valeur}}}, gardé sur disque."""
    f = SORTIE / f"mesures4-{cle(chemin, options)}-{cle(reference)}.npy"
    if f.exists():
        return np.load(f, allow_pickle=True).item()
    t, r = tables(chemin, options, coeurs), tables(reference, (), coeurs)
    with ProcessPoolExecutor(coeurs, get_context("spawn")) as ex:
        d = dict(ex.map(_mesurer, [(s, t[s], r[s]) for s in SAISONS]))
    out = {m: {s: d[s][m] for s in SAISONS} for m in MESURES}
    np.save(f, out)
    return out


def comparer(a, b, tirages=2000):
    """{mesure: (a, b, écart, bas, haut, saisons gagnées, écarts par saison)}.

    Intervalle à 90 % : tirage de saisons, puis de blocs de 5 journées dans chaque saison."""
    out = {}
    for m in MESURES:
        r = np.random.default_rng(0)
        d = {s: np.array([a[m][s][g] - b[m][s][g] for g in sorted(b[m][s])]) for s in SAISONS}
        tir = []
        blocs = {s: [x[k:k + 5] for k in range(0, len(x), 5)] for s, x in d.items()}
        for _ in range(tirages):
            z = [np.concatenate([blocs[s][k] for k in r.integers(0, len(blocs[s]), len(blocs[s]))]).mean()
                 for s in SAISONS]
            tir.append(np.mean(z))
        e = {s: x.mean() for s, x in d.items()}
        sens = -1 if m.startswith("err") else 1
        moy = lambda z: np.mean([np.mean(list(z[m][s].values())) for s in SAISONS])      # noqa: E731
        out[m] = (moy(a), moy(b), np.mean(list(e.values())), *np.quantile(tir, (0.05, 0.95)),
                  sum(sens * v > 0 for v in e.values()), [round(float(e[s]), 3) for s in SAISONS])
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("essai", nargs="+")
    p.add_argument("--contre", default=str(RACINE / "recherche/champion.py"))
    p.add_argument("--coeurs", type=int, default=4)
    for o in ("xg", "blesses", "cotes"):
        p.add_argument(f"--sans-{o}", action="append_const", const=o, dest="options", default=None)
    a = p.parse_args()
    options = tuple(sorted(a.options or ()))
    for e in a.essai:
        t0 = time.time()
        ref = mesurer(a.contre, options, a.coeurs)
        x = comparer(mesurer(e, options, a.coeurs), ref)
        print(f"\n{e} contre {a.contre} {' '.join('sans ' + o for o in options)} ({time.time() - t0:.0f} s)")
        for m, (va, vb, d, b, h, g, detail) in x.items():
            print(f"  {m:6s} {va:7.3f} / {vb:7.3f}   {d:+.3f} ({b:+.3f} ; {h:+.3f})  {g}/6  {detail}")


if __name__ == "__main__":
    main()
