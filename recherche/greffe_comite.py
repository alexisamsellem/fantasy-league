# -*- coding: utf-8 -*-
"""Greffe un comité sur le champion 28 (ou un descendant) : chaque modèle fait SON plan complet, seul ; un joueur
gagne `VOIX` points s'il est dans l'effectif de tous, et moins à proportion. Le plan du mélange tranche.

    python3 recherche/greffe_comite.py recherche/champion.py data/recherche/neuf-comite.py"""
import sys

sys.path.insert(0, ".")
from recherche.greffe_politique import E as P                                  # noqa: E402

E = [P[1], P[2], P[3],
 ("RELAIS_BRASSARD = 4.0               # points du vice-capitaine quand le capitaine ne joue pas\n",
  "RELAIS_BRASSARD = 4.0               # points du vice-capitaine quand le capitaine ne joue pas\n"
  "VOIX = 2.0                          # points d'un joueur que tous les modèles, chacun seul, voudraient avoir\n"),
 ("        ids = self.utiles(vue, etat, ep)\n        # D'abord tout en fractions",
  '''        self.voix, voix = {}, {}
        if vue.gw in self.previsions.parts and VOIX:
            qui, E = self.previsions.parts[vue.gw]
            r = np.random.default_rng([self.variation, vue.gw, 1])
            for seul in E:                       # les cinq modèles votent, un plan chacun
                if self.variation:
                    seul = seul * (1 + 0.05 * r.standard_normal(seul.shape))
                sien = dict(zip(qui, seul))
                noms = self.utiles(vue, etat, sien)
                r1, S1 = self.resoudre(vue, etat, sien, joker, noms, False)
                for i, x in zip(noms, r1.x[S1[0]]):
                    voix[i] = voix.get(i, 0.0) + x / len(E)
        self.voix = voix
        ids = sorted(set(self.utiles(vue, etat, ep)) | {i for i, x in voix.items() if x > 0.3})
        # D'abord tout en fractions'''),
 ("            S = variable(1e-7 * N - banc * e, ent=int(t == 0))\n",
  "            voix = VOIX * np.array([self.voix.get(i, 0.0) for i in ids]) if t == 0 else 0.0\n"
  "            S = variable(1e-7 * N - banc * e - voix, ent=int(t == 0))\n"),
]


def greffer(t):
    for a, b in E:
        if t.count(a) != 1:
            raise SystemExit(f"morceau introuvable ou double ({t.count(a)}) :\n{a}")
        t = t.replace(a, b)
    return t


if __name__ == "__main__":
    open(sys.argv[2], "w", encoding="utf-8").write(greffer(open(sys.argv[1], encoding="utf-8").read()))
