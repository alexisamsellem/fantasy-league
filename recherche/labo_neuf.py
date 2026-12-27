# -*- coding: utf-8 -*-
"""Atelier « regard neuf », HORS juge. Rejoue un fichier d'essai avec les prévisions déjà gardées de la base 17
(4,5 secondes par partie), modèle par modèle. Parties 100 et plus : ni celles du juge, ni celles gardées neuves.

    python3 -m recherche.labo_neuf jouer FICHIER.py 12 "REGLAGE=valeur;..." [...]   contre le champion 28
    python3 -m recherche.labo_neuf plan FICHIER.py 1000                              plan d'expérience (voir plus bas)
    python3 -m recherche.labo_neuf preparer FICHIER.py      garde les prévisions d'un essai qui en change (5 min par saison)
    python3 -m recherche.labo_neuf rejouer FICHIER.py 24    ses parties avec elles, contre le champion et SES prévisions gardées

« plan » : chaque partie tire ses propres réglages au hasard (`BORNES` du fichier). Une seule régression des
points sur les réglages mesure alors TOUS les réglages avec toutes les parties, au lieu d'une série par réglage."""

import hashlib
import json
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from recherche import guichet
from recherche import labo_decisions as L
from simulateur.partie import jouer

L.CHAMPION = L.DOSSIER / "b17.py"
D = L.RACINE / "data/recherche/labo-neuf"
CHAMPION = D / "champion28.py"
PROCS = int(os.environ.get("PROCS", 1))


class Gardees:
    """`Previsions` du champion, déjà calculées : `parts` donne aussi chaque modèle à part."""

    def __init__(self, nom, voile):
        self.nom, self.voile, self.d = nom, voile, L.lire_previsions(nom, voile)
        self.p1 = pickle.loads((L.DOSSIER / f"p1-{nom}-{voile}.pkl").read_bytes())
        self.entrees, self.parts, self.deja = {}, {}, {}

    def __call__(self, vue, gws):
        if vue.gw not in self.deja:
            ids, toutes, E, pr = self.d[vue.gw]
            k = [toutes.index(g) for g in gws]
            q, tp, P = self.p1[vue.gw]
            self.entrees[vue.gw] = dict(zip(q, P[:, [tp.index(g) for g in gws]]))
            self.parts[vue.gw] = (ids, E[:, :, k])
            self.deja[vue.gw] = dict(zip(ids, L.moyenne(E)[:, k]))
        return self.deja[vue.gw]


class Siennes:
    """Les prévisions d'un essai, gardées par `preparer`."""

    def __init__(self, fichier, nom, voile):
        self.d = pickle.loads((D / f"prev-{Path(fichier).stem}-{nom}-{voile}.pkl").read_bytes())
        self.entrees, self.parts = {g: e for g, (_, _, e) in self.d.items()}, {}

    def __call__(self, vue, gws):
        assert self.d[vue.gw][0] == list(gws)
        return self.d[vue.gw][1]


def preparer(x):
    fichier, nom = x
    f = [D / f"prev-{Path(fichier).stem}-{nom}-{v}.pkl" for v in (0, 1)]
    if all(k.exists() for k in f):
        return nom
    C, sorties, reel = L.module(fichier), [], guichet.charger(nom)
    p = C.Previsions(reel)
    for v in (0, 1):
        s, o = L.saison(nom, v), {}
        p.deja, p.entrees = {}, {}
        for gw in s.gws:
            vue = s.vue(gw)
            gws = [g for g in range(gw, gw + C.HORIZON) if g in vue.calendrier]
            o[gw] = (gws, p(vue, gws), p.entrees[gw])
        sorties.append(o)
    for k, o in zip(f, sorties):
        k.write_bytes(pickle.dumps(o, 5))
    return nom


def _saison(x):
    fichier, nom, voile, listes, *siennes = x           # listes : [(partie, réglages)]
    s, out, d = L.Memo(L.saison(nom, voile)), [], L.lire_previsions(nom, voile)
    g = Siennes(fichier, nom, voile) if siennes else Gardees(nom, voile)
    jour = {gw: dict(zip(ids, L.moyenne(E)[:, 0])) for gw, (ids, _, E, _) in d.items()}
    for v, reg in listes:
        C = L.module(fichier)
        for k, y in reg.items():
            if not hasattr(C, k):
                raise KeyError(k)
            setattr(C, k, y)
        C.previsions = lambda _s: g
        p = jouer(s, C.Politique(variation=v))
        out.append(dict(partie=v, points=[j.points - j.cout for j in p.journees], cout=sum(j.cout for j in p.journees),
                        attendu=[L.attendu(j.decision, jour[j.gw]) - j.cout for j in p.journees],
                        jokers=[j.decision.joker for j in p.journees],
                        equipes=[(j.decision.equipe, j.decision.capitaine, j.decision.joker) for j in p.journees]))
    return nom, voile, listes, out


