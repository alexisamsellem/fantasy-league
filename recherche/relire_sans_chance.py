# -*- coding: utf-8 -*-
"""Relit les parties DÉJÀ jouées par le juge en retirant une part de la chance : buts et passes comptés en buts et passes attendus
(xG, xA), match sans but encaissé compté en probabilité. Minutes, cartons, arrêts et bonus restent réels. Aucune partie n'est rejouée,
aucun verdict ne change : c'est une seconde lecture, moins bruitée, pour savoir où l'on en est.

    python3 -m recherche.relire_sans_chance [n° du champion, 28 par défaut] [n° ...]

Les xG n'existent pas avant 2022-23 : buts, tirs dangereux et création les remplacent (comme dans labo_vague2.sans_chance)."""

import json
import sys

import numpy as np

from recherche import guichet
from recherche import labo_vague2 as V
from simulateur import regles

RACINE = guichet.RACINE
S = guichet.JOUABLES


def lignes():
    """{saison: {gw: {joueur: (Fiche réelle, Fiche sans chance)}}}"""
    out = {}
    for s in S:
        sa, sc = guichet.charger(s), V.sans_chance(s)
        out[s] = {g: {i: (regles.Fiche(sa.postes[i], l["points"], l["minutes"] + l["cartons"]),
                          regles.Fiche(sa.postes[i], sc.get((g, i), l["points"]), l["minutes"] + l["cartons"])) for i, l in j.items()}
                  for g, j in sa.lignes.items()}
    return out


def noter(chemin, F):
    """{(saison, voilé): [partie, journée, (réel, sans chance)]}, transferts payants déduits."""
    d, out = json.loads(chemin.read_text()), {}
    for s in S:
        T = []
        for _, partie in sorted(d["decisions"][s].items(), key=lambda x: int(x[0])):
            possede, libres, L = None, 1, []
            for g, x in zip(sorted(F[s]), partie):
                e, c, v, jo = x["equipe"], x["capitaine"], x["vice"], x["joker"]
                n = len(x["entrants"])
                cout = 0 if possede is None else regles.cout_transferts(n, libres, jo)
                libres = 1 if possede is None else regles.transferts_suivants(libres, n, jo)
                possede = e
                f = F[s][g]
                vide = {i: regles.Fiche(0, 0, 0) for i in e if i not in f}
                L.append([regles.points_equipe(e, c, v, {**{i: f[i][k] for i in e if i in f}, **vide}, jo) - cout for k in (0, 1)])
            T.append(L)
        out[s] = np.array(T, float)
    return out


def ecart(a, b, k, tirages=3000):
    """Écart moyen par journée, intervalle à 90 % : saisons tirées, puis blocs de cinq journées, puis parties."""
    r, t = np.random.default_rng(0), []
    D = {s: a[s][:, :, k] - b[s][:, :, k] for s in S}
    for _ in range(tirages):
        z = []
        for s in r.choice(S, 6):
            d = D[s]
            j = (r.integers(0, d.shape[1] - 4, d.shape[1] // 5 + 1)[:, None] + np.arange(5)).ravel()[:d.shape[1]]
            z.append(d[r.integers(0, len(d), len(d))][:, j].mean())
        t.append(np.mean(z))
    e = np.array([D[s].mean() for s in S])
    return e.mean(), *np.quantile(t, (.05, .95)), int((e > 0).sum()), e


if __name__ == "__main__":
    J = {}
    for l in open(RACINE / "recherche/journal.jsonl"):
        j = json.loads(l)
        J[j["numero"]] = j
    fichiers = {}
    for f in (RACINE / "data/recherche/juge/resultats").glob("*.json"):
        with open(f) as h:
            d = json.load(h)
        if d["parties"] >= 12 and len(d["decisions"]) == 6:
            fichiers[d["essai"], bool(d["voile"])] = f
    F = lignes()
    ref = int(sys.argv[1]) if len(sys.argv) > 1 else 28
    voulus = [int(x) for x in sys.argv[2:]] or sorted(J)
    base = {v: noter(fichiers[J[ref]["empreinte"], v], F) for v in (False, True)}
    print(f"Contre le n° {ref}, points par journée : réel | sans chance")
    for n in voulus:
        for v in (False, True):
            f = fichiers.get((J[n].get("empreinte"), v))
            if n == ref or not f:
                continue
            a = noter(f, F)
            t = [ecart(a, base[v], k) for k in (0, 1)]
            print(f"{n:3d} {'caché ' if v else 'normal'} " + " | ".join(f"{m:+.2f} ({b:+.2f} ; {h:+.2f}) {g}/6" for m, b, h, g, _ in t),
                  " saisons sans chance", np.round(t[1][4], 2), J[n]["nom"][:48], f"total {np.mean([a[s][:, :, 0].sum(1).mean() for s in S]):.0f}", flush=True)
