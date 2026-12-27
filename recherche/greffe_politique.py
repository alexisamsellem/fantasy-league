# -*- coding: utf-8 -*-
"""Greffe sur le champion 28 : garde les prévisions modèle par modèle, puis un étage de réglages `TH`
entre la prévision et le plan (poids des modèles, penchants, prix d'un transfert...).

    python3 recherche/greffe_politique.py recherche/champion.py data/recherche/neuf-politique.py

Avec `TH` d'origine, l'essai redonne le champion."""
import json
import sys

E = [
 ("RELAIS_BRASSARD = 4.0               # points du vice-capitaine quand le capitaine ne joue pas\n", '''RELAIS_BRASSARD = 4.0               # points du vice-capitaine quand le capitaine ne joue pas
# Politique : tout ce qui sépare la prévision du plan. Valeurs neutres : le champion.
TH = dict(futur=0.85, banc=0.08, seuil=1.0, finale=1.0, payant=4.0, relais=2.0, brassard=4.0, capitaine=1.0,
          reseaux=0.5, lineaire=0.125, prix=0.0, foule=0.0, etire=0.0, sur=0.0, defense=0.0, attaque=0.0, loin=0.0, elan=0.0)
# Bornes du tirage au hasard, hors juge.
# Premier tirage, 17 réglages : futur 0,72 à 0,98 ; banc 0 à 0,18 ; seuil et finale 0 à 2,2 ; payant 2,5 à 6,5 ;
# relais 0 à 4,5 ; brassard 0 à 9 ; capitaine 0,7 à 1,3 ; reseaux 0,2 à 0,8 ; lineaire 0 à 0,35 ; prix ±0,2 ;
# foule ±0,6 ; etire -0,2 à 0,3 ; sur ±0,4 ; defense et attaque ±0,1 ; loin ±0,5. Second tirage, là où il montrait un gain :
BORNES = dict(seuil=(0.4, 2.4), finale=(0.4, 2.8), relais=(0.0, 3.0), reseaux=(0.2, 0.7), foule=(-0.2, 1.6),
              etire=(-0.1, 0.4), loin=(-0.2, 1.4), elan=(-1.0, 1.5))
'''),
 ("        self.deja, self.entrees = {}, {}\n", "        self.deja, self.entrees, self.parts = {}, {}, {}\n"),
 ('''        ancien = np.average([self.morceaux.predict(base), *(f.predict(base) * present for f in self.directs)],
                            axis=0, weights=POIDS_MODELES)
''', '''        trois = [self.morceaux.predict(base), *(f.predict(base) * present for f in self.directs)]
        ancien = np.average(trois, axis=0, weights=POIDS_MODELES)
'''),
 ('''        p = np.average([ancien, signes, self.neurones.predict(tout) * present], axis=0,
                       weights=POIDS_FAMILLES) * X[:, noms.index("nb_matchs")]
        place = {g: k for k, g in enumerate(gws)}
''', '''        nets = self.neurones.predict(tout) * present
        p = np.average([ancien, signes, nets], axis=0, weights=POIDS_FAMILLES) * X[:, noms.index("nb_matchs")]
        place = {g: k for k, g in enumerate(gws)}
        # Chaque modèle à part : [modèle, joueur, journée].
        rang_de, E = {i: k for k, i in enumerate(vue.joueurs)}, np.zeros((5, len(vue.joueurs), len(gws)))
        ou = np.array([(rang_de[i], place[g]) for i, g in cles])
        E[:, ou[:, 0], ou[:, 1]] = np.array([*trois, signes, nets]) * X[:, noms.index("nb_matchs")]
        self.parts[vue.gw] = (list(vue.joueurs), E)
'''),
 ('''        ep = {i: np.asarray(ep.get(i, np.zeros(len(gws))), float) for i in vue.joueurs}
''', '''        if vue.gw in self.previsions.parts:
            ep = self.pencher(vue, gws)
        ep = {i: np.asarray(ep.get(i, np.zeros(len(gws))), float) for i in vue.joueurs}
'''),
 ('''    @staticmethod
    def candidats(vue, ep, etat):
''', '''    def pencher(self, vue, gws):
        """Mélange des modèles, puis les penchants de la politique."""
        ids, E = self.previsions.parts[vue.gw]
        w = np.array([2, 1, 3, 6, 12]) / 24
        libre = np.array([True, True, False, True, False])
        w[2], w[4] = TH["lineaire"], TH["reseaux"]
        w[libre] *= (1 - w[2] - w[4]) / w[libre].sum()
        e = np.maximum(np.tensordot(w, E, 1), 0)
        n = np.array([[vue.nombre_matchs(i, g) for g in gws] for i in ids]) if TH["etire"] else None
        poste = np.array([vue.poste[i] for i in ids])
        cher = np.log(np.array([vue.prix[i] for i in ids]) / PRIX_MOYEN[poste])
        sel = np.array([vue.selection[i] for i in ids], float)
        part = np.sqrt(sel / (sel.sum() / 15 or 1.0))
        joue = np.array([self.previsions.entrees[vue.gw][i] for i in ids])
        f = 1 + TH["prix"] * cher + TH["defense"] * (poste <= 2) + TH["attaque"] * (poste == 4)
        if TH["etire"]:
            m = e / np.maximum(n, 1)
            e = e * np.clip(np.maximum(m, 0.1) / 4, 0.3, 3) ** TH["etire"]
        jour = 1 + TH["loin"] * part[:, None] * (np.arange(len(gws)) > 0)
        e = e * f[:, None] * jour * (1 + TH["sur"] * (joue - 0.9)) + TH["foule"] * (part[:, None] - 0.3) * (e > 1)
        if TH["elan"]:                  # achats nets de la semaine : racine signée
            a = np.array([vue.achats.get(i, 0) - vue.ventes.get(i, 0) for i in ids], float)
            a /= max(1.0, float(sum(vue.achats.values())))
            e = e + TH["elan"] * (np.sign(a) * np.sqrt(np.abs(a)))[:, None] * (np.arange(len(gws)) > 0) * (e > 1)
        return dict(zip(ids, e))

    @staticmethod
    def candidats(vue, ep, etat):
'''),
 ("            a = ACTUALISATION ** t\n", "            a = TH[\"futur\"] ** t\n"),
 ("            banc = 1.0 if prevu == \"bboost\" else POIDS_BANC\n            # À effectif", "            banc = 1.0 if prevu == \"bboost\" else TH[\"banc\"]\n            # À effectif"),
 ("RELAIS * absent * (prevu", "TH[\"relais\"] * absent * (prevu"),
 ("C = variable(-(e + RELAIS_BRASSARD * absent)", "C = variable(-(TH[\"capitaine\"] * e + TH[\"brassard\"] * absent)"),
 ("payants = variable([regles.COUT_TRANSFERT * a]", "payants = variable([TH[\"payant\"] * a]"),
 ("gratuits = variable([SEUIL * a]", "gratuits = variable([TH[\"seuil\"] * a]"),
 ("suivant = variable([-VALEUR_FINALE * a], maxi", "suivant = variable([-TH[\"finale\"] * a], maxi"),
 ("suivant = variable([-VALEUR_FINALE * a if fin", "suivant = variable([-TH[\"finale\"] * a if fin"),
]


def greffer(t):
    for a, b in E:
        if t.count(a) != 1:
            raise SystemExit(f"morceau introuvable ou double ({t.count(a)}) :\n{a}")
        t = t.replace(a, b)
    return t


def politiques(t, table):
    """Une politique par saison jouée, apprise sur les cinq autres ; "" : apprise sur les six, pour toute autre année."""
    a = "# Bornes du tirage"
    b = "    def commencer(self, saison):\n"
    assert t.count(a) == t.count(b) == 1
    lignes = ",\n".join(f"    {s!r}: {p}" for s, p in table.items())
    t = t.replace(a, f"# Apprises par recherche/labo_neuf_outils/politique_choisir.py, saison jouée retirée.\nPOLITIQUES = {{\n{lignes}}}\n{a}")
    return t.replace(b, b + "        TH.update(POLITIQUES.get(saison.nom, POLITIQUES[\"\"]))\n")


if __name__ == "__main__":
    t = greffer(open(sys.argv[1], encoding="utf-8").read())
    if len(sys.argv) > 3:                                    # politique.json de politique_choisir.py
        t = politiques(t, json.loads(open(sys.argv[3], encoding="utf-8").read()))
    open(sys.argv[2], "w", encoding="utf-8").write(t)
