# -*- coding: utf-8 -*-
"""Saisons cachées de l'examen final : 2016-17 à 2019-20.

    python3 -m recherche.saisons_cachees        télécharge et reconstruit

`preparer()` remet ces archives incomplètes au format exact que lit
`simulateur.donnees`. `charger(saison, examen=True)` passe ensuite par le
`charger` du simulateur, inchangé : les conventions sont donc les mêmes que
pour 2020-26. Sans `examen=True`, le chargement est refusé.

Rien ici n'affiche un point, un but ou un nom de joueur."""

import csv
import hashlib
import io
import json
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from simulateur import donnees

CACHEES = ("2016-17", "2017-18", "2018-19", "2019-20")
AVANT = "2015-16"                    # absente de l'archive, refaite à part
RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "data/recherche/cachees"
BRUT = DOSSIER / "brut"
EMPREINTES = Path(__file__).with_name("saisons_cachees_empreintes.json")
RESULTATS = "https://www.football-data.co.uk/mmz4281/{}/E0.csv"
NOMS_RESULTATS = {"Man United": "Man Utd", "Tottenham": "Spurs",
                  "Sheffield United": "Sheffield Utd"}
POSTES = {"1": "GK", "2": "DEF", "3": "MID", "4": "FWD"}
# Relevées dès 2016 mais jamais comptées par le jeu avant 2025-26. Les laisser
# ferait croire au simulateur que ces saisons payaient les actions défensives.
DEFENSE = ("clearances_blocks_interceptions", "tackles", "recoveries")
_verrou = threading.Lock()


# ---------------------------------------------------------------- lecture

def lire(chemin):
    b = Path(chemin).read_bytes()
    try:
        t = b.decode("utf-8-sig")
    except UnicodeDecodeError:
        t = b.decode("latin-1")
    return list(csv.DictReader(io.StringIO(t, newline="")))


def _ecrire(chemin, lignes):
    tmp = chemin.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(lignes[0]))
        w.writeheader()
        w.writerows(lignes)
    tmp.replace(chemin)


def _telecharger(url, chemin):
    if not chemin.exists():
        with urllib.request.urlopen(url, timeout=120) as r:
            contenu = r.read()
        if not contenu:
            raise RuntimeError(f"fichier vide : {url}")
        chemin.write_bytes(contenu)


# ---------------------------------------------------------- reconstruction

def renumeroter(gws):
    """{numéro de l'archive: numéro de 1 à 38}. Ne change rien si tout est ≤ 38."""
    gws = sorted(set(gws))
    if gws[-1] <= 38:
        return {g: g for g in gws}
    if len(gws) != 38:
        raise ValueError(f"numérotation inconnue : {len(gws)} journées")
    return {g: k for k, g in enumerate(gws, 1)}


def nettoyer(lignes):
    """(lignes jouées et uniques, comptes). Une ligne sans score est celle d'un
    match reporté : le même match revient plus loin, avec son score."""
    jouees = [r for r in lignes if r["team_h_score"] and r["team_a_score"]]
    fantomes = [r for r in lignes if not (r["team_h_score"] and r["team_a_score"])]
    if {r["fixture"] for r in fantomes} - {r["fixture"] for r in jouees}:
        raise ValueError("match sans score et jamais rejoué")
    vues, out = set(), []
    for r in jouees:
        cle = (r["element"], r["fixture"])
        if cle not in vues:
            vues.add(cle)
            out.append(r)
    return out, {"lignes": len(out), "fantomes": len(fantomes),
                 "doublons": len(jouees) - len(out)}


def calendrier(lignes):
    """Les rencontres, au format de fixtures.csv, tirées des lignes par match.
    Le club à domicile est l'adversaire de ceux qui jouent à l'extérieur."""
    par_match = defaultdict(list)
    for r in lignes:
        par_match[r["fixture"]].append(r)
    out = []
    for f in sorted(par_match, key=int):
        rs = par_match[f]
        dom = {r["opponent_team"] for r in rs if r["was_home"] == "False"}
        ext = {r["opponent_team"] for r in rs if r["was_home"] == "True"}
        reste = {(r["GW"], r["kickoff_time"], r["team_h_score"], r["team_a_score"]) for r in rs}
        if not len(dom) == len(ext) == len(reste) == 1:
            raise ValueError(f"match {f} incohérent dans l'archive")
        gw, heure, bd, be = reste.pop()
        out.append({"id": f, "event": gw, "kickoff_time": heure, "team_h": dom.pop(),
                    "team_a": ext.pop(), "team_h_score": bd, "team_a_score": be})
    return out


