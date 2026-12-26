# -*- coding: utf-8 -*-
"""Refait data/recherche/dates/ : ce qu'on savait avant chaque deadline FPL.

    python -m recherche.collecte_dates [--clones DOSSIER] [--saisons 2020-21 ...]

Trois dépôts Git publics, clonés nus et sans contenus (blobs pris à la demande) :
- Randdalf/fplcache : réponse brute de l'API quatre fois par jour depuis le
  18/04/2021 (joueurs, deadlines officielles ; pas le calendrier) ;
- vaastav/Fantasy-Premier-League : chaque version de players_raw.csv et fixtures.csv ;
- sertalpbilal/fpl_optimized (branche webpage) : joueurs et calendrier de l'API,
  plusieurs fois par jour depuis le 29/10/2020.

Instant retenu = la plus tardive des dates disponibles (auteur, commit, nom de
fichier) : les données ne peuvent pas être plus récentes. Seules les saisons
2020-21 à 2025-26 sont demandées ; rien de 2016-17 à 2019-20 n'est ouvert."""

import argparse
import csv
import gzip
import io
import json
import lzma
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from recherche.dates import AVANCE_MAIL, CHAMPS, DOSSIER, SAISONS

DEPOTS = {"vaastav": "https://github.com/vaastav/Fantasy-Premier-League",
          "fplcache": "https://github.com/Randdalf/fplcache",
          "optimized": "https://github.com/sertalpbilal/fpl_optimized"}
ARCHIVES = Path("data/archives-fpl")
ENTIERS = {"id", "code", "team", "element_type", "now_cost", "transfers_in_event",
           "transfers_out_event", "penalties_order", "direct_freekicks_order",
           "corners_and_indirect_freekicks_order", "chance_of_playing_next_round",
           "chance_of_playing_this_round"}
AVANCES = (0, AVANCE_MAIL)                # heures : la deadline et le mail principal
REELS = {"selected_by_percent", "ep_next", "ep_this"}


class Depot:
    def __init__(self, nom, dossier):
        self.chemin = dossier / f"{nom}.git"
        if not self.chemin.exists():
            dossier.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none",
                            DEPOTS[nom], str(self.chemin)], check=True)

    def git(self, *args, entree=None):
        return subprocess.run(["git", "-C", str(self.chemin), *args], check=True,
                              input=entree, stdout=subprocess.PIPE).stdout

    def historique(self, chemin):
        """[(instant, commit)] des versions d'un fichier, la plus ancienne d'abord."""
        t = self.git("log", "--full-history", "--format=%H %at %ct", "--", chemin).decode()
        out = []
        for ligne in t.splitlines():
            h, a, c = ligne.split()
            out.append((max(int(a), int(c)), h))
        return sorted(out)

    def objets(self, commit, chemin):
        """{chemin: objet} des fichiers sous `chemin` à ce commit."""
        t = self.git("ls-tree", "-r", "-z", commit, "--", chemin).decode()
        return {l.split("\t")[1]: l.split()[2] for l in t.split("\0") if l}

    def resoudre(self, versions):
        """Objets de [(commit, chemin)], sans en télécharger le contenu."""
        t = self.git("rev-parse", *[f"{h}:{c}" for h, c in versions]).decode()
        return t.split()

    def lire(self, objets):
        """{objet: contenu}, téléchargés par paquets."""
        objets = sorted(set(objets))
        # Demander un objet absent à Git le télécharge un par un : on lit donc la
        # liste des objets locaux, puis on prend tous les manquants par paquets.
        locaux = set(self.git("cat-file", "--batch-all-objects", "--unordered",
                              "--batch-check=%(objectname)").decode().split())
        manque = [o for o in objets if o not in locaux]
        for k in range(0, len(manque), 200):
            self.git("-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "origin",
                     "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "--stdin",
                     entree="\n".join(manque[k:k + 200]).encode() + b"\n")
        brut = self.git("cat-file", "--batch", entree="\n".join(objets).encode() + b"\n")
        out, p = {}, 0
        for o in objets:
            fin = brut.index(b"\n", p)
            n = int(brut[p:fin].split()[2])
            out[o], p = brut[fin + 1:fin + 1 + n], fin + n + 2
        return out


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def secondes(texte):
    d = datetime.fromisoformat(texte.replace("Z", "+00:00"))
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def lignes(octets):
    return list(csv.DictReader(io.StringIO(octets.decode("utf-8"))))


def joueur(e):
    """Les champs utiles, None quand l'information est vide ou absente."""
    out = []
    for c in CHAMPS:
        v = e.get(c)
        if v in (None, "", "None"):
            v = None
        elif c in ENTIERS:
            v = int(float(v))
        elif c in REELS:
            v = float(v)
        out.append(v)
    return out


