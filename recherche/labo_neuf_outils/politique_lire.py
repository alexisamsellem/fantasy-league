"""Plan d'expérience : une régression des points sur les réglages tirés au hasard. Puis la politique choisie sans la saison jouée."""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_neuf as N, labo_decisions as L
import numpy as np
C = L.module(sys.argv[1])
d = pickle.load(open(N.D / f"plan-{sys.argv[1].split('/')[-1][:-3]}.pkl", "rb"))
noms = list(C.BORNES)
lo, hi = np.array(list(C.BORNES.values())).T
U = np.array([[2 * (th[c] - a) / (b - a) - 1 for c, a, b in zip(noms, lo, hi)] for _, _, th, _ in d])
S, W = np.array([x[0] for x in d]), np.array([x[1] for x in d])
neutre = np.array([2 * (C.TH[c] - a) / (b - a) - 1 for c, a, b in zip(noms, lo, hi)])
Y = {"réel": np.array([sum(x[3]["points"]) for x in d], float), "attendu": np.array([sum(x[3]["attendu"]) for x in d], float)}


def design(U):
    return np.concatenate([U, U ** 2 - 1 / 3], 1)


def dem(z, m):
    z = z.astype(float).copy()
    for s in np.unique(S[m]):
        for w in (0, 1):
            k = m & (S == s) & (W == w)
            z[k] -= z[k].mean(0)
    return z


def ajuster(y, m, frein):
    A, b = dem(design(U), m)[m], dem(y, m)[m]
    P = np.diag(np.r_[np.full(len(noms), frein), np.full(len(noms), 2 * frein)])
    return np.linalg.solve(A.T @ A + P, A.T @ b), b - A @ np.linalg.solve(A.T @ A + P, A.T @ b), A


tout = np.ones(len(d), bool)
print(len(d), "parties")
for nom, y in Y.items():
    w, r, A = ajuster(y, tout, 1e-6)
    V = np.linalg.inv(A.T @ A) * r.var() * len(r) / (len(r) - A.shape[1])
    print(nom, "écart-type du reste %.0f" % r.std())
    for k, c in enumerate(noms):
        print("  %-10s pente %+6.1f ± %.1f   courbure %+6.1f ± %.1f" % (c, w[k], V[k, k] ** .5, w[k + len(noms)], V[k + len(noms), k + len(noms)] ** .5))
r = np.random.default_rng(0)
Z = np.clip(neutre + r.uniform(-1, 1, (60000, len(noms))) * r.uniform(0, 1, (60000, 1)), -1, 1)
for frein in (100, 300, 1000):                # variance du bruit / variance attendue d'un effet
    gains = []
    for s in np.unique(S):
        w = ajuster(Y["réel"], S != s, frein)[0]
        u = Z[(design(Z) @ w).argmax()]
        k = S == s
        # Note sur la saison laissée dehors, par la régression de cette saison seule, freinée.
        v = ajuster(Y["réel"], k, 100)[0]
        gains.append(float(((design(u[None]) - design(neutre[None])) @ v)[0]))
        if frein == 300:
            print(s, {c: round(float(a + (b - a) * (x + 1) / 2), 3) for c, x, a, b in zip(noms, u, lo, hi)})
    print("frein", frein, "gain estimé hors saison", np.round(gains), "moyenne %.1f ± %.1f" % (np.mean(gains), np.std(gains, ddof=1) / 6 ** .5))
