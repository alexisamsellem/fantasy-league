# -*- coding: utf-8 -*-
"""Atelier de la vague 2 : les tables d'un fichier de prévision, gardées sur disque, pour essayer
un modèle en quelques secondes au lieu de refaire toutes les variables.

    from recherche import labo_vague2 as V
    m = V.L._module(V.BASE)
    A, T, K = V.monde("2022-23")     # entraînement (cinq autres saisons), test, réponses du test
    V.montrer({saison: prévisions}, "nom", contre="base")

`T` a une ligne par (journée de décision, joueur, journée visée). K, mêmes lignes : COLS.
Les mesures sont celles de labo_previsions ; l'intervalle compare à une AUTRE prévision, pas
seulement au système en service."""

import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _b in ("OMP", "OPENBLAS", "MKL"):
    os.environ.setdefault(f"{_b}_NUM_THREADS", "1")

import numpy as np                                                          # noqa: E402

from recherche import guichet, labo_previsions as L                         # noqa: E402

S = L.SAISONS
BASE = L.RACINE / "recherche/bases/prevision-17-propre.py"
D = L.RACINE / "data/recherche/labo-prev/vague2"
D.mkdir(parents=True, exist_ok=True)
BRUIT_JUGE = bool(os.environ.get("BRUIT_JUGE"))
COLS = ("gw", "h", "i", "points", "minutes", "cartons", "poste", "club", "prix", "selection", "matchs")
C = {c: k for k, c in enumerate(COLS)}


def _preparer(s):
    m = L._module(BASE)
    f = D / f"ex-{s}.pkl"
    f.write_bytes(pickle.dumps(m.exemples(s), 5))
    sa, X, G, O, dos, K = guichet.charger(s), [], [], [], [], []
    for gw in sa.gws:
        v = sa.vue(gw)
        gws = [g for g in range(gw, gw + 5) if g in v.calendrier]
        cles, x, noms, ou, d = m.variables(v, gws)
        X.append(x), G.append(m.signaux(v, gws)), O.append(ou), dos.append(d)
        for i, g in cles:
            l = sa.lignes.get(g, {}).get(i) or dict(points=0, minutes=0, cartons=0)
            K.append((gw, g - gw, i, l["points"], l["minutes"], l["cartons"], v.poste[i], v.club[i], v.prix[i],
                      v.selection[i], v.nombre_matchs(i, g)))
    (D / f"te-{s}.pkl").write_bytes(pickle.dumps((X, G, noms, O, dos, np.array(K, float)), 5))
    m2 = m.bilan(s)
    (D / f"bi-{s}.pkl").write_bytes(pickle.dumps(m2, 5))
    return s


def _lire(genre, s):
    return pickle.loads((D / f"{genre}-{s}.pkl").read_bytes())


def reponses(s):
    return _lire("te", s)[5]


def monde(s, m=None, entrainement=True):
    """((X, y, z, soixante, joue), T, K, noms) pour jouer `s` sans l'avoir vue."""
    m = m or L._module(BASE)
    autres = [t for t in S if t != s]
    m.guichet = type("G", (), dict(par_saison=staticmethod(lambda f, noms: [_lire("bi", t) for t in noms])))
    ref = m.reperes(autres)
    A = None
    if entrainement:
        A = tuple(np.concatenate(x) for x in zip(*(m.completer(_lire("ex", t), *ref) for t in autres)))
    X, G, noms, O, dos, K = _lire("te", s)
    for x, o, d in zip(X, O, dos):
        m.remplir_clubs(x, noms, o, d, ref[0])
    X = np.concatenate(X)
    T = np.column_stack([X, m.talent(X, noms, ref[1]), np.concatenate(G), m.foule(X, noms)]).astype(np.float32)
    return A, T, K, noms


def table(s, p):
    k = reponses(s)
    return np.column_stack([k[:, :3], p, k[:, 3:10]])


def sans_chance(s):
    """{(journée, joueur): points}, sans la chance : tous les buts et passes en xG, le match sans but
    encaissé en probabilité. Juge plus fin que les points réels, trop bruités."""
    f = D / f"sc-{s}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    sa, m = guichet.charger(s), L._module(BASE)
    m.guichet = type("G", (), dict(par_saison=staticmethod(lambda f, noms: [_lire("bi", t) for t in noms])))
    a_priori = m.reperes([t for t in S if t != s])[0]
    encaisse, but, sans = {}, {1: 6, 2: 6, 3: 5, 4: 4}, {1: 4, 2: 4, 3: 1, 4: 0}
    for x in sa.matchs:
        encaisse.setdefault((x.gw, x.domicile), []).append(x.buts_ext == 0)
        encaisse.setdefault((x.gw, x.exterieur), []).append(x.buts_dom == 0)
    out = {}
    for g, d in zip(sa.gws, _lire("te", s)[4]):
        jour = sa.lignes[g]
        clubs = m.matchs_clubs(d, a_priori)
        vrai = any(l["a_xg"] for l in jour.values()) and sum(l["xg"] for l in jour.values()) > 0
        for i, l in jour.items():
            p = sa.postes[i]
            xg, xa = (l["xg"], 1.25 * l["xa"]) if vrai else (0.55 * l["buts"] + 0.45 * l["menace"] / 110,
                                                            0.4 * l["passes"] + 0.6 * l["creation"] / 105)
            z = l["points"] + but[p] * (xg - l["buts"]) + 3 * (xa - l["passes"])
            if l["minutes"] >= 60 * l["matchs"] and (l["club"], 0) in clubs:
                z += sans[p] * l["matchs"] * (clubs[l["club"], 0][4] - np.mean(encaisse[g, l["club"]]))
            out[g, i] = z
    f.write_bytes(pickle.dumps(out, 5))
    return out


