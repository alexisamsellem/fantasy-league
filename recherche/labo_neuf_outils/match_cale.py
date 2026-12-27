"""Variante : le modèle de match ramené à la moyenne et à l'étalement de la base, poste par poste et journée par journée."""
import os, sys
os.environ["BRUIT_JUGE"] = "1"
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
M, B = np.load("/home/user/fantasy-league/data/recherche/labo-neuf/match.npz"), np.load(V.D / "pred-base_v.npz")


def cale(s, etale=True):
    K, m, b = V.reponses(s), M[s].copy(), B[s]
    for g in np.unique(K[:, 0]):
        for p in (1, 2, 3, 4):
            q = (K[:, 0] == g) & (K[:, 6] == p)
            u = q & (b > 2)
            if u.sum() > 5:
                pente = b[u].std() / m[u].std() if etale else 1
                m[q] = np.where(m[q] > 0, b[u].mean() + pente * (m[q] - m[u].mean()), 0)
    return m


if __name__ == "__main__":
    for etale, w in ((False, .33), (True, .33), (True, .5)):
        V.montrer({s: (1 - w) * B[s] + w * cale(s, etale) for s in V.S}, f"NM-cale{int(etale)}-{w}", contre="J-base_v", coeurs=1)
