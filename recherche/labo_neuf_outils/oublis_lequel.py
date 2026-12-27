"""Lequel des trois oublis coûte des points ? Chacun ajouté seul aux prévisions gardées, calendrier normal, 12 parties."""
import sys, pickle, json
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_neuf as N, labo_vague2 as V, labo_decisions as L
from concurrent.futures import ProcessPoolExecutor
import numpy as np
D = N.D
F, W = pickle.load(open(D / "oublis.pkl", "rb")), json.load(open(D / "oublis.json"))


class Plus(N.Gardees):
    def __init__(self, nom, voile, quoi):
        super().__init__(nom, voile)
        K = V.reponses(nom)
        x = F[nom][:, [0, 1, 3]] * np.array(W[nom]) * np.array(quoi) @ np.ones(3) * K[:, 10]
        self.plus = {}
        for (g, h, i), v in zip(K[:, :3].astype(int), x):
            if v:
                self.plus.setdefault(g, {})[i, g + h] = v

    def __call__(self, vue, gws):
        neuf = vue.gw not in self.deja
        o = super().__call__(vue, gws)
        if neuf:
            o = self.deja[vue.gw] = {i: v.copy() for i, v in o.items()}
            for (i, g), v in self.plus.get(vue.gw, {}).items():
                if g in gws and i in o:
                    k = list(gws).index(g)
                    o[i][k] = max(0, o[i][k] + v * min(1, max(0, o[i][k] - .5)))
        self.parts.clear()
        return o


def job(x):
    nom, quoi, n = x
    N.Gardees = lambda a, b: Plus(a, b, quoi)
    return sum(1 for _ in ()), nom, quoi, [sum(p["points"]) for p in N._saison((str(N.CHAMPION), nom, 0, [(100 + k, {}) for k in range(n)]))[3]]


if __name__ == "__main__":
    n, r = 12, {}
    cas = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
    with ProcessPoolExecutor(N.PROCS, max_tasks_per_child=1) as ex:
        for _, s, q, pts in ex.map(job, [(s, q, n) for q in cas for s in V.S]):
            r[s, q] = pts
            if s == V.S[-1]:
                e = np.array([np.mean(np.array(r[t, q]) - np.array(r[t, cas[0]])) for t in V.S])
                print(dict(zip(cas, ("champion", "buts des absents", "suspensions", "retours")))[q], e.round(), "%.1f ± %.1f" % (e.mean(), e.std(ddof=1) / 6 ** .5), flush=True)