def _equipes(T, lisse):
    """Comme labo_previsions._equipes, compté deux fois : points réels, points sans chance."""
    from simulateur import regles
    m = L._module(L.REFERENCE, "decision_labo")
    F = {}
    for l in T[T[:, 1] == 0]:
        g, i, a = int(l[0]), int(l[2]), (int(l[7]), int(l[5] + l[6]))
        F.setdefault(g, ({}, {}))[0][i] = regles.Fiche(a[0], int(l[4]), a[1])
        F[g][1][i] = regles.Fiche(a[0], lisse.get((g, i), 0.0), a[1])
    sorties = [{}, {}, {}, {}]                       # jour réel, tenue réelle, jour lissé, tenue lissée
    for gw in F:
        t = T[T[:, 0] == gw]
        ids, premier, place = np.unique(t[:, 2], return_index=True, return_inverse=True)
        n = int(t[:, 1].max()) + 1
        ep = np.zeros((len(ids), n))
        ep[place, t[:, 1].astype(int)] = t[:, 3]
        poste, club, prix = t[premier, 7].astype(int), t[premier, 8].astype(int), t[premier, 9]
        lui, r, P = {int(i): p for i, p in zip(ids, poste)}, np.random.default_rng(gw), []
        for _ in range(L.VARIATIONS):
            # BRUIT_JUGE : ±5 % par joueur et par journée, comme la variation des parties ; sinon ±12 % par joueur.
            e = ep * (1 + (0.05 * r.standard_normal(ep.shape) if BRUIT_JUGE else 0.12 * r.standard_normal((len(ids), 1))))
            choix, pts = L._choisir(e @ 0.85 ** np.arange(n), prix, poste, club), []
            for h in range(n):
                if gw + h not in F:
                    continue
                eh = {int(ids[k]): e[k, h] for k in choix}
                onze = sorted(m.meilleur_onze(list(eh), eh, lui), key=lambda i: -eh[i])
                reste = sorted((i for i in eh if i not in onze), key=lambda i: (lui[i] != 1, -eh[i]))
                pts.append([regles.points_equipe(onze + reste, onze[0], onze[1], f) for f in F[gw + h]])
            P.append([*pts[0], *np.mean(pts, 0)])
        a, b, c, d = np.mean(P, 0)
        for o, v in zip(sorties, (a, c, b, d)):
            o[gw] = v
    return sorties


def _un(x):
    s, T, R, equipes = x
    fini = [{g: 0.0 for g in np.unique(T[:, 0])}] * 4
    if equipes:
        fini = _equipes(T[np.lexsort((T[:, 2], T[:, 1], T[:, 0]))], sans_chance(s))
    L._equipes = lambda *_: fini[:2]
    nom, out = L._mesurer((s, T, R))
    out["libre_sc"], out["tenue_sc"] = fini[2:]
    return nom, out


MESURES = L.MESURES + ("libre_sc", "tenue_sc")


def mesurer(P, nom, equipes=True, coeurs=2):
    f = D / f"mes-{nom}.npy"
    ref = L.tables(L.REFERENCE, (), coeurs)
    with ProcessPoolExecutor(coeurs) as ex:
        d = dict(ex.map(_un, [(s, table(s, P[s]), ref[s], equipes) for s in P]))
    out = {m: {s: d[s][m] for s in P} for m in MESURES}
    np.save(f, out)
    np.savez_compressed(D / f"pred-{nom}.npz", **P)
    return out


def relire(nom):
    return np.load(D / f"mes-{nom}.npy", allow_pickle=True).item()


def montrer(P, nom, contre="base", equipes=True, coeurs=2, detail=("tenue_sc",)):
    a, b = relire(nom) if P is None else mesurer(P, nom, equipes, coeurs), relire(contre)
    L.MESURES = MESURES
    x = L.comparer(a, b, 1000)
    print(f"{nom:22s}", " ".join(
        f"{m}:{v[2]:+.3f}({v[3]:+.2f};{v[4]:+.2f}){v[5]}" for m, v in x.items()
        if m in ("top21", "err8", "err1", "err5", "cap", *(("tenue", "libre_sc", "tenue_sc") if equipes else ()))),
        flush=True)
    for m in detail if equipes else ():
        print("      ", m, x[m][6], flush=True)
    return x


if __name__ == "__main__" and sys.argv[1:] == ["preparer"]:
    with ProcessPoolExecutor(2) as ex:
        print(list(ex.map(_preparer, S)))
