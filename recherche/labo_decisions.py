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
CHAMPION = DOSSIER / os.environ.get("BASE", "b17.py")         # copie figée de la base étudiée
REFERENCE = DOSSIER / os.environ.get("REF", "q28.py")      # base + plan : ce qu'il faut battre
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


# Poids de chaque modèle dans la base 17 : morceaux, arbre, linéaire, arbres à signaux, réseaux.
POIDS_17 = np.array([2, 1, 3, 6, 12]) / 24


def composantes(C, p, vue, gws):
    """[modèle, joueur, journée] : ce que `_calculer` de la base 17 mélange, modèle par modèle."""
    cles, X, noms, lieux, dossier = C.variables(vue, gws)
    E = np.zeros((5, len(vue.joueurs), len(gws)))
    h = noms.index("horizon")
    X[:, h] = np.minimum(X[:, h], 4)
    C.remplir_clubs(X, noms, lieux, dossier, p.reperes[0])
    tout = np.column_stack([X, C.talent(X, noms, p.reperes[1]), C.signaux(vue, gws),
                            C.foule(X, noms)]).astype(np.float32)
    la = np.nan_to_num(X[:, noms.index("presence")], nan=1.0)
    base = tout[:, :-24]
    P = [p.morceaux.predict(base), *(f.predict(base) * la for f in p.directs),
         np.mean([f.predict(tout[:, :-16]) for f in p.signaux], axis=0) * la, p.neurones.predict(tout) * la]
    pos, col = {i: k for k, i in enumerate(vue.joueurs)}, {g: k for k, g in enumerate(gws)}
    ou = np.array([(pos[i], col[g]) for i, g in cles])
    E[:, ou[:, 0], ou[:, 1]] = np.array(P) * X[:, noms.index("nb_matchs")]
    return E


def preparer_17(nom):
    C = module(CHAMPION, "champion_labo")
    p = C.Previsions(saison(nom, False))
    C.HORIZON = 40                       # seulement un code de colonne, une fois les modèles appris
    for voile in (0, 1):
        s, out = saison(nom, voile), {}
        for gw in s.gws:
            vue = s.vue(gw)
            gws = [g for g in range(gw, 39) if g in vue.calendrier]
            E = composantes(C, p, vue, gws)
            out[gw] = (list(vue.joueurs), gws, E, np.ones(E.shape[1:]))
        (DOSSIER / f"prev-{CHAMPION.stem}-{nom}-{voile}.pkl").write_bytes(pickle.dumps(out, 5))
    return nom


def moyenne(E):
    """La prévision du mélange, à partir de ses modèles."""
    return np.tensordot(POIDS_17, E, 1) if len(E) == 5 else E.mean(0)


def lire_previsions(nom, voile):
    return pickle.loads((DOSSIER / f"prev-{CHAMPION.stem}-{nom}-{voile}.pkl").read_bytes())


class Gardees:
    """Se comporte comme `Previsions` du champion, sans entraîner."""

    def __init__(self, nom, voile):
        self.nom, self.voile = nom, voile
        self.d, self.deja, self.reves = lire_previsions(nom, voile), {}, {}

    def __call__(self, vue, gws):
        cle = (vue.gw, tuple(gws))
        if cle not in self.deja:
            ids, toutes, E, pr = self.d[vue.gw]
            k = [toutes.index(g) for g in gws]
            M = moyenne(E)[:, k] * pr[:, k]
            self.deja[cle] = dict(zip(ids, M))
        return self.deja[cle]

    # Ce que demandent les essais qui datent les jokers par leur gain prévu (essai 18).
    def longues(self, vue):
        ids, toutes, E, pr = self.d[vue.gw]
        fin = max(vue.gw + 4, regles.FENETRES[regles.fenetre(vue.gw)][1])
        k = [n for n, g in enumerate(toutes) if g <= fin]
        return ids, [toutes[n] for n in k], moyenne(E)[:, k] * pr[:, k]

    def chances(self, vue, gws):
        """({joueur: ligne}, [joueur, journée]) : chance d'entrer en jeu."""
        if not hasattr(self, "p1"):
            self.p1 = pickle.loads((DOSSIER / f"p1-{self.nom}-{self.voile}.pkl").read_bytes())
        qui, toutes, P = self.p1[vue.gw]
        return {i: k for k, i in enumerate(qui)}, P[:, [toutes.index(g) for g in gws]]

    def par_modele(self, vue, ids, gws):
        """[modèle, joueur] : points prévus par chaque modèle, sur les journées `gws`."""
        qui, toutes, E, pr = self.d[vue.gw]
        pos = {i: k for k, i in enumerate(qui)}
        k = [toutes.index(g) for g in gws]
        return (E[:, [pos[i] for i in ids]] * pr[[pos[i] for i in ids]])[:, :, k].sum(2)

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