def _clubs(saison, brut):
    out = [{"id": r["team"], "name": r["team_name"]}
           for r in lire(brut / "master_team_list.csv") if r["season"] == saison]
    if len(out) != 20:
        raise ValueError(f"{saison} : {len(out)} clubs nommés")
    return out


def reconstruire(saison, brut, sortie):
    """Écrit les quatre fichiers que lit le simulateur, à partir des seuls
    merged_gw, players_raw et master_team_list. Rend des comptes."""
    raw = lire(brut / f"{saison}-players_raw.csv")
    poste = {e["id"]: POSTES[e["element_type"]] for e in raw}
    lignes, n = nettoyer(lire(brut / f"{saison}-merged_gw.csv"))
    num = renumeroter(int(r["GW"]) for r in lignes)
    n["renumerotees"] = sum(a != b for a, b in num.items())
    propres = []
    for r in lignes:
        r = {c: v for c, v in r.items() if c not in DEFENSE and c not in ("team", "xP")}
        r["GW"] = r["round"] = str(num[int(r["GW"])])
        r["position"] = poste[r["element"]]
        propres.append(r)
    _ecrire(sortie / f"{saison}-merged_gw.csv", propres)
    _ecrire(sortie / f"{saison}-players_raw.csv", raw)
    _ecrire(sortie / f"{saison}-fixtures.csv", calendrier(propres))
    _ecrire(sortie / f"{saison}-teams.csv", _clubs(saison, brut))
    return n


# ------------------------------------------------------ la saison 2015-16

def matchs_publics(saison, brut):
    """[(date jj/mm/aa, domicile, extérieur, buts, buts)] de football-data.co.uk."""
    nom = lambda n: NOMS_RESULTATS.get(n, n)                     # noqa: E731
    return [(r["Date"], nom(r["HomeTeam"]), nom(r["AwayTeam"]), int(r["FTHG"]), int(r["FTAG"]))
            for r in lire(brut / f"{saison}-resultats.csv") if r["HomeTeam"]]


def dossier_joueur(e):
    return f"{e['first_name']}_{e['second_name']}"


def _historiques(saison, brut):
    """history.csv de chaque joueur de `saison` : ses saisons passées, telles que
    le jeu les affichait. Rend {code: ligne de 2015/16}, sans rien d'autre."""
    but = brut / f"{saison}-historiques.csv"
    if not but.exists():
        joueurs = lire(brut / f"{saison}-players_raw.csv")
        voulue = donnees.saison_avant(saison).replace("-", "/")

        def _un(e):
            d = urllib.parse.quote(dossier_joueur(e))
            with urllib.request.urlopen(
                    f"{donnees.SOURCE}/{saison}/players/{d}/history.csv", timeout=120) as r:
                b = r.read()
            t = csv.DictReader(b.decode("utf-8", "replace").splitlines())
            return [x for x in t if x["season_name"] == voulue and x["element_code"] == e["code"]]

        def _un_ou_rien(e):
            try:
                return _un(e)
            except urllib.error.HTTPError as err:
                if err.code == 404:             # joueur sans aucune saison passée
                    return None
                raise
        with ThreadPoolExecutor(8) as ex:
            res = list(ex.map(_un_ou_rien, joueurs))
        lignes = [x for r in res if r for x in r]
        _ecrire(but, lignes)
        (brut / f"{saison}-historiques.json").write_text(json.dumps(
            {"joueurs": len(joueurs), "sans_fichier": sum(r is None for r in res),
             "avec_saison_avant": len(lignes)}))
    return {r["element_code"]: r for r in lire(but)}


