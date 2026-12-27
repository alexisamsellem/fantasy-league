# -*- coding: utf-8 -*-
"""Greffe sur un essai de quoi jouer l'examen sans les données qui manquent avant 2020.

    python3 recherche/greffe_absences.py SOURCE SORTIE

Avant 2020-21, FPL ne donnait ni xG, ni xA, ni titularisations, ni ordre des tireurs, et l'archive
n'a de blessés datés qu'en 2018-20. Les modèles appris avec ces chiffres remplacent alors chaque
trou par une moyenne, ce qui rabaisse les bons joueurs. Remède : apprendre comme on va jouer. Pour
une saison antérieure à 2020-21, ces chiffres sont aussi cachés dans les saisons d'entraînement, et
les blessés avec eux si la saison jouée n'en a aucun relevé. Rien n'est estimé ni inventé.

Pour toute saison à partir de 2020-21, prévisions et décisions sont celles de SOURCE, y compris
2020-21 et 2021-22, où le xG manquait déjà.

Marche tant que l'essai garde les prévisions du champion 28. Sinon, le morceau introuvable
s'affiche et rien n'est écrit. Choix et mesures : rapports/preparation-examen.md, section 6."""

import sys
from pathlib import Path

# (ce qu'on cherche, ce qu'on met)
MORCEAUX = [
    ('''# --- les clubs ---
''', '''# Avant cette saison, FPL ne donnait ni xG, ni xA, ni titularisations, ni ordre des tireurs.
ABSENTES_AVANT = "2020-21"


# --- les clubs ---
'''),
    ('''def variables(vue, gws, sans_releve=False):
''', '''def variables(vue, gws, sans_releve=False, cacher=False):
'''),
    ('''    `sans_releve` : comme si l'état des joueurs manquait."""
''', '''    `sans_releve` : comme si l'état des joueurs manquait.
    `cacher` : comme si xG, xA, titularisations et tireurs manquaient."""
'''),
    ('''    avec_xg = journees_xg(vue)
''', '''    avec_xg = set() if cacher else journees_xg(vue)
'''),
    ('''        c["penalty"] = np.array([float(f["penalties_order"]) if f.get("penalties_order") else 9.0 for f in fiche])
''', '''        c["penalty"] = rien if cacher else np.array(
            [float(f["penalties_order"]) if f.get("penalties_order") else 9.0 for f in fiche])
'''),
    ('''def signaux(vue, gws, sans_releve=False):
''', '''def signaux(vue, gws, sans_releve=False, cacher=False):
'''),
    ('''    # Points laissés à chaque poste, ramenés vers la moyenne.
''', '''    if cacher:
        F[:, :2] = np.nan                # l'ordre des tireurs de corners et de coups francs
    # Points laissés à chaque poste, ramenés vers la moyenne.
'''),
    ('''def exemples(nom_saison):
''', '''def exemples(nom_saison, sans_releve=False, cacher=False):
'''),
    ('''variables(vue, gws, sans_releve=gw % 5 == 3)
''', '''variables(vue, gws, sans_releve or gw % 5 == 3, cacher)
'''),
    ('''signaux(vue, gws, sans_releve=gw % 5 == 3)''', '''signaux(vue, gws, sans_releve or gw % 5 == 3, cacher)'''),
    ('''        self.reperes = reperes(noms)
''', '''        self.reperes = reperes(noms)
        # Apprendre comme on va jouer : ce qui manque à la saison jouée est caché partout.
        self.cacher = saison.nom < ABSENTES_AVANT
        manque = (saison.nom not in dates.SAISONS, True) if self.cacher else ()
'''),
    ('''guichet.par_saison(exemples, noms)''', '''guichet.par_saison(exemples, noms, *manque)'''),
    ('''        cles, X, noms, lieux, dossier = variables(vue, gws)
''', '''        cles, X, noms, lieux, dossier = variables(vue, gws, cacher=self.cacher)
'''),
    ('''signaux(vue, gws), foule''', '''signaux(vue, gws, cacher=self.cacher), foule'''),
]


def greffer(source):
    for avant, apres in MORCEAUX:
        if source.count(avant) != 1:
            raise ValueError(f"trouvé {source.count(avant)} fois au lieu d'une :\n{avant}")
        source = source.replace(avant, apres)
    return source


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        texte = greffer(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"Rien d'écrit. Morceau {e}")
    Path(sys.argv[2]).write_text(texte, encoding="utf-8")
    print(f"{sys.argv[2]} écrit.")


if __name__ == "__main__":
    main()
