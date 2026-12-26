# -*- coding: utf-8 -*-
"""Atelier de la famille décisions : mesures HORS juge. Ne donne aucun verdict.

    OMP_NUM_THREADS=1 python3 -m recherche.labo_decisions preparer
    OMP_NUM_THREADS=1 python3 -m recherche.labo_decisions jouer FICHIER.py "HORIZON=7,ACTUALISATION=0.9" [...]
    python3 -m recherche.labo_decisions lire [mot]

`preparer` garde les prévisions du champion (linéaire et arbres à part) pour toutes les
journées à venir ; au-delà de cinq, la variable « horizon » reste bloquée à 4.
`jouer` fait tourner un fichier d'essai avec ces prévisions, réglages changés à la volée.
Parties 100 et plus : ni celles du juge (0 à 11), ni celles gardées neuves (12 à 35).

Trois notes : points réels ; points ATTENDUS à la deadline (moins de hasard) ; et la note
« saison à part » d'une famille de réglages, choisie chaque fois sur les cinq autres."""

import ast
import hashlib
import importlib.util
import json
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from recherche import dates, guichet
from recherche.calendrier_cache import SaisonVoilee, calendriers
from simulateur import regles
from simulateur.partie import jouer

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "data/recherche/labo-decisions"
CHAMPION = DOSSIER / os.environ.get("BASE", "ch12.py")        # copie figée du champion de départ
PARTIES = int(os.environ.get("PARTIES", 2))


def module(chemin, nom="essai_labo"):
    spec = importlib.util.spec_from_file_location(nom, chemin)
    m = importlib.util.module_from_spec(spec)
    sys.modules[nom] = m
    spec.loader.exec_module(m)
    return m


def saison(nom, voile):
    s = guichet.charger(nom)
    return SaisonVoilee(s, calendriers(s)[0]) if voile else s


class Memo:
    """Une saison dont chaque vue n'est calculée qu'une fois."""

    def __init__(self, s):
        self.s, self.v = s, {}

    def __getattr__(self, nom):
        return getattr(self.s, nom)

    def vue(self, gw):
        if gw not in self.v:
            self.v[gw] = self.s.vue(gw)
        return self.v[gw]


def preparer(nom):
    """Prévisions du champion jusqu'à J38, par sa propre classe : l'horizon lu est borné."""
    C = module(CHAMPION, "champion_labo")

    def borner(f):
        def g(vue, gws, *a, **k):
            r = f(vue, gws, *a, **k)
            if r[1] is not None and len(r[1]):
                noms = r[2] if len(r) > 2 else C.NOMS_S if f.__name__ == "variables_service" else C.NOMS
                h = noms.index("horizon")
                r[1][:, h] = np.minimum(r[1][:, h], C.HORIZON - 1)
            return r
        return g
    p = C.Previsions(saison(nom, False))                  # entraîné avant de borner
    for f in ("variables", "variables_service"):
        if hasattr(C, f):
            setattr(C, f, borner(getattr(C, f)))
    for voile in (0, 1):
        s, out = saison(nom, voile), {}
        for gw in s.gws:
            vue = s.vue(gw)
            gws = [g for g in range(gw, 39) if g in vue.calendrier]
            d = p._calculer(vue, gws)
            E = np.array([d[i] for i in vue.joueurs])[None]
            out[gw] = (list(vue.joueurs), gws, E, np.ones(E.shape[1:]))
        (DOSSIER / f"prev-{CHAMPION.stem}-{nom}-{voile}.pkl").write_bytes(pickle.dumps(out, 5))
    return nom


def lire_previsions(nom, voile):
    return pickle.loads((DOSSIER / f"prev-{CHAMPION.stem}-{nom}-{voile}.pkl").read_bytes())


