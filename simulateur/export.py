# -*- coding: utf-8 -*-
"""Le modèle retenu, réduit à des tableaux de nombres.

Le conseiller n'a ainsi besoin ni de scikit-learn, ni des archives, ni de
réentraîner quoi que ce soit chaque semaine. Pour le régénérer :

    python3 -m simulateur.export"""

from pathlib import Path

import numpy as np

FICHIER = Path(__file__).with_name("modele-fige.npz")


def ecrire(lineaire, arbres, saisons, fichier=FICHIER):
    from .modele import NOMS
    imputer, echelle, ridge = (e for _, e in lineaire["estimateur"].steps)
    f = arbres["estimateur"]
    noeuds = [p[0].nodes for p in f._predictors]
    tailles = [len(n) for n in noeuds]
    n = np.concatenate(noeuds)
    np.savez_compressed(
        fichier, noms=np.array(NOMS), saisons=np.array(saisons),
        lin_colonnes=lineaire["colonnes"], lin_defaut=imputer.statistics_,
        lin_moyenne=echelle.mean_, lin_echelle=echelle.scale_,
        lin_poids=ridge.coef_, lin_base=ridge.intercept_,
        arb_colonnes=arbres["colonnes"], arb_base=np.ravel(f._baseline_prediction)[0],
        arb_debuts=np.cumsum([0] + tailles[:-1]), arb_variable=n["feature_idx"].astype(np.int16),
        arb_seuil=n["num_threshold"], arb_vide_a_gauche=n["missing_go_to_left"].astype(bool),
        arb_gauche=n["left"].astype(np.int32), arb_droite=n["right"].astype(np.int32),
        arb_feuille=n["is_leaf"].astype(bool), arb_valeur=n["value"])


class ModeleFige:
    nom = "melange"

    def __init__(self, z):
        self.z = {k: z[k] for k in z.files}
        self.noms = self.z["noms"].tolist()
        self.saisons = self.z["saisons"].tolist()

    def _lineaire(self, X):
        z = self.z
        x = X[:, z["lin_colonnes"]].astype(float)
        x = np.where(np.isnan(x), z["lin_defaut"], x)
        return (x - z["lin_moyenne"]) / z["lin_echelle"] @ z["lin_poids"] + z["lin_base"]

    def _arbres(self, X):
        z = self.z
        x = X[:, z["arb_colonnes"]].astype(float)
        lignes = np.arange(len(x))
        total = np.full(len(x), float(z["arb_base"]))
        for debut in z["arb_debuts"]:
            k = np.full(len(x), debut)
            while True:
                actif = ~z["arb_feuille"][k]
                if not actif.any():
                    break
                v = x[lignes, z["arb_variable"][k]]
                gauche = np.where(np.isnan(v), z["arb_vide_a_gauche"][k], v <= z["arb_seuil"][k])
                k = np.where(actif, debut + np.where(gauche, z["arb_gauche"][k],
                                                     z["arb_droite"][k]), k)
            total += z["arb_valeur"][k]
        return total

    def predire(self, X):
        return (self._lineaire(X) + self._arbres(X)) / 2

    def __call__(self, vue, gws):
        from .modele import variables
        cles, X = variables(vue, gws)
        out = {i: np.zeros(len(gws)) for i in vue.joueurs}
        if cles:
            rang = {g: k for k, g in enumerate(gws)}
            for (i, g), p in zip(cles, self.predire(X)):
                out[i][rang[g]] = p * vue.nombre_matchs(i, g)
        return out


def charger(fichier=FICHIER):
    with np.load(fichier, allow_pickle=False) as z:
        return ModeleFige(z)


def main():
    """Le modèle exact de l'examen final : 2020-21 à 2024-25."""
    from . import donnees
    from .modele import Modele
    m = {g: Modele(g, genre=g).preparer(donnees.EXAMEN) for g in ("lineaire", "arbres")}
    ecrire(m["lineaire"], m["arbres"], list(donnees.SAISONS))
    print(f"{FICHIER} : {FICHIER.stat().st_size / 1024:.0f} ko")


if __name__ == "__main__":
    main()
