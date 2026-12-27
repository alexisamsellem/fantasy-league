# -*- coding: utf-8 -*-
"""Les variantes comparées avant l'examen pour se passer des données absentes. NON RETENUES, sauf
« cacher », livrée à part et sans code mort dans `greffe_absences.py`. Gardé pour refaire le tableau de
`rapports/preparation-examen.md`, section 6, et l'essai 36.

    python3 recherche/greffe_xg_estime.py recherche/champion.py data/recherche/essai.py
        [--variante cacher|estimer|les-deux] [--partout]

Avant 2020-21, FPL ne donnait ni xG, ni xA, ni titularisations, ni ordre des tireurs, et l'archive
n'a de blessés datés qu'en 2018-20. Deux remèdes :

  cacher    apprendre comme on va jouer : ces données sont aussi cachées dans les saisons
            d'entraînement (et les blessés, si la saison jouée n'en a aucun relevé) ;
  estimer   xG et xA ESTIMÉS à partir de `threat`, des buts, de `creativity` et des passes, et
            titularisation ESTIMÉE d'après les minutes. La relation est apprise par poste sur les
            saisons où FPL publie ces chiffres, jamais sur la saison jouée. Ce sont des estimations.

La greffe ne s'active que pour une saison antérieure à 2020-21. Pour toute autre, prévisions et
décisions sont celles de SOURCE. `--partout` : estimer aussi là où xG manque en 2020-23, à
l'entraînement et en jeu, quelle que soit la saison ; c'est l'essai jugé, pas l'adaptation.

Marche tant que l'essai garde les prévisions du champion 28. Sinon, le morceau introuvable
s'affiche et rien n'est écrit."""

import argparse
import sys
from pathlib import Path

VARIANTES = {"cacher": (False, True), "estimer": (True, False), "les-deux": (True, True)}

OUTILS = '''# --- quand une donnée manque ---

ESTIMER, CACHER, PARTOUT = {estimer}, {cacher}, {partout}
ABSENTES_AVANT = "2020-21"               # avant : ni xG, ni xA, ni titularisations, ni tireurs
XG_ENTIER_DEPUIS = "2023-24"             # 2020-22 n'a pas de xG, 2022-23 seulement à partir de J17


def relation(nom_saison):
    """De quoi relier threat et buts au xG, creativity et passes au xA, par poste, et les minutes à
    la titularisation. Seulement les journées où FPL publie ces chiffres."""
    s = guichet.charger(nom_saison)
    A, b, debut = np.zeros((2, 5, 2, 2)), np.zeros((2, 5, 2)), np.zeros((2, 91))
    for g, jour in s.lignes.items():
        if not (any(l["a_xg"] for l in jour.values()) and sum(l["xg"] for l in jour.values()) > 0
                and sum(l["menace"] for l in jour.values()) > 0):
            continue
        for i, l in jour.items():
            if not l["minutes"]:
                continue
            for k, (x, y) in enumerate((((l["menace"], l["buts"]), l["xg"]), ((l["creation"], l["passes"]), l["xa"]))):
                x = np.array(x, float)
                A[k, s.postes[i]] += np.outer(x, x)
                b[k, s.postes[i]] += x * y
            if l["matchs"] == 1:
                debut[int(l["titulaire"] > 0), min(l["minutes"], 90)] += 1
    return A, b, debut


def apprendre_relation(noms):
    """[coefficients xG par poste, coefficients xA par poste, minutes d'un titulaire] : des listes,
    pour servir de clé au cache."""
    A, b, debut = (np.sum(z, 0) for z in zip(*guichet.par_saison(relation, noms)))
    coef = np.linalg.solve(A + 1e-3 * np.eye(2), b[..., None])[..., 0]
    justes = [debut[0, :m].sum() + debut[1, m:].sum() for m in range(30, 61)]
    return [*np.round(coef, 6).tolist(), 30 + int(np.argmax(justes))]


def estimation(l, poste, R):
    """(xG, xA, titularisations) ESTIMÉS d'une ligne : FPL ne les a pas publiés."""
    return (R[0][poste][0] * l["menace"] + R[0][poste][1] * l["buts"],
            R[1][poste][0] * l["creation"] + R[1][poste][1] * l["passes"],
            min(l["matchs"], int((l["minutes"] + 90 - R[2]) // 90)))


def estimables(lignes, avec_xg):
    """Journées sans vrai xG, mais avec de quoi l'estimer."""
    return {{g for g, j in lignes.items() if g not in avec_xg and sum(l["menace"] for l in j.values()) > 0}}


# --- les clubs ---
'''