class Gardees:
    """Se comporte comme `Previsions` du champion, sans entraîner."""

    def __init__(self, nom, voile):
        self.d, self.deja, self.reves = lire_previsions(nom, voile), {}, {}

    def __call__(self, vue, gws):
        cle = (vue.gw, tuple(gws))
        if cle not in self.deja:
            ids, toutes, E, pr = self.d[vue.gw]
            k = [toutes.index(g) for g in gws]
            M = E.mean(0)[:, k] * pr[:, k]
            self.deja[cle] = dict(zip(ids, M))
        return self.deja[cle]

    # Ce que demandent les essais qui datent les jokers par leur gain prévu (essai 18).
    def longues(self, vue):
        ids, toutes, E, pr = self.d[vue.gw]
        fin = max(vue.gw + 4, regles.FENETRES[regles.fenetre(vue.gw)][1])
        k = [n for n, g in enumerate(toutes) if g <= fin]
        return ids, [toutes[n] for n in k], E.mean(0)[:, k] * pr[:, k]

    def ideales(self, vue):
        return self.C.Previsions.ideales(self, vue)


# Part des points prévus de chaque remplaçant qui compte vraiment (gardien, puis 1er, 2e, 3e),
# mesurée sur les parties du champion.
PLACES = np.array([0.01, 0.26, 0.09, 0.035])


def attendu(d, e):
    """Points attendus à la deadline (prévision sans bruit)."""
    v = np.array([e.get(i, 0.0) for i in d.equipe])
    onze, banc = v[:11].sum(), v[11:]
    return onze + (banc.sum() if d.joker == "bboost" else PLACES @ banc) + (2 if d.joker == "3xc" else 1) * e.get(d.capitaine, 0.0)


def une_saison(x):
    """Toutes les parties d'une saison pour un réglage."""
    fichier, reglages, nom, voile, parties = x
    C = module(fichier)
    for k, v in reglages.items():
        if not hasattr(C, k):
            raise KeyError(k)
        setattr(C, k, v)
    s = Memo(saison(nom, voile))
    g = Gardees(nom, voile)
    C.previsions, g.C = lambda _s: g, C
    if hasattr(C, "brancher_labo"):
        C.brancher_labo(g, nom, voile)
    jour = {gw: dict(zip(ids, E.mean(0)[:, 0] * pr[:, 0])) for gw, (ids, _, E, pr) in g.d.items()}
    out, t0 = {}, time.process_time()
    for v in parties:
        p = jouer(s, C.Politique(variation=v))
        out[v] = dict(points=[j.points - j.cout for j in p.journees], couts=[j.cout for j in p.journees],
                      attendu=[attendu(j.decision, jour[j.gw]) - j.cout for j in p.journees],
                      transferts=[len(j.decision.entrants) if j.decision.joker not in ("wildcard", "freehit") else 0
                                  for j in p.journees],
                      equipes=[(j.decision.equipe, j.decision.capitaine, j.decision.joker) for j in p.journees])
    return nom, voile, out, (time.process_time() - t0) / len(parties)


def cle(fichier, reglages):
    h = hashlib.sha256(Path(fichier).read_bytes()).hexdigest()[:8]
    return f"{Path(fichier).stem}-{h}", json.dumps(reglages, sort_keys=True)


def chemin(fichier, reglages):
    a, b = cle(fichier, reglages)
    return DOSSIER / f"parties-{CHAMPION.stem}" / f"{a}-{hashlib.sha256(b.encode()).hexdigest()[:10]}.pkl"


def lancer(fichier, listes, parties=PARTIES, procs=2, voiles=(1, 0)):
    """Joue ce qui manque : chaque réglage, six saisons, calendrier caché puis normal."""
    deja, taches = {}, []
    for r in listes:
        c = chemin(fichier, r)
        deja[c] = pickle.loads(c.read_bytes()) if c.exists() else {"nom": cle(fichier, r), "saisons": {}, "cpu": {}}
        for voile in voiles:
            for n in guichet.JOUABLES:
                manque = [v for v in range(100, 100 + parties) if v not in deja[c]["saisons"].get((n, voile), {})]
                if manque:
                    taches.append((c, (str(fichier), r, n, voile, manque)))
    with ProcessPoolExecutor(procs) as ex:
        for (c, _), (n, voile, out, cpu) in zip(taches, ex.map(une_saison, [t for _, t in taches])):
            deja[c]["saisons"].setdefault((n, voile), {}).update(out)
            deja[c]["cpu"][n, voile] = cpu
            c.write_bytes(pickle.dumps(deja[c]))
    return deja