def etat(t, source, ref, elements):
    return {"instant": iso(t), "source": source, "ref": ref,
            "joueurs": [joueur(e) for e in elements
                        if int(float(e["element_type"])) <= 4]}     # sans les entraîneurs


def deadlines_calculees(saison):
    """Premier coup d'envoi de la journée moins 90 minutes."""
    d = {}
    for f in lignes((ARCHIVES / f"{saison}-fixtures.csv").read_bytes()):
        if f["event"] and f["kickoff_time"]:
            d.setdefault(int(float(f["event"])), []).append(secondes(f["kickoff_time"]))
    return {g: min(v) - 5400 for g, v in d.items()}


def instants_cache(depot):
    """[(instant, chemin, objet)] de fplcache ; écart nom de fichier / commit vérifié."""
    arbre = depot.objets("HEAD", "cache")
    vus, t = {}, None
    for l in depot.git("log", "--diff-filter=A", "--no-renames", "--format=@%at %ct",
                       "--name-only", "--", "cache").decode().splitlines():
        if l.startswith("@"):
            t = max(map(int, l[1:].split()))
        elif l:
            vus[l] = t                      # finit par la plus ancienne apparition
    out = []
    for chemin, objet in arbre.items():
        m = re.fullmatch(r"cache/(\d+)/(\d+)/(\d+)/(\d\d)(\d\d)\.json\.xz", chemin)
        nom = datetime(*map(int, m.groups()), tzinfo=timezone.utc).timestamp()
        out.append((max(nom, vus[chemin]), chemin, objet, vus[chemin] - nom))
    return sorted(out)


def calendrier(octets):
    cal, sans = {}, []
    for f in lignes(octets):
        paire = [int(f["team_h"]), int(f["team_a"])]
        if f["event"]:
            cal.setdefault(int(float(f["event"])), []).append(paire)
        else:
            sans.append(paire)
    return cal, sans


def versions_optimized(depot, saison, fichier):
    """[(instant, commit, chemin)] des element.csv ou fixture.csv publiés par le site."""
    motif = f":(glob)data/{saison}/**/input/{fichier}.csv"
    out, tete = {}, None
    for l in depot.git("log", "webpage", "--diff-filter=AM", "--no-renames", "--name-only",
                       "--format=@%H %at %ct", "--", motif).decode().splitlines():
        if l.startswith("@"):
            h, a, c = l[1:].split()
            tete = (max(int(a), int(c)), h)
        elif l:                             # dossier du jour le plus récent du commit
            jour = l.split("/")[3]
            if tete not in out or jour > out[tete].split("/")[3]:
                out[tete] = l
    return sorted((t, h, l) for (t, h), l in out.items())


