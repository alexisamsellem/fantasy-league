# -*- coding: utf-8 -*-
"""Mesures hors juge de la contribution défensive.

    python3 -m recherche.labo_defense prevoir 2025-26      # une fois : 2 minutes
    python3 -m recherche.labo_defense manque 2025-26       # ce que le modèle ne voit pas
    python3 -m recherche.labo_defense variantes 2025-26    # classement selon la recette
    python3 -m recherche.labo_defense verifier 2026-27     # recette fixée : une seule fois
    python3 -m recherche.labo_defense jouer 2026-27        # la même recette, en parties complètes

2026-27 vient de `recherche.collecte_defense` (journées 1 à 16 le 26/12/2026). Les tables vont dans
data/recherche/labo-defense/. `prevoir` lit la recette dans l'essai 11."""

import os
import sys

for _b in ("OMP", "OPENBLAS", "MKL"):
    os.environ.setdefault(f"{_b}_NUM_THREADS", "1")

import numpy as np                                                          # noqa: E402

from recherche import guichet, labo_previsions as L                         # noqa: E402

ESSAI = L.RACINE / "recherche/essais/011-contribution-defensive.py"
SORTIE = L.RACINE / "data/recherche/labo-defense"
EN_COURS = "2026-27"
POSTES = {1: "gardiens", 2: "défenseurs", 3: "milieux", 4: "attaquants"}
C = {n: k for k, n in enumerate(("gw", "h", "i", "brut", "net", "plus", "points", "minutes", "cartons",
                                 "poste", "club", "prix", "sel", "def", "n"))}


def saison_en_cours(tout_le_calendrier=False):
    """La saison en cours au format du simulateur, avec les actions défensives.

    Deux ajouts à `simulateur.direct` : `defense` par journée, et le total de la saison passée."""
    from recherche.collecte_defense import lire
    from simulateur import direct
    d = L.RACINE / "data/recherche/defense" / EN_COURS
    boot = lire(d / "bootstrap-static.json")
    s, _, _ = direct.charger(d, garder=[e["id"] for e in boot["elements"]])
    finies = {e["id"] for e in boot["events"] if e["finished"] and e["data_checked"]}
    s.nom = EN_COURS
    s.lignes = {g: j for g, j in s.lignes.items() if g in finies}
    if not tout_le_calendrier:
        s.matchs = [m for m in s.matchs if m.gw in finies]
    for i in s.postes:
        fiche = lire(d / f"element-summary-{i}.json")
        for h in fiche["history"]:
            if h["round"] in finies:
                a = s.lignes[h["round"]][i].setdefault("defense", [0, 0, 0])
                for k, c in enumerate(("clearances_blocks_interceptions", "tackles", "recoveries")):
                    a[k] += h[c]
        if fiche["history_past"]:
            s.precedente[i]["defense"] = fiche["history_past"][-1].get("defensive_contribution") or 0
    return s


def prevoir(nom, essai=ESSAI):
    from simulateur import donnees
    s = saison_en_cours() if nom == EN_COURS else donnees.charger(nom, True)
    if nom != EN_COURS:
        guichet._g.saison = nom                      # `charger` refuse désormais la saison jouée
    m = L._module(essai)
    p, T = m.previsions(s), []
    for gw in s.gws:
        vue = s.vue(gw)
        gws = [g for g in range(gw, gw + L.H) if g in vue.calendrier]
        if m.regle_defense(vue):
            brut, tout = p._sans_defense(vue, gws), p(vue, gws)
            net = p._sans_defense(m.sans_defense(vue), gws)
        else:
            brut = net = tout = p(vue, gws)
        for k, g in enumerate(gws):
            for i in vue.joueurs:
                n = vue.nombre_matchs(i, g)
                if n:
                    l, q = s.lignes[g].get(i), vue.poste[i]
                    T.append((gw, g - gw, i, brut[i][k], net[i][k], tout[i][k] - net[i][k],
                              l["points"] if l else 0, l["minutes"] if l else 0, l["cartons"] if l else 0,
                              q, vue.club[i], vue.prix[i], vue.selection[i],
                              m.points_contribution(l, q) if l else 0, n))
    SORTIE.mkdir(parents=True, exist_ok=True)
    np.save(SORTIE / f"{nom}.npy", np.array(T, float))


def table(nom):
    T = np.load(SORTIE / f"{nom}.npy")
    return T[np.lexsort((T[:, 2], T[:, 1], T[:, 0]))]


def achetables(T):
    """Les 150 plus possédés et les 150 mieux prévus par le champion, par journée et horizon."""
    out = np.zeros(len(T), bool)
    for gw in np.unique(T[:, 0]):
        for h in range(L.H):
            k = np.flatnonzero((T[:, 0] == gw) & (T[:, 1] == h))
            for c in ("sel", "brut"):
                out[k[np.argsort(-T[k, C[c]], kind="stable")[:150]]] = True
    return out


def par_blocs(valeurs, tirages=4000):
    """Moyenne et intervalle à 90 % : tirage de blocs de 3 journées."""
    x, r = np.asarray(valeurs, float), np.random.default_rng(0)
    b = [x[k:k + 3] for k in range(0, len(x), 3)]
    t = [np.concatenate([b[k] for k in r.integers(0, len(b), len(b))]).mean() for _ in range(tirages)]
    return x.mean(), *np.quantile(t, (.05, .95))


