# -*- coding: utf-8 -*-
"""Greffe un modèle de match complet : chaque match est joué des milliers de fois, puis compté au barème FPL.

    python3 recherche/greffe_match.py recherche/champion.py data/recherche/neuf-match.py [poids]

Marche sur le champion 28 et ses descendants (il faut `Morceaux`, `talent` et `ajuster_clubs`)."""
import sys

BLOC = '''# ------------------------------------------------------- le match, joué des milliers de fois ----

TIRAGES_MATCH = 2000
POIDS_MATCH = 0.33                       # sa part dans la prévision ; le reste au mélange des modèles
BPS_BUT = np.array([0, 12, 12, 18, 24])
FOND_BPS = np.array([0, 16, 15, 12, 10])                # bps d'un match plein, par poste


def simuler_match(ld, le, J, r):
    """Points moyens de chaque joueur d'un match dont on attend `ld` et `le` buts.
    J : camp, poste, chances de jouer 60 minutes et d'entrer, minutes d'un titulaire, buts et passes
    par 90, arrêts, jaunes, bps de fond. Les buts d'un club se partagent entre ceux qui sont sur le terrain."""
    camp, po, p60, p1, mt, nb, na, sv, ja, bf = J.T
    n, camp, po, sims = len(J), camp.astype(int), po.astype(int), TIRAGES_MATCH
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
            for w, M, part in ((wg, G, 0.97), (wa, A, 0.86)):   # contre son camp ; but sans passe comptée
                v = r.random(len(s)) / part
                ok = v < 1
                q = (w[s] < (v * w[s, -1])[:, None]).sum(1).clip(max=len(ici) - 1)
                np.add.at(M, (s[ok], ici[q[ok]]), 1)
    contre = buts[:, 1 - camp]
    blanc = plein * (contre == 0)
    arrets = r.poisson(np.clip(sv * (0.5 + 0.5 * np.array([le, ld])[camp] / 1.35), 0, 9) * mn)
    bps = (bf * mn + G * BPS_BUT[po] + 9 * A + 12 * blanc * (po <= 2)
           + r.normal(0, 6, (sims, n))) * present - 99 * ~present
    ordre, bonus = np.argsort(-bps, 1, kind="stable")[:, :3], np.zeros((sims, n))
    for k in range(3):
        bonus[np.arange(sims), ordre[:, k]] = 3 - k
    pts = (present * 1.0 + plein + G * np.array([0, 10, 6, 5, 4])[po] + 3 * A + blanc * np.array([0, 4, 4, 1, 0])[po]
           - (contre * np.minimum(mn, 1)).astype(int) // 2 * (po <= 2) * plein + arrets // 3 - ja * mn + bonus)
    return pts.mean(0)


def points_par_match(X, noms, notes, lieux, dossier, a_priori, p60, p1, gw):
    """Points attendus de chaque ligne de `variables`, tous matchs de la journée joués et additionnés."""
    z = lambda c: np.nan_to_num(X[:, noms.index(c)].astype(float))          # noqa: E731
    po, p1 = z("poste").astype(int), np.maximum(p1, p60)
    vus = z("matchs_vus") * z("minutes_0.94") / 90
    fond = (vus * z("bps90") + 6 * FOND_BPS[po]) / (vus + 6) - BPS_BUT[po] * notes[:, 0] - 9 * notes[:, 1] \\
        - 12 * z("sans_encaisser") * (po <= 2)
    arrets = np.where(po == 1, (z("matchs_vus") * z("arrets90") + 18) / (z("matchs_vus") + 6), 0)
    J = np.column_stack([0 * p60, po, p60, p1, np.clip(z("minutes_titulaire"), 60, 90), notes[:, 0], notes[:, 1],
                         arrets, np.clip(z("jaunes90"), 0.05, 0.35), np.clip(fond, 2, 22)])
    clubs, D, R, cotes, jours = dossier
    b, n, pos = ajuster_clubs(clubs, R, D @ a_priori), len(clubs), {c: k for k, c in enumerate(clubs)}
    out = np.zeros(len(X))
    for h, (premier, matchs) in enumerate(jours):
        r = np.random.default_rng([gw, h])
        ici = np.flatnonzero((lieux[:, 1] == h) & (p1 > 0.04))
        for d, e in matchs:
            x, y = cotes[d, e] if premier and (d, e) in cotes else (
                np.exp(b[-2] + b[-1] + b[pos[d]] + b[n + pos[e]]), np.exp(b[-2] + b[pos[e]] + b[n + pos[d]]))
            q = ici[(lieux[ici, 0] == d) | (lieux[ici, 0] == e)]
            j = J[q]
            j[:, 0] = lieux[q, 0] == e
            if 0 < j[:, 0].sum() < len(q):
                out[q] += simuler_match(x, y, j, r)
    return out


class Previsions:
'''

E = [
 ("class Previsions:\n", BLOC),
 ("        p60 = np.mean([m.predict(X) for m in self.p60], axis=0)\n",
  "        p60 = self.soixante = np.mean([m.predict(X) for m in self.p60], axis=0)\n"),
 ("        place = {g: k for k, g in enumerate(gws)}\n",
  '''        seul = points_par_match(X, noms, tout[:, len(noms):len(noms) + 2].astype(float), lieux, dossier,
                                self.reperes[0], self.morceaux.soixante, self.morceaux.entree, vue.gw)
        for k in (1, 2, 3, 4):           # même niveau moyen que le mélange : il classe, il ne favorise aucun poste
            du = X[:, noms.index("poste")] == k
            vus = du & (p > 2)
            if vus.sum() > 5:
                seul[du] = np.where(seul[du] > 0, seul[du] + p[vus].mean() - seul[vus].mean(), 0)
        p = (1 - POIDS_MATCH) * p + POIDS_MATCH * seul
        place = {g: k for k, g in enumerate(gws)}
'''),
]


def greffer(t, poids=0.33):
    for a, b in E:
        if t.count(a) != 1:
            raise SystemExit(f"morceau introuvable ou double ({t.count(a)}) :\n{a}")
        t = t.replace(a, b)
    return t.replace("POIDS_MATCH = 0.33 ", f"POIDS_MATCH = {poids} ")


if __name__ == "__main__":
    t = greffer(open(sys.argv[1], encoding="utf-8").read(), *map(float, sys.argv[3:4]))
    open(sys.argv[2], "w", encoding="utf-8").write(t)
