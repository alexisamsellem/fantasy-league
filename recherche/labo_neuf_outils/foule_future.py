"""Professeur moins bruyant que les points : ce que la foule fera dans trois semaines. On apprend à la prévoir, puis on
regarde si cette prévision annonce le reste (réel - prévu) de la base, à tous les horizons."""
import sys
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_vague2 as V, guichet
import numpy as np
B, D = np.load(V.D / "pred-base_v.npz"), {}
m = V.L._module(V.BASE)


def cible(s):
    """{(gw, joueur): hausse de la racine de sa part de managers entre gw et gw + 3}"""
    sa, o = guichet.charger(s), {}
    part = {g: {i: l["selection"] for i, l in j.items()} for g, j in sa.lignes.items()}
    tot = {g: sum(p.values()) / 15 for g, p in part.items()}
    for g in part:
        h = next((x for x in (g + 3, g + 4, g + 2) if x in part), None)
        if h:
            for i, v in part[g].items():
                if i in part[h]:
                    o[g, i] = np.sqrt(part[h][i] / tot[h]) - np.sqrt(v / tot[g])
    return o


for s in V.S:
    _, T, K, noms = V.monde(s, entrainement=False)
    c = cible(s)
    k0 = np.array([c.get((int(g), int(i)), np.nan) for g, _, i in K[:, :3]])
    sc = V.sans_chance(s)
    z = np.array([sc.get((int(g + h), int(i)), 0) for g, h, i in K[:, :3]]) / K[:, 10]
    D[s] = (K, np.nan_to_num(T[:, :-16]), k0, B[s] / K[:, 10], z)
pentes = []
for s in V.S:
    X = np.concatenate([D[t][1][(D[t][0][:, 1] == 0) & ~np.isnan(D[t][2])] for t in V.S if t != s])
    y = np.concatenate([D[t][2][(D[t][0][:, 1] == 0) & ~np.isnan(D[t][2])] for t in V.S if t != s])
    f = m.arbres(X, y, 200, 24, graine=1, part=.5)
    K, T, k0, b, z = D[s]
    q0 = K[:, 1] == 0
    dit = dict(zip(zip(K[q0, 0], K[q0, 2]), f.predict(T[q0])))
    p = np.array([dit.get((g, i), 0.0) for g, i in zip(K[:, 0], K[:, 2])])
    ok = ~np.isnan(k0)
    l = [np.corrcoef(p[ok & q0], k0[ok & q0])[0, 1]]
    for h in ((0,), (1, 2), (3, 4)):
        e = (b > 2) & np.isin(K[:, 1], h)
        A = np.column_stack([p[e] / p[e].std(), b[e], np.ones(e.sum())])
        l.append(np.linalg.lstsq(A, (z - b)[e], rcond=None)[0][0])
    pentes.append(l)
    print(s, "corrélation avec la vraie hausse %.2f ; reste par écart-type du signal, J %+.3f, J+1-2 %+.3f, J+3-4 %+.3f" % tuple(l), flush=True)
p = np.array(pentes)
print("moyenne", p.mean(0).round(3), "±", (p.std(0, ddof=1) / 6 ** .5).round(3))
