# -*- coding: utf-8 -*-
"""Chiffres du rapport donnees-datees.md : `python -m recherche.mesures_dates`.

Lit les minutes réelles après coup, pour juger les signaux ; aucune décision."""

from collections import Counter, defaultdict
from statistics import median

from recherche.dates import (AVANCE_MAIL, SAISONS, _versions, age_calendrier,
                             calendrier_connu, deadline, etat_joueurs, presence)
from simulateur.donnees import charger


def part(k, n):
    return f"{100 * k / n:5.1f} % ({k}/{n})" if n else "   -"


def couverture(s, gws, avance_h):
    for nom, ages in (("joueurs", [etat_joueurs(s, g, avance_h)["age_jours"] for g in gws]),
                      ("calendrier", [age_calendrier(s, g, avance_h) for g in gws])):
        print(f"{s} {nom:10} < 3 j {part(sum(a < 3 for a in ages), len(ages))}  "
              f"< 7 j {part(sum(a < 7 for a in ages), len(ages))}  "
              f"médiane {median(ages):.2f} j  max {max(ages):.1f} j")


def signaux(donnees, avance_h):
    statut, chance, populaire = defaultdict(Counter), defaultdict(Counter), {}
    for s, S in donnees.items():
        pop, fantomes, n = [], 0, 0
        for g in S.gws:
            e = etat_joueurs(s, g, avance_h)
            absents = 0
            for i, l in S.lignes[g].items():
                j = e["joueurs"].get(i)
                if j is None:
                    statut[s]["inconnu"] += 1
                    continue
                zero, c = l["minutes"] == 0, j["chance_of_playing_next_round"]
                for t in (statut["tous", j["status"]], chance[c, "tous"],
                          chance[c, s]):
                    t["n"] += 1
                    t["zero"] += zero
                    t["soixante"] += l["minutes"] >= 60 * l["matchs"]
                if j["status"] in "isu" or c == 0:
                    statut[s]["n"] += 1
                    statut[s]["zero"] += zero
                    if (j["selected_by_percent"] or 0) >= 5:
                        absents += 1
                        fantomes += j["selected_by_percent"]
                        n += 1
            pop.append(absents)
        populaire[s] = (sum(pop) / len(pop), max(pop), fantomes / len(pop))
    print("\nstatut (toutes saisons) : 0 minute")
    for k, t in sorted((k, t) for k, t in statut.items() if isinstance(k, tuple)):
        print("  ", k[1], part(t["zero"], t["n"]))
    print("blessé, suspendu ou parti (i, s, u, ou chance 0) : 0 minute")
    for s in donnees:
        print("  ", s, part(statut[s]["zero"], statut[s]["n"]), "| sans fiche :",
              statut[s]["inconnu"])
    print("chance annoncée : 0 minute | 60 minutes par match")
    for (c, s), t in sorted(chance.items(), key=lambda x: (x[0][1] != "tous", x[0][1],
                                                           -1 if x[0][0] is None else x[0][0])):
        if s == "tous" or c in (25, 50, 75):
            print(f"  {s:8} {str(c):5} {part(t['zero'], t['n'])} | "
                  f"{part(t['soixante'], t['n'])}")
    print("absents annoncés possédés par 5 % ou plus : par journée, maximum, "
          "places perdues par équipe")
    for s, (m, x, f) in populaire.items():
        print(f"   {s} {m:.1f}  {x}  {f / 100:.2f}")


def visibilite(donnees):
    """Depuis combien de semaines la place finale d'un match déplacé était affichée."""
    for s, S in donnees.items():
        instants, versions = _versions("calendriers", s)
        place = [{tuple(m): int(g) for g, ms in v["matchs"].items() for m in ms}
                 for v in versions]
        final = {(m.domicile, m.exterieur): m.gw for m in S.matchs}
        joue = Counter((c, g) for p, g in final.items() for c in p)
        doubles, blanches = [], []
        for (c, g), n in joue.items():
            if n > 1:
                limite, depuis = deadline(s, g), None
                for t, p in zip(instants, place):
                    if t >= limite:
                        break
                    vu = sum(c in m and k == g for m, k in p.items())
                    depuis = (depuis or t) if vu > 1 else None
                doubles.append((limite - depuis).days / 7 if depuis else 0)
        for c in S.clubs:
            for g in S.gws:
                if joue[c, g]:
                    continue
                limite, depuis = deadline(s, g), None
                for t, p in zip(instants, place):
                    if t >= limite:
                        break
                    vu = any(c in m and k == g for m, k in p.items())
                    depuis = None if vu else (depuis or t)
                blanches.append((limite - depuis).days / 7 if depuis else 0)
        for nom, v in (("doubles", doubles), ("blanches", blanches)):
            if v:
                print(f"{s} {nom:8} {len(v):3} clubs-journées  médiane {median(v):4.1f} sem. "
                      f"avant | >=1 {part(sum(x >= 1 for x in v), len(v))} "
                      f">=2 {part(sum(x >= 2 for x in v), len(v))} "
                      f">=4 {part(sum(x >= 4 for x in v), len(v))} "
                      f">=8 {part(sum(x >= 8 for x in v), len(v))} | moins d'un jour "
                      f"{sum(x == 0 for x in v)}")


