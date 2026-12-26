# -*- coding: utf-8 -*-
"""Signaux de titularisation sur cinq semaines (idée 1). Une ligne par joueur de la vue."""
import re
from datetime import datetime, timezone

import numpy as np

from recherche import dates


def _div(a, b, d=np.nan):
    return np.divide(a, b, out=np.full(np.shape(a), d, float), where=np.asarray(b) > 0)


NOMS = ("tt_dispo", "tt_dispo_n", "tt_avant_absence", "tt_reste", "tt_rang", "tt_marge", "tt_places",
        "tt_rivaux_absents", "tt_nouveau_rival", "tt_nouveau", "tt_depuis_retour", "tt_absences",
        "tt_repos", "tt_suivant", "tt_enchaine", "tt_prec", "tt_melange", "tt_entre_tot", "tt_sorties", "tt_prix_club")


def _entree(x):
    return x if x.tzinfo else x.replace(tzinfo=timezone.utc)


def titulaire(vue, sans_releve=False):
    ids = vue.joueurs
    n, pos = len(ids), {i: k for k, i in enumerate(ids)}
    gs = sorted(vue.passe)
    T = len(gs)
    poste = np.array([vue.poste[i] for i in ids])
    club = np.array([vue.club[i] for i in ids])
    prix = np.array([vue.prix[i] for i in ids], float)
    groupe = club * 10 + poste
    releve = vue.saison in dates.SAISONS and not sans_releve
    N, tit, mn = np.zeros((T, n)), np.zeros((T, n)), np.zeros((T, n))
    absent = np.zeros((T, n), bool)          # annoncé forfait ou douteux ce jour-là
    vu = np.zeros((T, n), bool)
    for t, g in enumerate(gs):
        for i, l in vue.passe[g].items():
            k = pos[i]
            if l["club"] != club[k]:
                continue                     # titulaire ailleurs : ne dit rien d'ici
            vu[t, k] = True
            N[t, k], mn[t, k] = l["matchs"], l["minutes"]
            tit[t, k] = l["titulaire"] if l["a_xg"] and (vue.saison, g > 16) != ("2022-23", False) \
                else min(l["matchs"], l["minutes"] // 60)
        e = dates.etat_joueurs(vue.saison, g) if releve else None
        if e:
            for i, f in e["joueurs"].items():
                if i in pos and (f.get("status") or "a") != "a":
                    c = f.get("chance_of_playing_next_round")
                    absent[t, pos[i]] = c is None or c <= 50
    e = dates.etat_joueurs(vue.saison, vue.gw) if releve else None
    fiche = [(e["joueurs"].get(i) or {}) if e else {} for i in ids]
    touche = np.array([(f.get("status") or "a") != "a" for f in fiche], bool)
    age = np.arange(T - 1, -1, -1)[:, None] if T else np.zeros((0, 1))
    # Part de matchs commencés quand il était disponible : son vrai statut.
    ok = (N > 0) & ~(absent & (mn == 0))
    w = 0.85 ** age
    prec = np.array([(vue.saison_precedente.get(i) or {}).get("titulaire", 0.0) / 38 for i in ids])
    den = (w * N * ok).sum(0)
    statut = ((w * tit * ok).sum(0) + 1.0 * prec) / (den + 1.0)
    F = {"tt_dispo": statut, "tt_dispo_n": den, "tt_prec": prec}
    # Son statut juste avant sa dernière absence d'au moins un match.
    avant, retour, absences = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n)
    for k in range(n):
        j = np.flatnonzero(N[:, k] > 0)
        a = (absent[j, k] & (mn[j, k] == 0))
        absences[k] = a.sum()
        if a.any():
            d = np.flatnonzero(a)[-1]
            retour[k] = len(j) - 1 - d
            while d >= 0 and a[d]:
                d -= 1
            if d >= 0:
                z = j[max(0, d - 4):d + 1]
                avant[k] = tit[z, k].sum() / N[z, k].sum()
    F["tt_avant_absence"], F["tt_depuis_retour"], F["tt_absences"] = avant, retour, absences
    jours = np.full(n, np.nan)
    if e:
        lim = dates.deadline(vue.saison, vue.gw)
        for k, f in enumerate(fiche):
            m = re.search(r"(?:back|until|return)\D{0,12}(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)",
                          f.get("news") or "")
            if m:
                for an in (lim.year, lim.year + 1):
                    try:
                        q = datetime.strptime(f"{m[1]} {m[2]} {an}", "%d %b %Y").replace(tzinfo=timezone.utc)
                    except ValueError:
                        continue
                    if (q - lim).days > -60:
                        jours[k] = (q - lim).days
                        break
    F["tt_reste"] = jours
    # Concurrence : places du poste dans ce club, rang par statut parmi les disponibles.
    rang, marge, places, vides, neuf = (np.zeros(n) for _ in range(5))
    # Tête d'affiche du club : la part du prix dans son poste.
    dispo = statut * np.where(touche, 0.3, 1.0)
    premiere = np.where(vu.any(0), np.argmax(vu, 0), T) if T else np.zeros(n)
    recent = (T > 3) & (premiere >= T - 3)
    F["tt_nouveau"] = recent.astype(float)
    haut = np.zeros(n)
    for g in np.unique(groupe):
        k = np.flatnonzero(groupe == g)
        nm = (0.85 ** age * N[:, k].max(1, keepdims=True)).sum()
        pl = ((0.85 ** age * tit[:, k]).sum() / nm) if nm else {1: 1, 2: 4, 3: 4, 4: 1.5}[int(g % 10)]
        o = k[np.argsort(-(dispo[k] + 1e-4 * prix[k]), kind="stable")]
        rang[o] = np.arange(len(o))
        cumul = np.cumsum(dispo[o])
        marge[o], places[k] = pl - (cumul - dispo[o]), pl
        vides[k] = (statut[k] * touche[k]).sum() - statut[k] * touche[k]
        for a in k:
            neuf[a] = (recent[k] & (prix[k] >= prix[a]) & (k != a)).sum()
        haut[k] = prix[k] / np.sort(prix[k])[::-1][:3].mean()
    F.update(tt_rang=rang, tt_marge=marge, tt_places=places, tt_rivaux_absents=vides, tt_nouveau_rival=neuf,
             tt_prix_club=haut)
    F["tt_melange"] = np.minimum(1.2, np.maximum(0, marge)) * statut
    F["tt_entre_tot"] = _div((w * ((tit == 0) & (mn > 0) & ok)).sum(0), den)
    F["tt_sorties"] = _div((w * tit * np.clip(90 - mn, 0, 90)).sum(0), (w * tit).sum(0))
    # Le rythme : jours avant et après, matchs des dix prochains jours.
    d0 = dates.deadline(vue.saison, vue.gw)
    try:
        repos = (d0 - dates.deadline(vue.saison, vue.gw - 1)).total_seconds() / 86400
    except KeyError:
        repos = 60.0
    F["tt_repos"] = np.full(n, min(repos, 20.0))
    d = [(d0 - dates.deadline(vue.saison, g)).total_seconds() / 86400 for g in gs]
    F["tt_suivant"] = np.full(n, d[-2] - d[-1] if T > 1 else 7.0)
    F["tt_enchaine"] = np.full(n, float(sum(x < 15 for x in d)))
    return np.column_stack([F[c] for c in NOMS])