def tableau(d, voile, quoi="points", parties=None):
    """Une ligne par saison : somme par partie."""
    out = []
    for n in guichet.JOUABLES:
        p = d["saisons"].get((n, voile))
        if not p:
            return None
        out.append([np.sum(p[v][quoi]) for v in sorted(p)[:parties]])
    k = min(map(len, out))
    return np.array([l[:k] for l in out], float)


def resume(d, base):
    """Écart avec la base, par saison : réel et attendu, caché et normal."""
    l = [f"{d['nom'][0][:-9]:14s} {d['nom'][1]:52s}"]
    for voile in (1, 0):
        a, b = tableau(d, voile), tableau(base, voile)
        if a is None or b is None:
            l.append(" " * 44)
            continue
        k = min(a.shape[1], b.shape[1])
        e = (a[:, :k] - b[:, :k]).mean(1)
        f = (tableau(d, voile, "attendu")[:, :k] - tableau(base, voile, "attendu")[:, :k]).mean(1)
        l.append(f"{'caché' if voile else 'normal'} réel {e.mean():+5.0f} (±{e.std(ddof=1) / 6 ** .5:3.0f}, {(e > 0).sum()}/6)"
                 f" attendu {f.mean():+5.0f} (±{f.std(ddof=1) / 6 ** .5:3.0f}, {(f > 0).sum()}/6)")
    t = np.mean([np.sum(p["transferts"]) for x in d["saisons"].values() for p in x.values()])
    c = np.mean([np.sum(p["couts"]) for x in d["saisons"].values() for p in x.values()])
    return " | ".join(l) + f" | {t:4.0f} transf. coût {c:3.0f} | {np.mean(list(d['cpu'].values())):.0f} s"


def a_part(ds, base, quoi="points"):
    """Réglage choisi sur les cinq autres saisons (caché + normal), noté sur la sixième."""
    G = np.array([np.mean([(tableau(d, v, quoi)[:, :PARTIES] - tableau(base, v, quoi)[:, :PARTIES]).mean(1)
                           for v in (0, 1)], axis=0) for d in ds])
    choix = [int(np.argmax(np.delete(G, k, 1).mean(1))) for k in range(6)]
    return choix, np.array([G[c, k] for k, c in enumerate(choix)])


def reglages(texte):
    return {k.strip(): ast.literal_eval(v) for k, v in
            (p.split("=") for p in texte.split(";") if p.strip())}


if __name__ == "__main__":
    os.makedirs(DOSSIER / f"parties-{CHAMPION.stem}", exist_ok=True)
    if sys.argv[1] == "preparer":
        with ProcessPoolExecutor(2) as ex:
            for n in ex.map(preparer, guichet.JOUABLES):
                print(n, flush=True)
    elif sys.argv[1] == "jouer":
        listes = [reglages(t) for t in sys.argv[3:]] or [{}]
        base = lancer(CHAMPION, [{}])[chemin(CHAMPION, {})]
        for r in listes:
            for d in lancer(Path(sys.argv[2]), [r]).values():
                print(resume(d, base), flush=True)
    elif sys.argv[1] == "lire":
        base = pickle.loads(chemin(CHAMPION, {}).read_bytes())
        for f in sorted((DOSSIER / f"parties-{CHAMPION.stem}").glob("*.pkl"), key=os.path.getmtime):
            d = pickle.loads(f.read_bytes())
            if len(sys.argv) < 3 or sys.argv[2] in str(d["nom"]):
                print(resume(d, base))
