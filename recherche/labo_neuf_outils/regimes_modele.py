"""Réseaux qui lisent aussi le moment de la saison : repos, charge, Europe, enjeu. Même graines que la base."""
import os, sys, time
os.environ["BRUIT_JUGE"] = "1"
sys.path[:0] = ['/home/user/fantasy-league', '/home/user/fantasy-league/recherche/labo_neuf_outils']
from recherche import labo_vague2 as V
from regimes import signes
import numpy as np
from concurrent.futures import ProcessPoolExecutor
F = "/home/user/fantasy-league/data/recherche/labo-neuf/regnets-%s.npy"


def colonnes(v, h, avance):
    """repos et charge ne parlent que de la journée même ; l'enjeu, de toutes."""
    v = np.array(v, float)
    m0 = (h == 0) * 1.0
    return np.column_stack([m0 * (v[:, 0] < 5), m0 * (v[:, 0] > 12), m0 * v[:, 1], v[:, 2], v[:, 3], v[:, 4], v[:, 5],
                            v[:, 3] * m0, v[:, 2] * m0 * (v[:, 0] < 5), v[:, 2] * (avance >= 24)])


def job(s):
    m = V.L._module(V.BASE)
    (X, y, z, s60, j), T, K, noms = V.monde(s, m)
    e, t0 = [], time.process_time()
    for a in V.S:
        if a == s:
            continue
        sg, lieux = signes(a), V._lire("ex", a)[3]
        for g, l in zip(V.guichet.charger(a).gws, lieux):
            e.append(colonnes([sg[g, int(c)] for c in l[:, 0]], l[:, 1], g))
    sg = signes(s)
    t = colonnes([sg[int(g), int(c)] for g, c in zip(K[:, 0], K[:, 7])], K[:, 1], K[:, 0])
    N = m.Neurones(np.column_stack([X, np.concatenate(e)]).astype(np.float32), y, z)
    pr = np.nan_to_num(T[:, noms.index("presence")], nan=1.0)
    np.save(F % s, N.predict(np.column_stack([T, t]).astype(np.float32)) * pr * K[:, 10])
    return s, time.process_time() - t0


if __name__ == "__main__":
    with ProcessPoolExecutor(1) as ex:
        for r in ex.map(job, V.S):
            print(r, flush=True)
    B = np.load(V.D / "pred-base_v.npz")
    P = {}
    for s in V.S:
        d = np.load(V.D / f"compv-{s}.npz")
        P[s] = B[s] + .5 * (np.load(F % s) - np.mean([d[f"n{k}"] for k in range(9)], 0))
    V.montrer(P, "NM-regimes", contre="J-base_v", coeurs=1)
