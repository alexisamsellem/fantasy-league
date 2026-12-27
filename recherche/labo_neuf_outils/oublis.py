"""Les oublis : cinq faits que nos modèles ne lisent pas, mis en signaux, puis pesés sur le reste des cinq autres saisons.
Mesure : erreur, puis équipe tenue (bruit du juge)."""
import os, sys, pickle
os.environ["BRUIT_JUGE"] = "1"
sys.path[:0] = ['/home/user/fantasy-league', '/home/user/fantasy-league/recherche/labo_neuf_outils']
from recherche import labo_vague2 as V, guichet
from regimes import signes
from math import comb
import numpy as np
R = pickle.load(open("/home/user/fantasy-league/data/recherche/labo-neuf/susp.pkl", "rb"))


def ban(jaunes, joues, u, h):
    """Chance d'être suspendu h journées plus tard (h >= 1) : 5 jaunes avant le 20e match du club (1 match), 10 avant le 33e (2)."""
    t = 0.0
    for seuil, limite, duree in ((5, 19, 1), (10, 32, 2)):
        k = seuil - jaunes
        if k < 1:
            continue
        for d in range(duree):
            n = h - d                       # le jaune fatal tombe au n-ième match à venir
            if n >= k and joues + n <= limite:
                t += comb(n - 1, k - 1) * u ** k * (1 - u) ** (n - k)
    return t


def signaux(s):
    K, p, z, q, y, j, mc, u, jo = R[s]
    _, T, _, noms = V.monde(s, entrainement=False)
    nt = len(noms)
    f = lambda c: np.nan_to_num(T[:, noms.index(c)].astype(float))                          # noqa: E731
    pres = np.nan_to_num(T[:, noms.index("presence")].astype(float), nan=1.0)
    poids = np.where(f("part_xg") > 0, f("part_xg"), f("part_menace"))
    rec = np.clip(1.5 * f("minutes_0.8") / 90, 0, 1)
    d = {}
    for g, h, c, w in zip(K[:, 0], K[:, 1], K[:, 7], poids * (1 - pres) * rec):
        d[g, h, c] = d.get((g, h, c), 0) + w
    absent = np.array([d[g, h, c] for g, h, c in zip(K[:, 0], K[:, 1], K[:, 7])]) - poids * (1 - pres) * rec
    absent = np.clip(absent, 0, .6)
    attaque = T[:, nt + 3] * np.clip(f("minutes_0.8") / 75, 0, 1)                # points d'attaque attendus (talent)
    pr = np.clip(u * q * .95, 0, .4)
    b = np.array([ban(int(a), int(m), x, int(h)) if h and a >= 1 and a <= 9 else 0.0 for a, m, x, h in zip(j, mc, pr, K[:, 1])])
    ret = (f("absence") >= 3) & (pres > .5)
    sg = signes(s)
    e = np.array([sg[int(g), int(c)][3:5] for g, c in zip(K[:, 0], K[:, 7])])
    h0 = K[:, 1] == 0
    return np.column_stack([attaque * absent / (1 - absent), -b * p, ret * h0 * p, ret * ~h0 * p, -e[:, 0] * h0 * p, -e[:, 1] * p])


NOMS = ["buts des absents", "suspension", "retour, ce jour", "retour, ensuite", "sans enjeu", "condamné"]
if __name__ == "__main__":
    B = np.load(V.D / "pred-base_v.npz")
    F = {s: signaux(s) for s in V.S}
    pickle.dump(F, open("/home/user/fantasy-league/data/recherche/labo-neuf/oublis.pkl", "wb"))
    C, P = [], {}
    for s in V.S:
        A, b = np.zeros((6, 6)), np.zeros(6)
        for t in V.S:
            if t == s:
                continue
            K, p, z = R[t][:3]
            k = (p > 1.5) & (K[:, 10] <= 2)
            X = F[t][k] - 0
            r = (z - p)[k]
            r = r - r.mean()
            X = X - X.mean(0)
            A += X.T @ X
            b += X.T @ r
        w = np.linalg.solve(A + 50 * np.eye(6), b)
        C.append(w)
        K, p = R[s][:2]
        P[s] = np.maximum(p + F[s] @ w * np.clip(p - .5, 0, 1), 0) * K[:, 10]
        X, r = F[s][k2 := (p > 1.5)], (R[s][2] - p)[p > 1.5]
        print(s, dict(zip(NOMS, w.round(2))), "| seule :", np.linalg.lstsq(np.column_stack([X, np.ones(len(X))]), r, rcond=None)[0][:6].round(2), flush=True)
    np.savez_compressed("/home/user/fantasy-league/data/recherche/labo-neuf/oublis-pred.npz", **P)
    V.montrer(P, "NM-oublis", contre="J-base_v", coeurs=1)
