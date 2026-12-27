"""(Déjà mesuré : par poste, frein 1000 : équipe tenue -0,13 (-0,27 ; +0,01), 2/6.)
Apprendre la saison en cours : le reste (réel - prévu) des journées déjà jouées de CETTE saison corrige
les suivantes. Ridge vers zéro, remis à jour chaque semaine. Aucune autre saison ne règle rien ici, sauf la force du frein."""
import sys, os
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
C = V.C
P = np.load(V.D / "pred-base_v.npz")


def monde(s):
    K = V.reponses(s)
    _, T, K, noms = V.monde(s, entrainement=False)
    sc = V.sans_chance(s)
    z = np.array([sc.get((int(g + h), int(i)), 0) for g, h, i in K[:, :3]])
    return K, P[s], z, T, noms


def phi(K, p, T, noms, genre):
    po, nm = K[:, C["poste"]].astype(int), K[:, C["matchs"]]
    q = p / nm
    if genre == "poste":
        return np.column_stack([(po == k) * q for k in (1, 2, 3, 4)])
    if genre == "poste2":
        lp = np.log(K[:, C["prix"]] / np.array([1, 47, 47, 62, 68.])[po])
        return np.column_stack([(po == k) * q for k in (1, 2, 3, 4)] + [(po == k) * q * lp for k in (1, 2, 3, 4)])
    f = np.nan_to_num(T[:, :-24].astype(float))      # tout, réduit
    f = (f - f.mean(0)) / (f.std(0) + 1e-9)
    return np.clip(np.column_stack([f] + [(po == k) * 1. for k in (1, 2, 3, 4)]), -4, 4)


def corriger(s, genre, lam, demi=1e6, seuil=1.0, cible="z"):
    K, p, z, T, noms = monde(s)
    F, nm = phi(K, p, T, noms, genre), K[:, C["matchs"]]
    y = (z if cible == "z" else K[:, 3]) / nm
    q, out = p / nm, p.copy()
    gw, vise = K[:, 0], K[:, 0] + K[:, 1]
    for g in np.unique(gw):
        k = (vise < g) & (q > seuil)
        if not k.any():
            continue
        w = 0.2 * 0.5 ** ((g - vise[k]) / demi)
        A = (F[k] * w[:, None]).T @ F[k] + lam * np.eye(F.shape[1])
        b = np.linalg.solve(A, F[k].T @ (w * (y[k] - q[k])))
        m = gw == g
        out[m] = (q[m] + F[m] @ b * np.clip(q[m] - .5, 0, 1)) * nm[m]
    return out


if __name__ == "__main__":
    for genre, lams in (("tout", (1500, 6000)),):
        for lam in lams:
            for cible in ("z",):
                V.montrer({s: corriger(s, genre, lam, cible=cible) for s in V.S}, f"EL-{genre}-{lam}-{cible}", contre="J-base_v", coeurs=2)