def ecrire(nom, objet):
    DOSSIER.mkdir(parents=True, exist_ok=True)
    with open(DOSSIER / nom, "wb") as fh, gzip.GzipFile(fileobj=fh, mode="wb", mtime=0) as z:
        z.write(json.dumps(objet, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")).encode())


def collecter(saison, depots, cache, bilan):
    """Écrit les états et les calendriers datés d'une saison ; renvoie ses deadlines."""
    calc = deadlines_calculees(saison)
    # Deadlines officielles : dernière réponse de l'API après la dernière journée.
    fin = max(calc.values())
    apres = [c for c in cache if fin < c[0] < fin + 30 * 86400]
    x = json.loads(lzma.decompress(depots["fplcache"].lire([apres[0][2]])[apres[0][2]]))
    off = {e["id"]: secondes(e["deadline_time"]) for e in x["events"]}
    ecarts = {g: round((off[g] - calc[g]) / 60) for g in off if g in calc and off[g] != calc[g]}
    bilan["deadlines"] = {"ecarts_minutes": ecarts, "sans_match": sorted(set(off) - set(calc))}
    # À l'écart, la plus précoce est la seule sûre.
    limites = {g: min(off[g], calc.get(g, off[g])) for g in off}

    coupes = {(g, a): l - a * 3600 for g, l in limites.items() for a in AVANCES}

    choix = {}
    for cle, limite in coupes.items():
        avant = [c for c in cache if c[0] < limite]
        if avant and limite - avant[-1][0] < 14 * 86400:
            choix[cle] = avant[-1]
    contenus = depots["fplcache"].lire([c[2] for c in choix.values()])
    etats, vus, faux = [], set(), []
    for (g, a), (t, chemin, objet, _) in sorted(choix.items()):
        x = json.loads(lzma.decompress(contenus[objet]))
        suivante = [e["id"] for e in x["events"] if e["is_next"]]
        if suivante != [g]:
            faux.append((g, a, suivante, iso(t)))
        if abs(secondes(x["events"][0]["deadline_time"]) - off[1]) > 60 * 86400:
            continue                        # l'API servait encore l'ancienne saison
        if chemin not in vus:
            vus.add(chemin)
            etats.append({**etat(t, "fplcache", chemin, x["elements"]),
                          "deadlines": {e["id"]: e["deadline_time"] for e in x["events"]}})
    bilan["fplcache_journee_suivante_differente"] = faux

    v = depots["vaastav"]
    cals = []
    for fichier in ("players_raw", "fixtures"):
        chemin = f"data/{saison}/{fichier}.csv"
        versions = [(t, h, v.objets(h, chemin).get(chemin)) for t, h in v.historique(chemin)]
        versions = [w for w in versions if w[2]]
        contenus = v.lire([w[2] for w in versions])
        vus = set()
        for t, h, o in versions:
            if o in vus:                    # contenu déjà vu : la première date suffit
                continue
            vus.add(o)
            if fichier == "players_raw":
                etats.append(etat(t, "vaastav", h, lignes(contenus[o])))
            else:
                cal, sans = calendrier(contenus[o])
                cals.append({"instant": iso(t), "source": "vaastav", "ref": h,
                             "matchs": cal, "sans_date": sans})
    # Calendriers du site : chaque changement, et la dernière version avant chaque
    # coupe (pour que l'âge soit celui de la dernière vérification).
    o = depots["optimized"]
    versions = versions_optimized(o, saison, "fixture")
    objets = o.resoudre([(h, l) for _, h, l in versions])
    contenus = o.lire(objets)
    utiles = {max((v[0] for v in versions if v[0] < l), default=None)
              for l in coupes.values()}
    avant = None
    for (t, h, l), objet in zip(versions, objets):
        cal, sans = calendrier(contenus[objet])
        if (cal, sans) != avant or t in utiles:
            cals.append({"instant": iso(t), "source": "optimized", "ref": h,
                         "matchs": cal, "sans_date": sans})
        avant = (cal, sans)
    # Joueurs du site : seulement là où fplcache n'existait pas encore.
    versions = versions_optimized(o, saison, "element")
    manque = [max((v for v in versions if v[0] < l), default=None)
              for cle, l in coupes.items() if cle not in choix]
    manque = sorted({v for v in manque if v})
    if manque:
        objets = o.resoudre([(h, l) for _, h, l in manque])
        contenus = o.lire(objets)
        etats += [etat(t, "optimized", h, lignes(contenus[objet]))
                  for (t, h, _), objet in zip(manque, objets)]
    etats.sort(key=lambda e: e["instant"])
    cals.sort(key=lambda e: e["instant"])
    # Plausibilité : aucune nouvelle ne peut être plus récente que son instantané.
    i = CHAMPS.index("news_added")
    bilan["nouvelles_du_futur"] = [
        (e["source"], e["instant"], j[i]) for e in etats for j in e["joueurs"]
        if j[i] and secondes(j[i]) > secondes(e["instant"])]
    bilan["instantanes"] = dict(Counter(e["source"] for e in etats))
    bilan["calendriers"] = dict(Counter(c["source"] for c in cals))
    bilan["matchs_par_calendrier"] = dict(Counter(
        sum(map(len, c["matchs"].values())) + len(c["sans_date"]) for c in cals))
    ecrire(f"etats-{saison}.json.gz", etats)
    ecrire(f"calendriers-{saison}.json.gz", cals)
    return {g: iso(t) for g, t in sorted(limites.items())}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--clones", type=Path, default=DOSSIER / "clones")
    p.add_argument("--saisons", nargs="+", default=list(SAISONS), choices=SAISONS)
    a = p.parse_args()
    depots = {n: Depot(n, a.clones) for n in DEPOTS}
    cache = instants_cache(depots["fplcache"])
    ecarts = sorted(c[3] for c in cache)
    print("fplcache : commit moins nom de fichier, en secondes : min "
          f"{ecarts[0]:.0f}, médiane {ecarts[len(ecarts) // 2]:.0f}, max {ecarts[-1]:.0f}")
    f = DOSSIER / "deadlines.json"
    deadlines = json.loads(f.read_text()) if f.exists() else {}
    for s in a.saisons:
        bilan = {}
        deadlines[s] = collecter(s, depots, cache, bilan)
        print(s, json.dumps(bilan, ensure_ascii=False), flush=True)
    f.write_text(json.dumps(deadlines, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
