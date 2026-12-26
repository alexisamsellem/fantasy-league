# -*- coding: utf-8 -*-
"""Greffe les vingt signaux de titulaire (labo_titulaire.py) sur les réseaux d'un essai de base 17.

    python3 recherche/greffe_titulaire.py recherche/champion.py data/recherche/mon-essai.py

Avant ou après greffe_defense.py. Si un morceau est introuvable, rien n'est écrit."""

import re
import sys
from pathlib import Path


class Fichier:
    def __init__(s, src):
        s.t = Path(src).read_text(encoding="utf-8")

    def r(s, a, b):
        if s.t.count(a) != 1:
            raise SystemExit(f"À greffer à la main, trouvé {s.t.count(a)} fois :\n{a}")
        s.t = s.t.replace(a, b)


def titulaire(f):
    src=Path(__file__).with_name("labo_titulaire.py").read_text(encoding="utf-8")
    noms=re.search(r"NOMS = \(.*?\)\n",src,re.S)[0].replace("NOMS","NOMS_TITULAIRE")
    corps=src[src.index("def titulaire("):].replace("[F[c] for c in NOMS]","[F[c] for c in NOMS_TITULAIRE]").rstrip()
    corps=corps.replace('def titulaire(vue, sans_releve=False):\n','def titulaire(vue, sans_releve=False):\n    """Une ligne par joueur : son vrai statut (matchs commencés quand il était disponible), sa place\n    face aux concurrents valides de son poste, son retour de blessure daté, le rythme du calendrier."""\n')
    f.r("import warnings\n","import re\nimport warnings\n")
    f.r("def talent(X, noms, par_match):",noms+"\n\n"+corps+"\n\n\ndef talent(X, noms, par_match):")
    f.r("    Xs, Ss, zeros, ys, zs, soixante, joue, dossiers, lieux = [], [], [], [], [], [], [], [], []\n","    Xs, Ss, Fs, zeros, ys, zs, soixante, joue, dossiers, lieux = [], [], [], [], [], [], [], [], [], []\n")
    f.r("        lieux.append(ou[garde])\n","""        rang_joueur = {i: r for r, i in enumerate(vue.joueurs)}
        Fs.append(titulaire(vue, gw % 5 == 3)[[rang_joueur[cles[r][0]] for r in garde]].astype(np.float32))
        lieux.append(ou[garde])
""")
    f.r("    return (Xs, Ss, noms,","    return (Xs, Ss, np.concatenate(Fs), noms,")
    f.r('    """(X, points, points sans chance, a joué 60 min, a joué) : la saison, clubs compris."""\n    Xs, Ss, noms,','    """(X, statut, points, points sans chance, a joué 60 min, a joué) : la saison, clubs compris."""\n    Xs, Ss, F, noms,')
    f.r("foule(X, noms)]).astype(np.float32),\n            y, z,","foule(X, noms)]).astype(np.float32),\n            F, y, z,")
    f.r("        X, y, z, soixante, joue = (np","        X, F, y, z, soixante, joue = (np")
    f.r("self.neurones = Neurones(X, y, z)","self.neurones = Neurones(np.column_stack([X, F]), y, z)")
    f.r("        present = X[:, noms.index(\"presence\")]\n","""        rang_joueur = {i: r for r, i in enumerate(vue.joueurs)}
        statut = titulaire(vue)[[rang_joueur[i] for i, _ in cles]].astype(np.float32)
        present = X[:, noms.index("presence")]
""")
    f.r("self.neurones.predict(tout)","self.neurones.predict(np.column_stack([tout, statut]))")
    return f


if __name__ == "__main__":
    entree, sortie = sys.argv[1:]
    with open(sortie, "x", encoding="utf-8") as f:
        f.write(titulaire(Fichier(entree)).t)
