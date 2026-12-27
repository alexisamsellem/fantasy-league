# -*- coding: utf-8 -*-
"""Greffe trois faits que les modèles ne lisent pas, trouvés en balayant leurs erreurs (labo_neuf_outils/oublis.py) :

  1. les buts des absents : quand un attaquant manque, ses coéquipiers héritent de sa part ;
  2. la suspension qui vient : 5 jaunes avant le 20e match du club, 10 avant le 33e ;
  3. le retour : un joueur absent trois matchs ou plus remonte après la première semaine.

    python3 recherche/greffe_oublis.py recherche/champion.py data/recherche/neuf-oublis.py"""
import json
import sys
from pathlib import Path

TABLE = Path(__file__).with_name("labo_neuf_outils") / "oublis.json"
BLOC = '''# ------------------------------------------------------------- ce que les modèles ne lisent pas ----

# Poids des trois faits, mesurés sur les erreurs du mélange dans les cinq AUTRES saisons ; "" : les six.
POIDS_OUBLIS = @TABLE@


def chance_suspendu(jaunes, joues, u, h):
    """Chance de purger h journées plus tard : 5 jaunes avant le 20e match du club (1 match), 10 avant le 33e (2)."""
    t = 0.0
    for seuil, limite, duree in ((5, 19, 1), (10, 32, 2)):
        k = seuil - jaunes
        for d in range(duree if k >= 1 else 0):
            n = h - d                               # le carton de trop tombe au n-ième match à venir
            if n >= k and joues + n <= limite:
                t += comb(n - 1, k - 1) * u ** k * (1 - u) ** (n - k)
    return t


def oublis(vue, X, noms, cles, attaque, p, p60, gws):
    """[buts des absents, suspension, retour] : une ligne par ligne de `variables`, en points."""
    f = lambda c: np.nan_to_num(X[:, noms.index(c)].astype(float))          # noqa: E731
    pres = X[:, noms.index("presence")].astype(float)
    pres = np.where(np.isnan(pres), 1.0, pres)
    absent = np.where(f("part_xg") > 0, f("part_xg"), f("part_menace")) * (1 - pres) * np.clip(f("minutes_0.8") / 60, 0, 1)
    club = np.array([vue.club[i] * 100 + g for i, g in cles])
    _, k = np.unique(club, return_inverse=True)
    absent = np.clip(np.bincount(k, absent)[k] - absent, 0, 0.6)
    herite = attaque * np.clip(f("minutes_0.8") / 75, 0, 1) * absent / (1 - absent)
    jaunes, pleins, joues = {}, {}, dict.fromkeys(vue.clubs, 0)
    for j in vue.passe.values():
        for i, l in j.items():
            jaunes[i] = jaunes.get(i, 0) + l["jaunes"]
            pleins[i] = pleins.get(i, 0) + l["minutes"] / 90
    for m in vue.resultats:
        joues[m.domicile] += 1
        joues[m.exterieur] += 1
    puni = np.zeros(len(cles))
    for r, (i, g) in enumerate(cles):
        if g > vue.gw and 1 <= jaunes.get(i, 0) <= 9:
            u = min(0.4, 0.95 * p60[r] * (jaunes[i] + 1.2) / (pleins[i] + 8))
            puni[r] = chance_suspendu(jaunes[i], joues[vue.club[i]], u, g - vue.gw)
    retour = (f("absence") >= 3) & (pres > 0.5) & (f("horizon") > 0)
    return np.column_stack([herite, -puni * p, retour * p])


class Previsions:
'''
E = [
 ("class Previsions:\n", BLOC),
 ("import warnings\n", "import warnings\nfrom math import comb\n"),
 ("        p60 = np.mean([m.predict(X) for m in self.p60], axis=0)\n",
  "        p60 = self.soixante = np.mean([m.predict(X) for m in self.p60], axis=0)\n"),
 ("        place = {g: k for k, g in enumerate(gws)}\n", '''        nb = X[:, noms.index("nb_matchs")]
        q = p / nb
        faits = oublis(vue, X, noms, cles, tout[:, len(noms) + 3].astype(float), q, self.morceaux.soixante, gws)
        p = nb * np.maximum(q + faits @ POIDS_OUBLIS.get(vue.saison, POIDS_OUBLIS[""]) * np.clip(q - 0.5, 0, 1), 0)
        place = {g: k for k, g in enumerate(gws)}
'''),
]


def greffer(t, table):
    for a, b in E:
        if "self.soixante" in b and "self.soixante = " in t:         # déjà posé par greffe_match
            continue
        if t.count(a) != 1:
            raise SystemExit(f"morceau introuvable ou double ({t.count(a)}) :\n{a}")
        t = t.replace(a, b)
    return t.replace("@TABLE@", json.dumps(table).replace("], ", "],\n                "))


if __name__ == "__main__":
    t = greffer(open(sys.argv[1], encoding="utf-8").read(), json.loads(TABLE.read_text()))
    open(sys.argv[2], "w", encoding="utf-8").write(t)
