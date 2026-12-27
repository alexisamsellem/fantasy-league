"""Le modèle de match mêlé à la base, poids par poids ; bruit du juge."""
import os, sys
os.environ["BRUIT_JUGE"] = "1"
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np
M, B = np.load("/home/user/fantasy-league/data/recherche/labo-neuf/match.npz"), np.load(V.D / "pred-base_v.npz")
for w in [float(x) for x in sys.argv[1:]]:
    V.montrer({s: (1 - w) * B[s] + w * M[s] for s in V.S}, f"NM-{w}", contre="J-base_v", coeurs=1)
