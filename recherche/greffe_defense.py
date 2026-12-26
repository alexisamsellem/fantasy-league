# -*- coding: utf-8 -*-
"""Greffe la contribution défensive sur un autre essai.

    python3 recherche/greffe_defense.py recherche/champion.py data/recherche/defense-01.py

Marche tant que l'essai garde `Previsions._calculer(vue, gws)` : le champion et les essais 1 à 10.
Sinon, le morceau introuvable s'affiche et rien n'est écrit. Avant ou après `greffe_jokers.py`, au choix.
Une saison sans la règle n'a pas ces actions : ses prévisions ne bougent pas.

Si l'essai s'entraîne sur 2025-26 (essai 4), sa cible contient déjà ces points : enlever aussi
`points_contribution` des lignes de `exemples`, sinon une part est comptée deux fois."""

import re
import sys

BLOC = '''# ------------------------------------------------ contribution défensive ----
# 2 points par match à partir de 10 (défenseur) ou 12 actions (milieu, attaquant), depuis 2025-26.
SEUILS = {2: 10, 3: 12, 4: 12}
POINTS_DEFENSE = 2.0
MATCHS_POSTE = 2.0                  # matchs « moyens pour le poste » ajoutés à ceux du joueur
DISPERSION = 10.0                   # binomiale négative : variance = m + m² / 10
ACTIONS_ADVERSAIRE = 200.0          # actions d'un adversaire moyen ajoutées à celles déjà vues
EXTERIEUR = 0.05                    # un défenseur en fait 5 % de plus dehors, 5 % de moins chez lui
PASSE, PASSE_MAX = 0.3, 10.0        # un match de la saison passée en vaut 0,3, dix au plus
# Chance de jouer 60 minutes, une ligne par semaine d'avance : constante, puis part des matchs à 60
# minutes (oubli 0,5 ; 0,8 ; 0,95) et minutes / 90 (oubli 0,7). Apprise sur 2020-21 à 2024-25.
SOIXANTE = (
    (-2.76, 3.04, -7.26, 3.43, 6.34),
    (-2.36, 1.93, -5.43, 3.20, 4.93),
    (-2.14, 1.24, -4.25, 3.05, 4.06),
    (-2.00, 0.89, -3.50, 2.95, 3.41),
    (-1.90, 0.74, -3.09, 2.92, 2.95))


def actions(l, poste):
    """Actions qui comptent, sur toute la journée. None si le jeu ne les comptait pas."""
    d = l.get("defense")
    return None if d is None or poste not in SEUILS else d[0] + d[1] + (d[2] if poste != 2 else 0)


def points_contribution(l, poste):
    """Points de contribution défensive déjà contenus dans `points`."""
    if "defcon" in l:                                   # saison en cours : donné match par match
        return l["defcon"]
    a = actions(l, poste)
    if not a or not l["matchs"]:
        return 0
    # Journée double : l'archive ne donne que la somme, on suppose les matchs semblables.
    atteints = l["matchs"] if a / l["matchs"] >= SEUILS[poste] else int(a >= SEUILS[poste])
    return POINTS_DEFENSE * atteints


def regle_defense(vue):
    return any("defense" in l for j in vue.passe.values() for l in j.values())


def chance_seuil(moyenne, seuil):
    return nbinom.sf(seuil - 1, DISPERSION, DISPERSION / (DISPERSION + moyenne))


def sans_defense(vue):
    """La même vue, sans ces points : le modèle a appris sans eux, on ne les compte qu'une fois."""
    passe = {g: {i: {**l, "points": l["points"] - points_contribution(l, vue.poste[i])}
                 for i, l in j.items()} for g, j in vue.passe.items()}
    avant = {}
    for i, p in vue.saison_precedente.items():
        if p.get("defense") and vue.poste[i] in SEUILS:
            n = p["minutes"] / 90
            p = {**p, "points": p["points"] - POINTS_DEFENSE * n * chance_seuil(
                p["defense"] / n, SEUILS[vue.poste[i]])}
        avant[i] = p
    return replace(vue, passe=passe, saison_precedente=avant)


def defense_attendue(vue, gws):
    """{joueur: [points de contribution défensive attendus par journée]}, d'après le passé seulement."""
    ids, passees = vue.joueurs, sorted(vue.passe)
    n, pos = len(ids), {i: k for k, i in enumerate(ids)}
    poste = np.array([vue.poste[i] for i in ids])
    out = np.zeros((n, len(gws)))

    # 1. Actions par match d'au moins 60 minutes, ramenées vers la moyenne du poste.
    face = {}                                           # (journée, club) -> adversaires
    for m in vue.resultats:
        face.setdefault((m.gw, m.domicile), []).append(m.exterieur)
        face.setdefault((m.gw, m.exterieur), []).append(m.domicile)
    vus = []                                            # joueur, actions, matchs, journée, club
    M = np.full((len(passees), n, 2), np.nan)           # 60 minutes, minutes / 90
    for t, g in enumerate(passees):
        for i, l in vue.passe[g].items():
            if not l["matchs"]:
                continue
            minutes = l["minutes"] / l["matchs"]
            M[t, pos[i]] = minutes >= 60, minutes / 90
            a = actions(l, vue.poste[i])
            if a is not None and minutes >= 60:
                vus.append((pos[i], a, l["matchs"], g, l["club"]))
    if not vus:
        return {i: out[k] for k, i in enumerate(ids)}
    k, a, m = (np.array([v[c] for v in vus], float) for c in range(3))
    k = k.astype(int)
    somme, nombre = np.bincount(k, a, n), np.bincount(k, m, n)
    moyen = np.zeros(n)
    for q in SEUILS:
        z = poste[k] == q
        moyen[poste == q] = a[z].sum() / max(m[z].sum(), 1)
    for i, p in vue.saison_precedente.items():          # la saison passée, si on l'a
        if p.get("defense") and i in pos and vue.poste[i] in SEUILS:
            nb = p["minutes"] / 90
            w = min(PASSE_MAX, PASSE * nb)
            somme[pos[i]] += w * p["defense"] / nb
            nombre[pos[i]] += w
    niveau = (somme + MATCHS_POSTE * moyen) / (nombre + MATCHS_POSTE)

    # 2. L'adversaire, pour les défenseurs seulement : actions subies contre actions attendues.
    recu, prevu = dict.fromkeys(vue.clubs, 0.0), dict.fromkeys(vue.clubs, 0.0)
    for j, x, nb, g, c in vus:
        adv = face.get((g, c), ())
        if poste[j] == 2 and len(adv) == 1 and nb == 1:
            recu[adv[0]] += x
            prevu[adv[0]] += niveau[j]
    effet = {c: (recu[c] + ACTIONS_ADVERSAIRE) / (prevu[c] + ACTIONS_ADVERSAIRE) for c in vue.clubs}

    # 3. Chance de jouer 60 minutes, à chaque semaine d'avance.
    vu, plein = ~np.isnan(M[:, :, 0]), np.nan_to_num(M)
    age = np.arange(len(passees) - 1, -1, -1)[:, None]
    F = [np.ones(n)]
    for memoire, c in ((0.5, 0), (0.8, 0), (0.95, 0), (0.7, 1)):
        w = memoire ** age * vu
        F.append((w * plein[:, :, c]).sum(0) / (w.sum(0) + 0.3))
    logit = np.column_stack(F) @ np.array(SOIXANTE).T
    soixante = 1 / (1 + np.exp(-logit))

    # 4. Les trois ensemble, match par match.
    club = np.array([vue.club[i] for i in ids])
    compte, defenseur = np.isin(poste, list(SEUILS)) & (F[3] > 0), poste == 2
    seuil = np.array([SEUILS.get(q, 99) for q in poste])
    for h, g in enumerate(gws):
        loin = min(g - vue.gw, len(SOIXANTE) - 1)
        for d, e in vue.calendrier.get(g, ()):
            for c, adv, lieu in ((d, e, -1), (e, d, 1)):
                j = np.flatnonzero((club == c) & compte)
                x = niveau[j] * np.where(defenseur[j], effet[adv] * (1 + EXTERIEUR * lieu), 1)
                out[j, h] += POINTS_DEFENSE * chance_seuil(x, seuil[j]) * soixante[j, loin]
    return {i: out[k] for k, i in enumerate(ids)}


'''