def manque(nom):
    """Par poste et moment : part des points de contribution que le champion voit déjà."""
    T = table(nom)
    pool = achetables(T) & (T[:, 1] == 0) & (T[:, 0] > 1)
    v = lambda c: T[:, C[c]]                                                # noqa: E731
    print("poste, journées | lignes | contribution réelle, prévue | vu par la forme (brut - net) "
          "| erreur du champion, du champion greffé (réel - prévu)")
    fin = int(T[:, 0].max())
    for q in (1, 2, 3, 4):
        for a, b in ((2, fin), (2, 6), (7, 12), (13, 19), (20, 38)):
            k = pool & (T[:, C["poste"]] == q) & (T[:, 0] >= a) & (T[:, 0] <= b)
            if k.any():
                print(f"{POSTES[q]:11s} J{a}-{b:<3d}| {k.sum():5d} | {v('def')[k].mean():.2f} {v('plus')[k].mean():.2f} | "
                      f"{(v('brut') - v('net'))[k].mean():+.2f} | {(v('points') - v('brut'))[k].mean():+.2f} "
                      f"{(v('points') - v('net') - v('plus'))[k].mean():+.2f}")
    # Pente : combien de l'écart entre joueurs d'un même poste reste-t-il à ajouter ?
    for base in ("brut", "net"):
        for q in (2, 3):
            pentes = []
            for h in range(L.H):
                k = achetables(T) & (T[:, 1] == h) & (T[:, 0] > 3) & (T[:, C["poste"]] == q)
                x = v("plus")[k] - v("plus")[k].mean()
                y = v("points")[k] - v(base)[k]
                e = np.sqrt(np.sum((x * (y - y.mean())) ** 2)) / (x ** 2).sum()
                pentes.append(f"{(x * y).sum() / (x ** 2).sum():.2f}±{e:.2f}")
            print(f"pente sur la contribution prévue, base {base}, {POSTES[q]}, semaines 1 à 5 : {' '.join(pentes)}")


def mesures(T, prevision, reference):
    colonnes = [C[c] for c in ("gw", "h", "i")]
    reste = [C[c] for c in ("points", "minutes", "cartons", "poste", "club", "prix", "sel")]
    f = lambda p: np.column_stack([T[:, colonnes], p, T[:, reste]])         # noqa: E731
    return L._mesurer(("", f(prevision), f(reference)))[1]


def comparer(nom, recettes):
    T = table(nom)
    brut, net, plus = (T[:, C[c]] for c in ("brut", "net", "plus"))
    toutes = {"plus au modèle net x1": net + plus,
              **{f"plus au modèle brut x{b}": brut + b * plus for b in (.5, .75, 1.)},
              "plus au modèle net x0.75": net + .75 * plus,
              "moyenne du poste seulement": brut + .4 * (T[:, C["poste"]] == 2)}
    ref = mesures(T, brut, brut)
    for r in recettes or toutes:
        m = mesures(T, toutes[r], brut)
        print(f"\n{nom}, {r}, contre le champion (points par joueur, ou par journée pour cap, libre, tenue)")
        for c in L.MESURES:
            d = [m[c][g] - ref[c][g] for g in sorted(ref[c]) if g > 1]
            x, bas, haut = par_blocs(d)
            print(f"  {c:6s} {np.mean([v for g, v in ref[c].items() if g > 1]):7.3f}  {x:+.3f} ({bas:+.3f} ; {haut:+.3f})")


def jouer(parties=12):
    """2026-27 jouée pour de vrai, champion contre greffe, mêmes parties. Sans blessés datés."""
    from simulateur.partie import jouer as derouler
    out = {}
    for nom, chemin in (("champion", L.RACINE / "recherche/champion.py"), ("greffe", ESSAI)):
        s = saison_en_cours(tout_le_calendrier=True)
        m, fiche = L._module(chemin, nom), L._module(ESSAI, "fiche")
        out[nom] = []
        for v in range(parties):
            p = derouler(s, m.Politique(variation=v))
            net = [j.points - j.cout for j in p.journees]
            actif = [sum(fiche.points_contribution(s.lignes[j.gw].get(i, {"defcon": 0}), s.postes[i])
                         for i in j.decision.equipe[:11]) for j in p.journees]
            out[nom].append((net, actif))
        x = np.array(out[nom], float)                  # partie, (points, contribution), journée
        print(f"{nom} : {x[:, 0].sum(1).mean():.0f} points sur {len(s.gws)} journées, dont "
              f"{x[:, 1].sum(1).mean():.0f} de contribution défensive dans le onze", flush=True)
    d = np.array(out["greffe"], float) - np.array(out["champion"], float)
    np.save(SORTIE / "parties-2026-27.npy", d)
    r = np.random.default_rng(0)                       # tirage de parties, puis de blocs de 3 journées
    blocs = [range(k, min(k + 3, d.shape[2])) for k in range(0, d.shape[2], 3)]
    for nom, e in (("points", d[:, 0]), ("contribution du onze", d[:, 1])):
        t = []
        for _ in range(4000):
            g = np.concatenate([blocs[k] for k in r.integers(0, len(blocs), len(blocs))])
            t.append(e[r.integers(0, parties, parties)][:, g].mean())
        print(f"écart de {nom}, par journée : {e.mean():+.2f} ({np.quantile(t, .05):+.2f} ; {np.quantile(t, .95):+.2f})")


if __name__ == "__main__":
    quoi, nom, *recettes = sys.argv[1:]
    if quoi == "prevoir":
        prevoir(nom)
    elif quoi == "manque":
        manque(nom)
    elif quoi == "jouer":
        jouer()
    else:
        comparer(nom, recettes or (["plus au modèle net x1"] if quoi == "verifier" else None))
