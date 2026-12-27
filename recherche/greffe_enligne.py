# -*- coding: utf-8 -*-
"""Greffe l'apprentissage en cours de saison sur le champion 28 : chaque semaine, les erreurs déjà commises CETTE saison
corrigent les prévisions suivantes, par une régression freinée sur tous les signaux.

    python3 recherche/greffe_enligne.py recherche/champion.py data/recherche/neuf-enligne.py"""
import sys

BLOC = '''# ------------------------------------------------------------- la saison en cours corrige le modèle ----

FREIN = 6000.0                           # retient la correction vers zéro
BUT, SANS = np.array([0, 6, 6, 5, 4]), np.array([0, 4, 4, 1, 0])


class SaisonEnCours:
    """Garde chaque prévision faite ; dès que le match est joué, apprend de l'écart (points sans chance - prévu)."""

    def __init__(self, X):
        X = np.nan_to_num(X.astype(float))
        self.m, self.e = X.mean(0), X.std(0) + 1e-9
        n = X.shape[1] + 4
        self.A, self.b, self.attente, self.sans, self.vues = FREIN * np.eye(n), np.zeros(n), [], {}, set()

    def signes(self, X, poste):
        F = (np.nan_to_num(X.astype(float)) - self.m) / self.e
        return np.clip(np.column_stack([F] + [poste == k for k in (1, 2, 3, 4)]), -4, 4)

    def points_joues(self, vue, g):
        """{joueur: points par match, buts et passes comptés en xG et xA, match sans but en probabilité}."""
        encaisse, vrais = {}, g in journees_xg(vue)
        for m in vue.resultats:
            if m.gw == g:
                encaisse.setdefault(m.domicile, []).append(m.buts_ext == 0)
                encaisse.setdefault(m.exterieur, []).append(m.buts_dom == 0)
        out = {}
        for i, l in vue.passe[g].items():
            p, n = vue.poste[i], l["matchs"]
            xg, xa = (l["xg"], 1.25 * l["xa"]) if vrais else (0.55 * l["buts"] + 0.45 * l["menace"] / 110,
                                                             0.4 * l["passes"] + 0.6 * l["creation"] / 105)
            z = l["points"] + BUT[p] * (xg - l["buts"]) + 3 * (xa - l["passes"])
            if l["minutes"] >= 60 * n and (g, l["club"]) in self.sans and l["club"] in encaisse:
                z += SANS[p] * n * (self.sans[g, l["club"]] - np.mean(encaisse[l["club"]]))
            out[i] = z / n
        return out

    def corriger(self, vue, cles, X, poste, q, clubs):
        """La prévision par match, corrigée ; puis elle-même rangée pour plus tard."""
        for g in sorted(set(vue.passe) - self.vues):
            self.vues.add(g)
            fait, reste = self.points_joues(vue, g), []
            for ids, vise, F, prevu in self.attente:
                if vise != g:
                    reste.append((ids, vise, F, prevu))
                    continue
                k = np.array([i in fait and p > 1 for i, p in zip(ids, prevu)], bool)
                if k.any():
                    r = np.array([fait[i] for i, u in zip(ids, k) if u]) - prevu[k]
                    self.A += 0.2 * F[k].T @ F[k]        # cinq prévisions du même match : un cinquième chacune
                    self.b += 0.2 * F[k].T @ r
            self.attente = reste
        F, gw = self.signes(X, poste), np.array([g for _, g in cles])
        for g in np.unique(gw):
            k = gw == g
            self.attente.append(([i for (i, _), u in zip(cles, k) if u], g, F[k].copy(), q[k].copy()))
        self.sans.update({(vue.gw, c): v[4] for (c, h), v in clubs.items() if h == 0})
        return np.maximum(q + F @ np.linalg.solve(self.A, self.b) * np.clip(q - 0.5, 0, 1), 0)


class Previsions:
'''
E = [
 ("class Previsions:\n", BLOC),
 ("        self.deja, self.entrees = {}, {}\n", "        self.encours = SaisonEnCours(X)\n        self.deja, self.entrees = {}, {}\n"),
 ("        place = {g: k for k, g in enumerate(gws)}\n", '''        nb = X[:, noms.index("nb_matchs")]
        p = nb * self.encours.corriger(vue, cles, base, X[:, noms.index("poste")], p / nb,
                                       matchs_clubs(dossier, self.reperes[0]))
        place = {g: k for k, g in enumerate(gws)}
'''),
]


def greffer(t):
    for a, b in E:
        if t.count(a) != 1:
            raise SystemExit(f"morceau introuvable ou double ({t.count(a)}) :\n{a}")
        t = t.replace(a, b)
    return t


if __name__ == "__main__":
    open(sys.argv[2], "w", encoding="utf-8").write(greffer(open(sys.argv[1], encoding="utf-8").read()))
