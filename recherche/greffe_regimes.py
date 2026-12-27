# -*- coding: utf-8 -*-
"""Greffe le moment de la saison sur le champion 28 (ou un descendant) : repos et charge du calendrier, clubs d'Europe,
clubs sans enjeu ou condamnés. Dix signaux de plus, lus par les réseaux et les arbres à signaux.

    python3 recherche/greffe_regimes.py recherche/champion.py data/recherche/neuf-regimes.py"""
import sys

BLOC = '''MOMENTS = 10


def moments(vue, gws):
    """Une ligne par ligne de `variables` : ce que le classement et le rythme disent du match à venir."""
    d = {g: dates.deadline(vue.saison, g) for g in (*vue.passe, vue.gw)} if vue.saison in dates.SAISONS else {}
    jours = [(d[vue.gw] - d[g]).total_seconds() / 86400 for g in d if g < vue.gw]
    repos, charge = min(jours, default=14.0), sum(j <= 21 for j in jours)
    pts, joues = dict.fromkeys(vue.clubs, 0), dict.fromkeys(vue.clubs, 0)
    for m in vue.resultats:
        a, b = m.buts_dom, m.buts_ext
        pts[m.domicile] += 3 * (a > b) + (a == b)
        pts[m.exterieur] += 3 * (b > a) + (a == b)
        joues[m.domicile] += 1
        joues[m.exterieur] += 1
    prec = vue.clubs_precedents
    europe = sorted(prec, key=lambda c: prec[c][1] - prec[c][0])[:6]      # six meilleures différences de buts
    table, etat = sorted(pts, key=lambda c: -pts[c]), {}
    for c in vue.clubs:
        portee = 1.7 * (38 - joues[c])                    # points qu'on peut encore reprendre, en pratique
        autres = sorted((pts[x] for x in vue.clubs if x != c), reverse=True)
        proche = [abs(pts[c] - autres[k]) <= portee for k in (0, 3, 4, 5, 6, 16)]
        etat[c] = (c in europe, not any(proche), table.index(c) >= 17 and pts[table[16]] - pts[c] > portee,
                   proche[0] or proche[1])
    out = []
    for h, g in enumerate(gws):
        jouent = {c for m in vue.calendrier.get(g, ()) for c in m}
        jour = float(h == 0)
        for i in vue.joueurs:
            c = vue.club[i]
            if c in jouent:
                e, rien, fini, haut = etat[c]
                out.append((jour * (repos < 5), jour * (repos > 12), jour * charge, e, rien, fini, haut,
                            jour * rien, jour * e * (repos < 5), e * (vue.gw >= 24)))
    return np.array(out, float).reshape(-1, MOMENTS)


def talent(X, noms, par_match):
'''

E = [
 ("def talent(X, noms, par_match):\n", BLOC),
 ("        Ss.append(signaux(vue, gws, sans_releve=gw % 5 == 3)[garde].astype(np.float32))\n",
  "        Ss.append(np.column_stack([moments(vue, gws), signaux(vue, gws, sans_releve=gw % 5 == 3)])[garde].astype(np.float32))\n"),
 ("        X = X[:, :-24]                   # sans", "        X = X[:, :-24 - MOMENTS]         # sans"),
 ("signaux(vue, gws), foule(X, noms)]).astype(np.float32)\n        present", "moments(vue, gws), signaux(vue, gws), foule(X, noms)]).astype(np.float32)\n        present"),
 ("        base = tout[:, :-24]\n", "        base = tout[:, :-24 - MOMENTS]\n"),
]


def greffer(t):
    for a, b in E:
        if t.count(a) != 1:
            raise SystemExit(f"morceau introuvable ou double ({t.count(a)}) :\n{a}")
        t = t.replace(a, b)
    return t


if __name__ == "__main__":
    open(sys.argv[2], "w", encoding="utf-8").write(greffer(open(sys.argv[1], encoding="utf-8").read()))