def attendu_auto(equipe, capitaine, joker, e, p):
    """Points attendus, remplacements comptés joueur par joueur avec la chance d'entrer en jeu."""
    f = lambda i: e.get(i, 0.0)                                              # noqa: E731
    q = lambda i: min(max(p.get(i, 0.0), 0.01), 0.995)                       # noqa: E731
    vice = max(f(i) for i in equipe[:11] if i != capitaine)
    total = (f(capitaine) + (1 - q(capitaine)) * vice) * (2 if joker == "3xc" else 1) + sum(f(i) for i in equipe[:11])
    if joker == "bboost":
        return total + sum(f(i) for i in equipe[11:])
    total += (1 - q(equipe[0])) * f(equipe[11])
    absents, venus = np.array([1.0]), np.array([1.0])
    for i in equipe[1:11]:
        absents = np.convolve(absents, (q(i), 1 - q(i)))
    plus = 1 - np.cumsum(absents)
    for j in equipe[12:]:
        total += f(j) * venus @ plus[:len(venus)]
        venus = np.convolve(venus, (1 - q(j), q(j)))
    return total


_jour = {}


def completer(d):
    """Ajoute la note « auto » aux parties qui ne l'ont pas."""
    for (n, voile), ps in d["saisons"].items():
        f = DOSSIER / f"p1-{n}-{voile}.pkl"
        if all("auto" in p for p in ps.values()) or not CHAMPION.stem.startswith("b17") or not f.exists():
            continue
        if (n, voile) not in _jour:
            E, P = lire_previsions(n, voile), pickle.loads(f.read_bytes())
            _jour[n, voile] = [(dict(zip(E[g][0], (moyenne(E[g][2])[:, 0] * E[g][3][:, 0]).tolist())),
                                dict(zip(P[g][0], P[g][2][:, 0].tolist()))) for g in sorted(E)]
        for p in ps.values():
            p["auto"] = [attendu_auto(*q, *j) - c for q, j, c in zip(p["equipes"], _jour[n, voile], p["couts"])]
    return d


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
    jour = {gw: dict(zip(ids, moyenne(E)[:, 0] * pr[:, 0])) for gw, (ids, _, E, pr) in g.d.items()}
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
    if quoi == "auto":
        completer(d)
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
        try:
            h = (tableau(d, voile, "auto")[:, :k] - tableau(base, voile, "auto")[:, :k]).mean(1)
            auto = f" auto {h.mean():+5.1f} (±{h.std(ddof=1) / 6 ** .5:3.1f}, {(h > 0).sum()}/6)"
        except KeyError:
            auto = ""
        l.append(f"{'caché' if voile else 'normal'} réel {e.mean():+5.0f} (±{e.std(ddof=1) / 6 ** .5:3.0f}, {(e > 0).sum()}/6)"
                 f" attendu {f.mean():+5.0f} (±{f.std(ddof=1) / 6 ** .5:3.0f}, {(f > 0).sum()}/6)" + auto)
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
            for n in ex.map(preparer_17 if CHAMPION.stem.startswith("b17") else preparer, guichet.JOUABLES):
                print(n, flush=True)
    elif sys.argv[1] == "jouer":
        listes = [reglages(t) for t in sys.argv[3:]] or [{}]
        base = lancer(REFERENCE, [{}])[chemin(REFERENCE, {})]
        for r in listes:
            for d in lancer(Path(sys.argv[2]), [r]).values():
                print(resume(d, base), flush=True)
    elif sys.argv[1] == "lire":
        base = pickle.loads(chemin(REFERENCE, {}).read_bytes())
        for f in sorted((DOSSIER / f"parties-{CHAMPION.stem}").glob("*.pkl"), key=os.path.getmtime):
            d = pickle.loads(f.read_bytes())
            if len(sys.argv) < 3 or sys.argv[2] in str(d["nom"]):
                print(resume(d, base))