# (ce qu'on cherche, ce qu'on met)
MORCEAUX = [
    ('''# --- les clubs ---
''', OUTILS),
    # la force des clubs
    ('''def observations(vue, avec_xg):
''', '''def observations(vue, avec_xg, R=None):
'''),
    ('''    R = []
    for g, ms in par_gw.items():
''', '''    out, estimees = [], estimables(vue.passe, avec_xg) if R else ()
    for g, ms in par_gw.items():
'''),
    ('''                xg[l["club"]] = xg.get(l["club"], 0) + l["xg"]
''', '''                xg[l["club"]] = xg.get(l["club"], 0) + l["xg"]
        elif g in estimees:
            for i, l in vue.passe[g].items():
                xg[l["club"]] = xg.get(l["club"], 0) + estimation(l, vue.poste[i], R)[0]
'''),
    ('''                R.append((a, d, dom, y, w, vue.gw - g))
    return R
''', '''                out.append((a, d, dom, y, w, vue.gw - g))
    return out
'''),
    ('''def dossier_clubs(vue, gws, avec_xg):
''', '''def dossier_clubs(vue, gws, avec_xg, R=None):
'''),
    ('''    return clubs, X, observations(vue, avec_xg), marche''', '''    return clubs, X, observations(vue, avec_xg, R), marche'''),
    # les joueurs
    ('''def variables(vue, gws, sans_releve=False):
''', '''def variables(vue, gws, sans_releve=False, cacher=False, R=None):
'''),
    ('''    `sans_releve` : comme si l'état des joueurs manquait."""
''', '''    `sans_releve` : comme si l'état des joueurs manquait. `cacher` : comme si xG, titularisations
    et tireurs manquaient. `R` : la relation qui les estime là où ils manquent."""
'''),
    ('''    avec_xg = journees_xg(vue)
    M = ''', '''    avec_xg = set() if cacher else journees_xg(vue)
    estimees = estimables(vue.passe, avec_xg) if R else ()
    M = '''),
    ('''            if g not in avec_xg:
                M[t, k, ix("xg")]''', '''            if g in estimees:
                M[t, k, ix("xg")], M[t, k, ix("xa")], M[t, k, ix("titulaire")] = estimation(l, vue.poste[i], R)
            elif g not in avec_xg:
                M[t, k, ix("xg")]'''),
    ('''        c["penalty"] = np.array([float(f["penalties_order"]) if f.get("penalties_order") else 9.0 for f in fiche])
''', '''        c["penalty"] = rien if cacher else np.array(
            [float(f["penalties_order"]) if f.get("penalties_order") else 9.0 for f in fiche])
'''),
    ('''    dossier = dossier_clubs(vue, gws, avec_xg)
''', '''    dossier = dossier_clubs(vue, gws, avec_xg, R)
'''),
    ('''def signaux(vue, gws, sans_releve=False):
''', '''def signaux(vue, gws, sans_releve=False, cacher=False):
'''),
    ('''    # Points laissés à chaque poste, ramenés vers la moyenne.
''', '''    if cacher:
        F[:, :2] = np.nan                # l'ordre des tireurs de corners et de coups francs
    # Points laissés à chaque poste, ramenés vers la moyenne.
'''),
    # l'apprentissage
    ('''def exemples(nom_saison):
''', '''def exemples(nom_saison, sans_releve=False, cacher=False, R=None):
'''),
    ('''    Xs, Ss, zeros, ys, zs, soixante, joue, dossiers, lieux = ''',
     '''    estimees = estimables(s.lignes, xg_connus) if R else ()
    Xs, Ss, zeros, ys, zs, soixante, joue, dossiers, lieux = '''),
    ('''variables(vue, gws, sans_releve=gw % 5 == 3)
''', '''variables(vue, gws, sans_releve or gw % 5 == 3, cacher, R)
'''),
    ('''                xg, xa = l["xg"] / n, 1.25 * l["xa"] / n     # FPL donne plus de passes que les xA
''', '''                xg, xa = l["xg"] / n, 1.25 * l["xa"] / n     # FPL donne plus de passes que les xA
            elif g in estimees:
                xg, xa, _ = estimation(l, p, R)
                xg, xa = xg / n, 1.25 * xa / n
'''),
    ('''signaux(vue, gws, sans_releve=gw % 5 == 3)''', '''signaux(vue, gws, sans_releve or gw % 5 == 3, cacher)'''),
    # le modèle
    ('''        self.reperes = reperes(noms)
''', '''        self.reperes = reperes(noms)
        demunie = saison.nom < ABSENTES_AVANT
        self.cacher = CACHER and demunie
        self.R = apprendre_relation(noms) if ESTIMER and (demunie or PARTOUT) else None
        aveugle = self.cacher and saison.nom not in dates.SAISONS
        # Une saison où le vrai xG est entier n'a rien à estimer : même calcul pour tous.
        entiers = [] if self.cacher else [s for s in noms if s >= XG_ENTIER_DEPUIS or not self.R]
        reste = [s for s in noms if s not in entiers]
        appris = dict(zip(entiers, guichet.par_saison(exemples, entiers)))
        appris.update(zip(reste, guichet.par_saison(exemples, reste, aveugle, self.cacher, self.R)))
'''),
    ('''(completer(e, *self.reperes) for e in guichet.par_saison(exemples, noms))''',
     '''(completer(appris[s], *self.reperes) for s in noms)'''),
    ('''        cles, X, noms, lieux, dossier = variables(vue, gws)
''', '''        cles, X, noms, lieux, dossier = variables(vue, gws, cacher=self.cacher, R=self.R)
'''),
    ('''signaux(vue, gws), foule''', '''signaux(vue, gws, cacher=self.cacher), foule'''),
]


def greffer(source, variante="les-deux", partout=False):
    estimer, cacher = VARIANTES[variante]
    for avant, apres in MORCEAUX:
        if source.count(avant) != 1:
            raise ValueError(f"trouvé {source.count(avant)} fois au lieu d'une :\n{avant}")
        if apres is OUTILS:
            apres = OUTILS.format(estimer=estimer, cacher=cacher, partout=partout)
        source = source.replace(avant, apres)
    return source


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--variante", choices=VARIANTES, default="les-deux")
    ap.add_argument("--partout", action="store_true")
    a = ap.parse_args()
    try:
        texte = greffer(a.source.read_text(encoding="utf-8"), a.variante, a.partout)
    except ValueError as e:
        sys.exit(f"Rien d'écrit. Morceau {e}")
    a.sortie.write_text(texte, encoding="utf-8")
    print(f"{a.sortie} écrit : {a.variante}{', partout' if a.partout else ''}")


if __name__ == "__main__":
    main()