def parties(fichier, reg, n, siennes=False):
    """{(saison, voile): [parties]}, gardées sur disque."""
    h = hashlib.sha256(Path(fichier).read_bytes() + json.dumps(reg, sort_keys=True).encode() + b"s" * siennes).hexdigest()[:12]
    f = D / f"parties-{Path(fichier).stem}-{h}.pkl"
    d = pickle.loads(f.read_bytes()) if f.exists() else {}
    t = [(str(fichier), s, v, [(k, reg) for k in range(100 + len(d.get((s, v), [])), 100 + n)], *([1] if siennes else []))
         for v in (1, 0) for s in guichet.JOUABLES if len(d.get((s, v), [])) < n]
    with ProcessPoolExecutor(PROCS) as ex:
        for s, v, _, out in ex.map(_saison, t):
            d.setdefault((s, v), []).extend(out)
            f.write_bytes(pickle.dumps(d))
    return d


def montrer(nom, a, b, n):
    l = [f"{nom:46s}"]
    for v in (1, 0):
        for quoi in ("points", "attendu"):
            e = np.array([np.mean([sum(x[quoi]) - sum(y[quoi]) for x, y in zip(a[s, v][:n], b[s, v][:n])])
                          for s in guichet.JOUABLES])
            l.append(f"{'caché' if v else 'normal'} {quoi} {e.mean():+5.1f} (±{e.std(ddof=1) / 6 ** .5:4.1f}, {(e > 0).sum()}/6)"
                     + (f" {e.round().astype(int).tolist()}" if quoi == "points" else ""))
    print(" | ".join(l), flush=True)


def plan(fichier, n, graine=0):
    """n parties, chacune avec ses réglages tirés au hasard ; saisons et calendriers à parts égales."""
    C = L.module(fichier)
    f, r = D / f"plan-{Path(fichier).stem}.pkl", np.random.default_rng(graine)
    fait = pickle.loads(f.read_bytes()) if f.exists() else []
    cases = [(s, v) for v in (1, 0) for s in guichet.JOUABLES]
    tirages = [(k, *cases[k % 12], {c: float(r.uniform(a, b)) for c, (a, b) in C.BORNES.items()}) for k in range(n)]
    lots = {}
    for k, s, v, th in tirages[len(fait):]:
        lots.setdefault((k // 144, s, v), []).append((100 + k // 12, {"TH": {**C.TH, **th}}))
    with ProcessPoolExecutor(PROCS) as ex:
        lus = []
        for s, v, listes, out in ex.map(_saison, [(str(fichier), s, v, l) for (_, s, v), l in lots.items()]):
            lus += [(s, v, reg["TH"], p) for (_, reg), p in zip(listes, out)]
            if len(lus) >= 144:
                fait += lus
                lus = []
                f.write_bytes(pickle.dumps(fait))
                print(len(fait), flush=True)
    f.write_bytes(pickle.dumps(fait + lus))


if __name__ == "__main__":
    if sys.argv[1] == "jouer":
        n = int(sys.argv[3])
        for t in sys.argv[4:] or [""]:
            reg = L.reglages(t)
            montrer(f"{Path(sys.argv[2]).stem} {t}"[:46], parties(sys.argv[2], reg, n), parties(CHAMPION, {}, n), n)
    elif sys.argv[1] == "preparer":
        with ProcessPoolExecutor(PROCS, max_tasks_per_child=1) as ex:
            for s in ex.map(preparer, [(sys.argv[2], s) for s in guichet.JOUABLES]):
                print(s, flush=True)
    elif sys.argv[1] == "rejouer":
        n = int(sys.argv[3])
        montrer(Path(sys.argv[2]).stem, parties(sys.argv[2], {}, n, True), parties(CHAMPION, {}, n, True), n)
    else:
        plan(sys.argv[2], int(sys.argv[3]))
