# -*- coding: utf-8 -*-
"""Compare les méthodes, et dit si l'écart dépasse la chance."""

import numpy as np

REFERENCE = "popularite"


def moyennes_tirees(saisons, tirages=4000, bloc=4):
    """Écart moyen par journée, retiré au sort `tirages` fois.

    On retire des blocs de journées voisines, car une équipe garde ses joueurs
    d'une semaine à l'autre. Les blocs bouclent dans leur saison, pour que le
    début et la fin comptent autant que le milieu."""
    r = np.random.default_rng(0)
    somme, n = np.zeros(tirages), 0
    for ecarts in map(np.asarray, saisons):
        k = len(ecarts)
        debuts = r.integers(0, k, (tirages, -(-k // bloc)))
        idx = (debuts[:, :, None] + np.arange(bloc)).reshape(tirages, -1)[:, :k] % k
        somme += ecarts[idx].sum(1)
        n += k
    return somme / n


def intervalle(saisons):
    """IC 90 % de l'écart moyen par journée."""
    return tuple(float(q) for q in np.quantile(moyennes_tirees(saisons), (.05, .95)))


def comparer(res, methode, reference):
    """(écart moyen par journée, bas, haut, saisons gagnées, saisons)."""
    p = {(r["saison"], r["methode"]): r for r in res}
    ecarts, gagnees, n = [], 0, 0
    for (s, m), r in sorted(p.items()):
        if m != methode or (s, reference) not in p:
            continue
        o = p[s, reference]
        ecarts.append([a - b for a, b in zip(r["points"], o["points"])])
        gagnees += r["total"] > o["total"]
        n += 1
    plats = [x for s in ecarts for x in s]
    return (sum(plats) / len(plats), *intervalle(ecarts), gagnees, n)


def tableau(res):
    saisons = sorted({r["saison"] for r in res})
    methodes = sorted({r["methode"] for r in res},
                      key=lambda m: -sum(r["total"] for r in res if r["methode"] == m))
    tot = {(r["saison"], r["methode"]): r["total"] for r in res}
    ref = REFERENCE if REFERENCE in methodes else methodes[-1]
    out = [f"| Méthode | {' | '.join(saisons)} | Moyenne | Écart par journée contre {ref} (IC 90 %) | Saisons gagnées |",
           "|---" * (len(saisons) + 4) + "|"]
    for m in methodes:
        moy = sum(tot[s, m] for s in saisons) / len(saisons)
        if m == ref:
            fin = "référence | —"
        else:
            e, b, h, g, n = comparer(res, m, ref)
            fin = f"{e:+.1f} ({b:+.1f} ; {h:+.1f}) | {g}/{n}"
        out.append(f"| {m} | {' | '.join(f"{tot[s, m]:.0f}" for s in saisons)} | {moy:.0f} | {fin} |")
    return "\n".join(out)