def refaire_2015(brut, sortie):
    """2015-16 : totaux des joueurs (historique du jeu) et scores des matchs."""
    passe = _historiques("2016-17", brut)
    colonnes = ("minutes", "total_points", "bonus", "goals_scored", "assists")
    _ecrire(sortie / f"{AVANT}-players_raw.csv",
            [{"id": k, "code": c, **{x: r[x] for x in colonnes}}
             for k, (c, r) in enumerate(sorted(passe.items()), 1)])
    ms = matchs_publics(AVANT, brut)
    ids = {n: k for k, n in enumerate(sorted({m[1] for m in ms}), 1)}
    _ecrire(sortie / f"{AVANT}-teams.csv", [{"id": k, "name": n} for n, k in ids.items()])
    # La journée exacte n'est pas lue : seuls les totaux par club servent.
    _ecrire(sortie / f"{AVANT}-fixtures.csv",
            [{"id": k, "event": 1, "team_h": ids[d], "team_a": ids[e],
              "team_h_score": a, "team_a_score": b} for k, (_, d, e, a, b) in enumerate(ms, 1)])
    return {"joueurs_avec_passe": len(passe), "clubs": len(ids), "matchs": len(ms)}


# ------------------------------------------------------------------ entrées

def _fichiers():
    return sorted(p for p in DOSSIER.glob("*.csv") if p.is_file())


def _empreintes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in _fichiers()}


def preparer():
    """Télécharge ce qui manque, reconstruit tout, vérifie les empreintes."""
    BRUT.mkdir(parents=True, exist_ok=True)
    a_faire = [(f"{donnees.SOURCE}/master_team_list.csv", BRUT / "master_team_list.csv")]
    for s in CACHEES:
        a_faire += [(f"{donnees.SOURCE}/{s}/{f}", BRUT / f"{s}-{Path(f).name}")
                    for f in ("gws/merged_gw.csv", "players_raw.csv")]
    a_faire += [(f"{donnees.SOURCE}/{s}/fixtures.csv", BRUT / f"{s}-fixtures.csv")
                for s in ("2018-19", "2019-20")]
    a_faire.append((f"{donnees.SOURCE}/2019-20/teams.csv", BRUT / "2019-20-teams.csv"))
    a_faire += [(RESULTATS.format(s[2:4] + s[5:]), BRUT / f"{s}-resultats.csv")
                for s in (AVANT,) + CACHEES]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda x: _telecharger(*x), a_faire))
    comptes = {AVANT: refaire_2015(BRUT, DOSSIER)}
    for s in CACHEES:
        comptes[s] = reconstruire(s, BRUT, DOSSIER)
    vues = _empreintes()
    if EMPREINTES.exists():
        _comparer(vues)
    else:
        EMPREINTES.write_text(json.dumps(vues, indent=1, sort_keys=True) + "\n")
    return comptes


def _comparer(vues):
    connues = json.loads(EMPREINTES.read_text())
    if vues != connues:
        raise RuntimeError("Saisons cachées différentes de celles contrôlées : " + ", ".join(
            sorted(n for n in set(vues) | set(connues) if vues.get(n) != connues.get(n))))


def charger_depuis(dossier, saison):
    """Le `charger` du simulateur, appliqué à un autre dossier. Rien n'est
    téléchargé et `simulateur/empreintes.json` n'est pas touché."""
    with _verrou:
        avant = donnees.DOSSIER, donnees.telecharger
        donnees.DOSSIER, donnees.telecharger = Path(dossier), lambda *a, **k: None
        try:
            return donnees.charger(saison)
        finally:
            donnees.DOSSIER, donnees.telecharger = avant


def charger(saison, examen=False):
    """Une saison cachée, en `simulateur.donnees.Saison`."""
    if saison not in CACHEES:
        raise ValueError(f"{saison} n'est pas une saison cachée")
    if examen is not True:
        raise PermissionError(
            f"{saison} est cachée jusqu'à l'examen final, passé une seule fois "
            "(docs/superpowers/specs/2026-12-26-examen-2016-2020.md). "
            "Pendant l'examen : charger(saison, examen=True).")
    if not _fichiers():
        raise FileNotFoundError("Lance d'abord : python3 -m recherche.saisons_cachees")
    _comparer(_empreintes())
    return charger_depuis(DOSSIER, saison)


if __name__ == "__main__":
    for nom, comptes in preparer().items():
        print(nom, comptes)
