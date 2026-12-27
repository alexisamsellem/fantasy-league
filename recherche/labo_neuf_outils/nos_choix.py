"""Nos propres titulaires, parties du champion : où marquent-ils moins ou plus que prévu ? (réel - prévu, par titulaire)"""
import pickle, sys
sys.path[:0] = ['/home/user/fantasy-league']
from recherche import labo_neuf as N, labo_decisions as L, guichet
import numpy as np
D = {}
c = max(N.D.glob("parties-champion28*.pkl"), key=lambda f: f.stat().st_size)
c = pickle.load(open(c, "rb"))
for (s, w), ps in c.items():
    sa, P = L.Memo(L.saison(s, w)), {g: (ids, L.moyenne(E)[:, 0]) for g, (ids, _, E, _) in L.lire_previsions(s, w).items()}
    for p in ps:
        depuis = {}
        for g, (eq, cap, jo) in zip(sa.gws, p["equipes"]):
            v = sa.vue(g)
            e = dict(zip(*P[g]))
            for i in list(depuis):
                if i not in eq:
                    del depuis[i]
            tot = sum(v.selection.values()) / 15
            avant = v.passe.get(g - 1, {})
            for i in eq:
                depuis.setdefault(i, g)
            for r, i in enumerate(eq[:11]):
                l = sa.lignes[g].get(i) or dict(points=0, minutes=0)
                dernier = avant.get(i, {}).get("points", 0)
                D.setdefault(s, []).append((l["points"] - e[i], e[i], v.poste[i], v.prix[i], v.selection[i] / tot, g - depuis[i], g, i == cap, dernier, v.nombre_matchs(i, g),
                                            (v.achats.get(i, 0) - v.ventes.get(i, 0)) / max(1, v.selection[i]), l["minutes"] == 0))
D = {s: np.array(x, float) for s, x in D.items()}


def voir(nom, f, noms):
    print("==", nom)
    for k, n in enumerate(noms):
        o = [x[f(x) == k, 0].mean() if (f(x) == k).sum() > 30 else np.nan for x in D.values()]
        part = np.mean([(f(x) == k).mean() for x in D.values()])
        print(f"  {n:16s} {part:5.0%} {np.round(o, 2)} moy {np.nanmean(o):+.2f} ± {np.nanstd(o, ddof=1) / 6 ** .5:.2f}")


b = lambda c, l: (lambda x: np.digitize(x[:, c], l))                                                  # noqa: E731
voir("tous", lambda x: 0 * x[:, 0], ["titulaires"])
voir("poste", lambda x: x[:, 2] - 1, ["gardien", "défenseur", "milieu", "attaquant"])
voir("prix", b(3, [50, 60, 75, 95, 115]), ["<5", "5-6", "6-7,5", "7,5-9,5", "9,5-11,5", "11,5+"])
voir("part des managers", b(4, [.02, .05, .1, .2, .35]), ["<2 %", "2-5", "5-10", "10-20", "20-35", "35+"])
voir("gardé depuis", b(5, [1, 2, 4, 8, 14]), ["acheté ce jour", "1 journée", "2-3", "4-7", "8-13", "14+"])
voir("moment", b(6, [2, 7, 14, 20, 27, 34]), ["J1", "J2-6", "J7-13", "J14-19", "J20-26", "J27-33", "J34+"])
voir("prévu", b(1, [3, 4, 5, 6, 8]), ["<3", "3-4", "4-5", "5-6", "6-8", "8+"])
voir("capitaine", lambda x: x[:, 7], ["non", "oui"])
voir("points la veille", b(8, [1, 3, 6, 10]), ["0-", "1-2", "3-5", "6-9", "10+"])
voir("matchs", lambda x: x[:, 9], ["0", "1", "2"])
voir("achats nets / possédé", b(10, [-.1, -.02, .02, .1, .3]), ["<-10 %", "-10 à -2", "±2", "2-10", "10-30", ">30 %"])
