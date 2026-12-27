"""Même lecture que politique_lire et politique_choisir, avec les points sans chance : bruit d'une partie bien plus faible."""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league', '/home/user/fantasy-league/recherche/labo_neuf_outils']
from recherche import relire_sans_chance as X, labo_neuf as N
from simulateur import regles
import numpy as np
F = X.lignes()


def note(s, p, couts=None):
    """Points sans chance d'une partie du labo ; les transferts payants viennent de la partie."""
    t = 0.0
    for g, (e, c, jo) in zip(sorted(F[s]), p["equipes"]):
        f = F[s][g]
        v = e[1] if e[0] == c else e[0]
        t += regles.points_equipe(e, c, v, {i: f[i][1] if i in f else regles.Fiche(0, 0, 0) for i in e}, jo)
    return t - p["cout"]


if __name__ == "__main__":
    for f in ("plan-pol.pkl", "plan-pol2.pkl"):
        d = pickle.load(open(N.D / f, "rb"))
        for x in d:
            x[3].setdefault("sc", note(x[0], x[3]))
        (N.D / f).write_bytes(pickle.dumps(d))
    for f in N.D.glob("parties-*.pkl"):
        d = pickle.load(open(f, "rb"))
        for (s, w), ps in d.items():
            for p in ps:
                p.setdefault("sc", note(s, p))
        f.write_bytes(pickle.dumps(d))
    c = {k: v for k, v in pickle.load(open(max(N.D.glob("parties-champion28*.pkl"), key=lambda f: f.stat().st_size), "rb")).items()}
    for f in sorted(N.D.glob("parties-*.pkl")):
        d = pickle.load(open(f, "rb"))
        for w in (1, 0):
            for q in ("points", "sc"):
                val = lambda p: sum(p["points"]) if q == "points" else p["sc"]                      # noqa: E731
                e = np.array([np.mean([val(a) - val(b) for a, b in zip(d.get((s, w), []), c[s, w])] or [np.nan]) for s in X.S])
                sd = np.mean([np.std([val(a) - val(b) for a, b in zip(d.get((s, w), []), c[s, w])] or [np.nan]) for s in X.S])
                print(f"{f.stem[8:]:30s} {'caché ' if w else 'normal'} {q:6s} {np.round(e)} {e.mean():+.1f} ± {e.std(ddof=1) / 6 ** .5:.1f}  écart-type d'une partie {sd:.0f}")