def greffer(src):
    def r(a, b):
        nonlocal src
        if src.count(a) != 1:
            raise SystemExit(f"À greffer à la main, trouvé {src.count(a)} fois :\n{a}")
        src = src.replace(a, b)

    pris = [n for n in re.findall(r"^(?:def )?(\w+)(?:\(| = |, )", BLOC, re.M) if n != "return"
            and re.search(rf"^(def |class )?{n}\b", src, re.M)]
    if pris:
        raise SystemExit("Noms déjà pris dans l'essai, à greffer à la main : " + ", ".join(pris))
    r("import numpy as np\n", "from dataclasses import replace\n\nimport numpy as np\n"
      "from scipy.stats import nbinom\n")
    r("class Previsions:\n", BLOC + "class Previsions:\n")
    # Le modèle lit une forme récente sans ces points ; ils sont ajoutés en entier après lui.
    r("    def _calculer(self, vue, gws):\n", '''    def _calculer(self, vue, gws):
        if not regle_defense(vue):
            return self._sans_defense(vue, gws)
        out, plus = self._sans_defense(sans_defense(vue), gws), defense_attendue(vue, gws)
        if BLESSES and vue.saison in dates.SAISONS:
            present = dates.presence(vue.saison, vue.gw, gws)
            plus = {i: v * np.array(present[i], float) for i, v in plus.items()}
        return {i: v + plus[i] for i, v in out.items()}

    def _sans_defense(self, vue, gws):
''')
    return src


if __name__ == "__main__":
    entree, sortie = sys.argv[1:]
    texte = greffer(open(entree, encoding="utf-8").read())
    open(sortie, "x", encoding="utf-8").write(texte)