def ecarts_calendrier(donnees, avance_h):
    print("\nmatchs de la journée différents du calendrier final")
    for s, S in donnees.items():
        for g in S.gws:
            vrai = {(m.domicile, m.exterieur) for m in S.matchs if m.gw == g}
            vu = set(calendrier_connu(s, g, avance_h).get(g, []))
            if vrai != vu:
                print("  ", s, g, "joués non prévus", sorted(vrai - vu),
                      "prévus non joués", sorted(vu - vrai))


def changements(donnees):
    """Entre 16 h avant et la deadline : joueurs possédés par 5 % ou plus qui changent."""
    print("\nchangements entre 16 h avant et la deadline, joueurs à 5 % ou plus")
    total, sens = Counter(), defaultdict(Counter)
    for s, S in donnees.items():
        t = Counter()
        for g in S.gws:
            a, b = etat_joueurs(s, g), etat_joueurs(s, g, 0)
            if a["instant"] == b["instant"]:
                t["aveugles"] += 1              # un seul instantané : rien à comparer
                continue
            t["journees"] += 1
            pa, pb = presence(s, g, [g]), presence(s, g, [g], 0)
            vus = 0
            for i, j in b["joueurs"].items():
                if (j["selected_by_percent"] or 0) < 5 or i not in a["joueurs"]:
                    continue
                avant, apres = pa[i][0], pb[i][0]
                if avant == apres:
                    continue
                vus += 1
                nom = "baisse" if apres < avant else "hausse"
                t[nom] += 1
                t["places"] += j["selected_by_percent"] / 100
                t["vers0"] += apres == 0
                t["places0"] += j["selected_by_percent"] / 100 if apres == 0 else 0
                l = S.lignes[g].get(i)
                if l:
                    c = sens[avant, apres]
                    c["n"] += 1
                    c["zero"] += l["minutes"] == 0
            t["max"] = max(t["max"], vus)
            t["avec"] += vus > 0
        n = t["journees"]
        print(f"   {s} {(t['baisse'] + t['hausse']) / n:.2f} par journée (max {t['max']}), "
              f"baisses {t['baisse'] / n:.2f}, hausses {t['hausse'] / n:.2f}, dont tombés à 0 "
              f"{t['vers0'] / n:.2f} | journées touchées {part(t['avec'], n)} | places par "
              f"équipe {t['places'] / n:.3f}, à 0 : {t['places0'] / n:.3f} | "
              f"sans comparaison {t['aveugles']}")
        maxi = max(total["max"], t["max"])
        total.update(t)
        total["max"] = maxi
    n = total["journees"]
    print(f"   total  {(total['baisse'] + total['hausse']) / n:.2f} par journée, tombés à 0 "
          f"{total['vers0'] / n:.2f}, places {total['places'] / n:.3f}, à 0 : "
          f"{total['places0'] / n:.3f}, journées {n}, touchées {part(total['avec'], n)}")
    for (x, y), c in sorted(sens.items()):
        print(f"      {x:.0%} -> {y:.0%} : 0 minute {part(c['zero'], c['n'])}")


if __name__ == "__main__":
    d = {s: charger(s, True) for s in SAISONS}
    for avance in (AVANCE_MAIL, 0):
        print(f"\n======== {avance} h avant la deadline ========")
        for s in SAISONS:
            couverture(s, d[s].gws, avance)
        signaux(d, avance)
        ecarts_calendrier(d, avance)
    print()
    visibilite(d)
    changements(d)
