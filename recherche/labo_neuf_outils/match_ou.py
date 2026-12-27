"""Où le modèle de match mérite-t-il plus que le mélange ? Poids optimal (régression du reste sur l'écart entre les deux), par cas."""
import sys, pickle
sys.path[:0] = ['/home/user/fantasy-league', '/home/user/fantasy-league/recherche/labo_neuf_outils']
from recherche import labo_vague2 as V
from match_cale import cale, B
import numpy as np
R = pickle.load(open("/home/user/fantasy-league/data/recherche/labo-neuf/susp.pkl", "rb"))
M = {s: cale(s, False) for s in V.S}
cas = {"tout": lambda K: K[:, 0] > 0, "J": lambda K: K[:, 1] == 0, "J+1": lambda K: K[:, 1] == 1, "J+2-4": lambda K: K[:, 1] > 1, "GB": lambda K: K[:, 6] == 1, "DEF": lambda K: K[:, 6] == 2,
       "MIL": lambda K: K[:, 6] == 3, "ATT": lambda K: K[:, 6] == 4, "J1-6": lambda K: K[:, 0] <= 6, "J7-19": lambda K: (K[:, 0] > 6) & (K[:, 0] < 20),
       "J20+": lambda K: K[:, 0] >= 20, "8 M et plus": lambda K: K[:, 8] >= 80, "moins de 5,5": lambda K: K[:, 8] < 55, "double": lambda K: K[:, 10] == 2}
for n, f in cas.items():
    o = []
    for s in V.S:
        K, p, z = R[s][:3]
        m = M[s] / K[:, 10]
        k = f(K) & (np.maximum(p, m) > 2.5) & ((K[:, 10] == 1) | (n == "double"))
        d = m - p
        X = np.column_stack([d[k], p[k], np.ones(k.sum())])
        o.append(np.linalg.lstsq(X, (z - p)[k], rcond=None)[0][0])
    print(f"{n:14s} {np.round(o, 2)} moy {np.mean(o):+.2f} ± {np.std(o, ddof=1) / 6 ** .5:.2f}")
