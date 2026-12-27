"""Modèle de match complet, comme un parieur : chaque match est joué des milliers de fois (score, buteurs, passeurs,
clean sheet, arrêts, bonus partagés entre les 22), puis compté au barème FPL. Mesuré seul et mêlé à la base."""
import sys, time
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_vague2 as V
import numpy as np

SIMS = 2000


def simuler(ld, le, J, r, sims=SIMS):
    """Points moyens de chaque joueur d'un match. J : camp, poste, p60, p1, minutes si titulaire, buts et passes
    par 90, arrêts par 90, jaunes par 90, bps de fond par 90."""
    camp, po, p60, p1, mt, nb, na, sv, ja, bf = J.T
    n, camp, po = len(J), camp.astype(int), po.astype(int)
    u = r.random((sims, n))
    mn = np.where(u < p60, mt, np.where(u < p1, 22.0, 0.0)) / 90
    present, plein = mn > 0, u < p60
    buts = np.stack([r.poisson(ld, sims), r.poisson(le, sims)], 1)
    G, A = np.zeros((sims, n)), np.zeros((sims, n))
    for c in (0, 1):
        ici = np.flatnonzero(camp == c)
        wg, wa = np.cumsum(mn[:, ici] * nb[ici], 1), np.cumsum(mn[:, ici] * na[ici], 1)
        for k in range(int(buts[:, c].max())):
            s = np.flatnonzero(buts[:, c] > k)
            for w, M, part in ((wg, G, 0.97), (wa, A, 0.86)):          # contre son camp ; sans passe comptée
                v = r.random(len(s)) / part
                ok = v < 1
                q = (w[s] < (v * w[s, -1])[:, None]).sum(1).clip(max=len(ici) - 1)
                np.add.at(M, (s[ok], ici[q[ok]]), 1)
    contre = buts[:, 1 - camp]
    blanc = plein * (contre == 0)
    arrets = r.poisson(np.clip(sv * (0.5 + 0.5 * np.array([le, ld])[camp] / 1.35), 0, 9) * mn)
    bps = (bf * mn + G * np.array([0, 12, 12, 18, 24])[po] + 9 * A + 12 * blanc * (po <= 2)
           + r.normal(0, 6, (sims, n))) * present - 99 * ~present
    ordre = np.argsort(-bps, 1)[:, :3]
    bonus = np.zeros((sims, n))
    for k in range(3):
        bonus[np.arange(sims), ordre[:, k]] = 3 - k
    pts = (present * 1.0 + plein + G * np.array([0, 10, 6, 5, 4])[po] + 3 * A + blanc * np.array([0, 4, 4, 1, 0])[po]
           - (contre * np.minimum(mn, 1)).astype(int) // 2 * (po <= 2) * plein + arrets // 3 - ja * mn + bonus)
    return pts.mean(0)


def saison(s):
    t0 = time.process_time()
    m = V.L._module(V.BASE)
    _, T, K, noms = V.monde(s, m, entrainement=False)
    dos, c, r = V._lire("te", s)[4], np.load(V.D / f"compv-{s}.npz"), np.random.default_rng(0)
    m.guichet = type("G", (), dict(par_saison=staticmethod(lambda f, n: [V._lire("bi", t) for t in n])))
    ap = m.reperes([t for t in V.S if t != s])[0]
    k = lambda x: np.nan_to_num(T[:, noms.index(x)])                                    # noqa: E731
    la = np.nan_to_num(T[:, noms.index("presence")], nan=1.0)
    nt = len(noms)
    p60 = c["p60"]
    p1 = np.maximum(c["p1"], p60)
    po = K[:, 6].astype(int)
    xs = 60 * (T[:, nt] * np.array([0, 12, 12, 18, 24])[po] + 9 * T[:, nt + 1]) / 60
    fond = np.clip((k("matchs_vus") * k("minutes_0.94") / 90 * k("bps90") + 6 * np.array([0, 16, 15, 12, 10])[po])
                   / (k("matchs_vus") * k("minutes_0.94") / 90 + 6) - xs - 12 * T[:, noms.index("sans_encaisser")] * (po <= 2), 2, 22)
    sv = np.where(po == 1, (k("matchs_vus") * k("arrets90") + 6 * 3.0) / (k("matchs_vus") + 6), 0)
    J = np.column_stack([0 * p60, po, p60, p1, np.clip(k("minutes_titulaire"), 60, 90), T[:, nt], T[:, nt + 1], sv,
                         np.clip(k("jaunes90"), 0.05, 0.35), fond])
    out = np.zeros(len(K))
    for g, d in zip(sorted(set(K[:, 0])), dos):
        clubs, X, R, cotes, jours = d
        b, n = m.ajuster_clubs(clubs, R, X @ ap), len(clubs)
        pos = {x: q for q, x in enumerate(clubs)}
        portee = [x for x in range(5) if ((K[:, 0] == g) & (K[:, 1] == x)).any()]      # une journée peut manquer
        for h, (premier, matchs) in zip(portee, jours):
            ici = np.flatnonzero((K[:, 0] == g) & (K[:, 1] == h) & (p1 > 0.04))
            cl = K[ici, 7]
            for a, e in matchs:
                x, y = cotes[a, e] if premier and (a, e) in cotes else (
                    np.exp(b[-2] + b[-1] + b[pos[a]] + b[n + pos[e]]), np.exp(b[-2] + b[pos[e]] + b[n + pos[a]]))
                q = ici[(cl == a) | (cl == e)]
                j = J[q].copy()
                j[:, 0] = K[q, 7] == e
                if len(q) and 0 < j[:, 0].sum() < len(q):
                    out[q] += simuler(x, y, j, r)
    return s, out, time.process_time() - t0


if __name__ == "__main__":
    B, P = np.load(V.D / "pred-base_v.npz"), {}
    for s in V.S:
        _, P[s], t = saison(s)
        K = V.reponses(s)
        m = (B[s] > 2) & (K[:, 10] == 1)
        print(s, round(t), "s ; moyenne match / base / réel par poste",
              [tuple(np.round([x[m & (K[:, 6] == q)].mean() for x in (P[s], B[s], K[:, 3])], 2)) for q in (1, 2, 3, 4)],
              "corr", np.corrcoef(P[s][m], B[s][m])[0, 1].round(3), "corr réel", np.corrcoef(P[s][m], K[m, 3])[0, 1].round(4),
              np.corrcoef(B[s][m], K[m, 3])[0, 1].round(4), flush=True)
    np.savez_compressed("/home/user/fantasy-league/data/recherche/labo-neuf/match.npz", **P)
