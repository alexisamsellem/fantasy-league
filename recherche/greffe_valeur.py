# -*- coding: utf-8 -*-
"""Greffe la valeur apprise d'un effectif : ce qu'il rapporte cinq à neuf journées plus tard, au-delà du plan.

    python3 recherche/greffe_valeur.py recherche/champion.py data/recherche/neuf-valeur.py

Les nombres viennent de `labo_neuf_outils/valeur.py` : régression sur des parties simulées, saison jouée retirée."""
import json
import sys
from pathlib import Path

TABLE = Path(__file__).with_name("labo_neuf_outils") / "valeur.json"

E = [
 ("ECART_PLAN = 2e-3 ", '''# Points de J+5 à J+9 que vaut, au bout du plan, un point de popularité (racine de la part des managers) et un joueur
# qui ne joue plus. Appris sur des parties simulées des cinq AUTRES saisons ; "" : les six, pour toute autre année.
VALEUR_EFFECTIF = @TABLE@
ECART_PLAN = 2e-3 '''),
 ('''        entree = np.array([self.previsions.entrees[vue.gw][i] for i in ids])
''', '''        entree = np.array([self.previsions.entrees[vue.gw][i] for i in ids])
        populaire, absent_long = VALEUR_EFFECTIF.get(vue.saison, VALEUR_EFFECTIF[""])
        managers = sum(vue.selection.values()) / 15 or 1.0
        reste = min(5, max(0, 38 - self.gws[-1])) / 5          # journées après le plan, sur cinq
        apres = reste * (populaire * np.sqrt(np.array([vue.selection[i] for i in ids]) / managers)
                         + absent_long * (E[:, -1] < 1))
'''),
 ("            S = variable(1e-7 * N - banc * e, ent=int(t == 0))\n",
  "            S = variable(1e-7 * N - banc * e - (apres * a if t == T - 1 else 0), ent=int(t == 0))\n"),
]


def greffer(t, table):
    for a, b in E:
        if t.count(a) != 1:
            raise SystemExit(f"morceau introuvable ou double ({t.count(a)}) :\n{a}")
        t = t.replace(a, b)
    return t.replace("@TABLE@", json.dumps(table).replace("], ", "],\n                   "))


if __name__ == "__main__":
    t = greffer(open(sys.argv[1], encoding="utf-8").read(), json.loads(TABLE.read_text()))
    open(sys.argv[2], "w", encoding="utf-8").write(t)
