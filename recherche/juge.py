# -*- coding: utf-8 -*-
"""Le juge : une commande, un score, une ligne au journal. Gelé pendant la recherche.

    python3 -m recherche.juge --essai chemin.py --nom "..." --hypothese "..."
    python3 -m recherche.juge --essai chemin.py --brouillon      aperçu, 2 parties par saison
    python3 -m recherche.juge --references                       scores des systèmes en service

Garde un essai s'il bat le champion ACTUEL : moyenne > 0, au moins 4 saisons sur 6, bas de
l'intervalle à 90 % > 0 ; s'il passe le test anti-fuite ; et si son gain moyen survit quand
les journées doubles et blanches sont cachées jusqu'à leur annonce."""

import argparse
import fcntl
import hashlib
import json
import multiprocessing
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np

from simulateur import donnees
from simulateur.classement import comparer
from simulateur.donnees import Saison
from simulateur.partie import Decision, jouer

from .guichet import JOUABLES, SOURCES

# ------------------------------------------------------- réglages officiels ----
PARTIES = 12                 # par saison ; justifié dans rapports/banc-essai.md
PARTIES_BROUILLON = 2
LIMITE = 600                 # secondes, pour jouer les six saisons
SAISONS_A_GAGNER = 4
COEURS = 4

RACINE = Path(__file__).resolve().parent.parent
ICI = RACINE / "recherche"                        # champion, journal, essais archivés
TRAVAIL = RACINE / "data/recherche/juge"          # caches et verrous, hors dépôt
GEL = RACINE / "recherche/gel.json"
REFERENCES = {"en service, réel": RACINE / "recherche/references/service_reel.py",
              "en service, simulateur": RACINE / "recherche/references/service_simulateur.py"}
SUSPECT = {r"\.codes\b|\.noms\b": "identifie les joueurs d'une saison à l'autre",
           r"parquet|model_file|memmap|ctypes": "peut lire un fichier sans passer par le juge",
           r"\bgc\.|inspect|_getframe|sys\.modules|guichet\._|dates\._|marche\._|__globals__":
               "contourne le guichet"}


class Rejet(Exception):
    """L'essai ne peut pas être noté."""

    def __init__(self, verdict, raison, trace=""):
        super().__init__(raison)
        self.verdict, self.raison, self.trace = verdict, raison, trace


def sha(chemin):
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()


# --------------------------------------------------------------- le gel ----

def _fichiers_geles():
    """Tout ce qui compte les points ou ferme les portes."""
    f = [p for p in (RACINE / "simulateur").rglob("*")
         if p.is_file() and "__pycache__" not in p.parts]
    f += [RACINE / "recherche" / n for n in ("juge.py", "bac.py", "guichet.py", "calendrier_cache.py")]
    f += [RACINE / (n.replace(".", "/") + ".py") for n in SOURCES]
    f += [RACINE / "recherche/collecte_commun.py", RACINE / "fpl_advisor/systeme.py", *REFERENCES.values()]
    return sorted(p for p in f if p.exists())


def geler():
    GEL.write_text(json.dumps({str(p.relative_to(RACINE)): sha(p) for p in _fichiers_geles()},
                              indent=1) + "\n")


def verifier_gel():
    """Refuse de noter si le juge, les règles ou les archives ont bougé."""
    attendu = json.loads(GEL.read_text())
    for essai in range(3):               # le simulateur réécrit empreintes.json à l'identique
        vu = {str(p.relative_to(RACINE)): sha(p) for p in _fichiers_geles()}
        changes = sorted(n for n in attendu.keys() | vu.keys() if attendu.get(n) != vu.get(n))
        if not changes:
            break
        time.sleep(0.5)
    else:
        raise SystemExit("Juge gelé : ces fichiers ont changé, rien n'est noté : " + ", ".join(changes))
    connues = json.loads(donnees.EMPREINTES.read_text())
    saisons = (donnees.saison_avant(JOUABLES[0]), *JOUABLES)
    noms = [n for n in connues if n.startswith(saisons)]
    faux = [n for n in noms if sha(RACINE / donnees.DOSSIER / n) != connues[n]]
    if faux or len(noms) != len(saisons) * len(donnees.FICHIERS):
        raise SystemExit("Archives différentes des empreintes : " + (", ".join(faux) or "manquantes"))


def _empreinte_du_banc():
    """Change avec le code qui note ou les données jouées. `juge.py` n'y est pas : il
    ne change pas une partie jouée, et la mise en forme du journal ne doit rien relancer."""
    code = {n: h for n, h in json.loads(GEL.read_text()).items()
            if not n.endswith("juge.py") and "/tests/" not in n and "references/" not in n}
    libs = {n: version(n) for n in ("numpy", "scipy", "scikit-learn", "lightgbm")}
    return hashlib.sha256(json.dumps([code, libs, sys.version], sort_keys=True).encode()).hexdigest()


# ------------------------------------------------------------- les verrous ----

@contextmanager
def verrou(nom, annonce=None):
    TRAVAIL.mkdir(parents=True, exist_ok=True)
    with open(TRAVAIL / f"{nom}.verrou", "w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if annonce:
                print(annonce, flush=True)
            fcntl.flock(f, fcntl.LOCK_EX)
        yield


# --------------------------------------------------------- jouer les parties ----

def _lancer(taches, limite):
    """Un processus par tâche, tous à la fois ; coupe tout à `limite` secondes."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0", LOKY_MAX_CPU_COUNT="1",
               TMPDIR=taches[0]["cache"], **{f"{b}_NUM_THREADS": "1" for b in ("OMP", "OPENBLAS", "MKL")})
    procs, t0 = [], time.time()
    try:
        for t in taches:
            Path(t["cache"]).mkdir(parents=True, exist_ok=True)
            log = open(t["sortie"] + ".log", "w")
            procs.append(subprocess.Popen(
                [sys.executable, "-m", "recherche.bac", json.dumps(t)], cwd=RACINE,
                env=dict(env, TMPDIR=t["cache"]), stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True))
            log.close()
        while any(p.poll() is None for p in procs):
            if time.time() - t0 > limite:
                raise Rejet("trop long", f"coupé à {limite:.0f} s "
                                         f"(charge de la machine : {os.getloadavg()[0]:.1f})")
            if any(p.returncode for p in procs):
                break
            time.sleep(0.1)
    finally:
        for p in procs:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
    sorties = []
    # L'échec d'abord : les autres ont pu être coupés à cause de lui.
    for t, p in sorted(zip(taches, procs), key=lambda x: x[1].returncode <= 0):
        f = Path(t["sortie"])
        d = json.loads(f.read_text()) if f.exists() else {
            "erreur": f"processus arrêté (code {p.returncode})",
            "trace": Path(t["sortie"] + ".log").read_text()[-2000:]}
        if "erreur" in d:
            raise Rejet("fuite" if d.get("fuite") else "planté",
                        f"{t['saison']} : {d['erreur']}"[:400], d.get("trace", ""))
        sorties.append((t, d))
    return sorties


class _Memo(Saison):
    """La vraie saison, dont chaque vue n'est calculée qu'une fois."""

    def vue(self, gw):
        if gw not in self.__dict__.setdefault("_vues", {}):
            self._vues[gw] = super().vue(gw)
        return self._vues[gw]


class _Rejoue:
    nom = "rejoue"

    def __init__(self, decisions):
        self.d = {d["gw"]: Decision(**{k: v for k, v in d.items() if k != "gw"}) for d in decisions}

    def commencer(self, saison):
        pass

    def decider(self, vue, etat):
        return self.d[vue.gw]


def _noter(x):
    """Compte les points dans un processus propre, où l'essai n'a jamais tourné."""
    saison, parties = x
    s = donnees.charger(saison, True)
    s = _Memo(**{c: getattr(s, c) for c in Saison.__dataclass_fields__})
    ps = [jouer(s, _Rejoue(parties[str(v)])) for v in range(len(parties))]
    return saison, {"gws": s.gws, "points": [[j.points - j.cout for j in p.journees] for p in ps],
                    "couts": [sum(j.cout for j in p.journees) for p in ps]}


def resultat(chemin, parties=PARTIES, voile=False, saisons=JOUABLES, limite=LIMITE):
    """{saison: points de chaque partie}, joué ou relu si rien n'a changé."""
    if set(saisons) - set(JOUABLES):
        raise PermissionError("saison cachée ou inconnue : " + ", ".join(set(saisons) - set(JOUABLES)))
    chemin = Path(chemin).resolve()
    if re.search(r"""["']xP["']|\.xP\b""", chemin.read_text(encoding="utf-8")):
        raise Rejet("fuite", "lit la colonne xP des archives, relevée après les matchs")
    cle = hashlib.sha256(json.dumps([sha(chemin), parties, bool(voile), list(saisons),
                                     _empreinte_du_banc()]).encode()).hexdigest()[:24]
    garde = TRAVAIL / f"resultats/{cle}.json"
    if garde.exists():
        r = json.loads(garde.read_text())
        if all((RACINE / f).exists() and sha(RACINE / f) == h for f, h in r["lus"].items()):
            return r
    with tempfile.TemporaryDirectory(dir=_dossier_tmp()) as tmp:
        copie = Path(tmp) / "essai.py"               # le fichier peut changer pendant le calcul
        copie.write_bytes(chemin.read_bytes())
        t0 = time.time()
        sorties = _lancer([{"essai": str(copie), "saison": s, "parties": list(range(parties)),
                            "voile": bool(voile), "cache": f"{tmp}/cache",
                            "sortie": f"{tmp}/{s}.json"} for s in saisons], limite)
        duree = time.time() - t0
    decisions = {t["saison"]: d["parties"] for t, d in sorties}
    with ProcessPoolExecutor(COEURS, multiprocessing.get_context("spawn")) as ex:
        try:
            notes = dict(ex.map(_noter, sorted(decisions.items())))
        except (KeyError, ValueError) as e:          # décision illégale ou journée manquante
            raise Rejet("planté", f"décision refusée au comptage : {e}") from e
    lus = sorted({f for _, d in sorties for f in d["lus"] if f.startswith("data/recherche/")})
    r = {"essai": sha(chemin), "voile": bool(voile), "parties": parties, "duree": duree,
         "cpu": sum(d["cpu"] for _, d in sorties), "saisons": notes,
         "devines": {t["saison"]: d.get("calendriers_devines") for t, d in sorties} if voile else None,
         "lus": {f: sha(RACINE / f) for f in lus}, "decisions": decisions}
    garde.parent.mkdir(parents=True, exist_ok=True)
    _ecrire(garde, json.dumps(r))
    return r


def _dossier_tmp():
    (TRAVAIL / "tmp").mkdir(parents=True, exist_ok=True)
    return TRAVAIL / "tmp"


def _ecrire(chemin, texte):
    tmp = Path(chemin).with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(texte, encoding="utf-8")
    tmp.replace(chemin)


def lignes(r, nom, parties=None):
    """Au format de simulateur.course, pour simulateur.classement.comparer."""
    out = []
    for s, d in r["saisons"].items():
        p = np.mean(d["points"][:parties], axis=0)
        out.append({"saison": s, "methode": nom, "total": float(p.sum()), "points": p.tolist()})
    return out


def ecart(r, ref, parties=None):
    e, b, h, g, n = comparer(lignes(r, "a", parties) + lignes(ref, "b", parties), "a", "b")
    return {"ecart": round(e, 3), "bas": round(b, 3), "haut": round(h, 3), "gagnees": g, "saisons": n}


def totaux(r, parties=None):
    return {l["saison"]: round(l["total"], 1) for l in sorted(lignes(r, "x", parties), key=lambda l: l["saison"])}


# --------------------------------------------------------------- anti-fuite ----

def coupures(chemin, gws):
    """Quatre (saison, journée) tirées du contenu du fichier : une par quart de saison."""
    r = random.Random(sha(chemin))
    saisons = r.sample(sorted(gws), min(4, len(gws)))
    quarts = ((2, 9), (10, 18), (20, 28), (29, 37))
    return [(s, r.choice([g for g in gws[s] if a <= g <= b])) for s, (a, b) in zip(saisons, quarts)]


def antifuite(chemin, r, points=None, sans_facade=False, limite=LIMITE):
    """Rejoue dans des mondes où tout ce qui suit une deadline est faux.

    Chaque monde a son processus et son cache disque vide. On y joue la DERNIÈRE partie,
    seule : si l'essai a gardé quelque chose des parties précédentes, déjà arrivées en
    mai, ses décisions changent aussi. Lève Rejet, ou rend les coupures vérifiées."""
    points = points or coupures(chemin, {s: d["gws"] for s, d in r["saisons"].items()})
    v = r["parties"] - 1
    with tempfile.TemporaryDirectory(dir=_dossier_tmp()) as tmp:
        copie = Path(tmp) / "essai.py"
        copie.write_bytes(Path(chemin).read_bytes())
        base = {"essai": str(copie), "parties": [v], "sans_facade": sans_facade}
        sorties = _lancer([dict(base, saison=s, coupure=g, cache=f"{tmp}/cache{k}",
                                sortie=f"{tmp}/{k}.json") for k, (s, g) in enumerate(points)], limite)
        for t, d in sorties:
            s, g = t["saison"], t["coupure"]
            vrai = [x for x in r["decisions"][s][str(v)] if x["gw"] <= g]
            change = [a["gw"] for a, b in zip(vrai, d["parties"][str(v)]) if a != b]
            if not change:
                continue
            # Avant d'accuser : le même monde, vrai cette fois, redonne-t-il la partie ?
            (_, bis), = _lancer([dict(base, saison=s, cache=f"{tmp}/bis", sortie=f"{tmp}/bis.json")], limite)
            if bis["parties"][str(v)] != r["decisions"][s][str(v)]:
                raise Rejet("fuite", f"{s} partie {v} : rejouée seule, elle change. Hasard sans graine, "
                                     "ou mémoire gardée d'une partie à l'autre")
            raise Rejet("fuite", f"{s} : fausser l'avenir après la deadline de J{g} change la décision "
                                 f"de J{change[0]}")
    return [f"{s} J{g}" for s, g in points]


# --------------------------------------------------------------- le journal ----

def lire_jsonl(nom):
    f = ICI / nom
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l] if f.exists() else []


def ajouter_jsonl(nom, ligne):
    """À appeler sous le verrou « journal »."""
    with open(ICI / nom, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def _v(x, n=2):
    return f"{x:+.{n}f}".replace(".", ",").replace("-", "−")


def _ic(e):
    return f"{_v(e['ecart'])} ({_v(e['bas'])} ; {_v(e['haut'])})" if e else "—"


def _moyenne(t):
    return f"{np.mean(list(t.values())):.0f}" if t else "—"


def ecrire_journal():
    """JOURNAL.md, refait entièrement depuis journal.jsonl."""
    essais, brouillons = lire_jsonl("journal.jsonl"), lire_jsonl("brouillons.jsonl")
    gardes = [e for e in essais if e["verdict"] == "gardé"]
    out = ["# Journal des essais", "",
           "Écrit par `recherche/juge.py`. Ne pas modifier à la main.", "",
           f"**{len(essais)} essais jugés, {len(gardes)} gardé(s), {len(brouillons)} brouillon(s) regardé(s).** "
           "Plus on regarde, plus un essai peut gagner par chance : l'examen final seul tranche.", ""]
    if gardes:
        g = gardes[-1]
        out += [f"**Champion : essai n° {g['numero']}, {g['nom']}**, {_moyenne(g['scores'])} points par saison, "
                f"{_ic(g['contre_reel'])} point par journée contre le système en service réel.", ""]
    else:
        out += ["**Champion : le système en service, tel que les mails l'utilisent (avec les blessés).**", ""]
    out += ["Écarts en points par journée, intervalle à 90 % entre parenthèses. « Calendrier caché » : le "
            "même match quand les journées doubles ne sont montrées qu'à leur annonce.", "",
            "| N° | Essai | Ce qu'on espérait | Points par saison | Contre le champion | Saisons gagnées | "
            "Contre le service réel | Contre le service du simulateur | Calendrier caché | Verdict | Pourquoi |",
            "|" + "---|" * 11]
    p = lambda s: str(s).replace("|", "/").replace("\n", " ")                  # noqa: E731
    for e in essais:
        c = e.get("contre_champion")
        out.append("| " + " | ".join((
            str(e["numero"]), p(e["nom"]), p(e["hypothese"]), _moyenne(e.get("scores")), _ic(c),
            f"{c['gagnees']}/{c['saisons']}" if c else "—", _ic(e.get("contre_reel")),
            _ic(e.get("contre_simulateur")), _ic(e.get("calendrier_cache")),
            f"**{e['verdict']}**" if e["verdict"] == "gardé" else e["verdict"], p(e["raison"]))) + " |")
    out += ["", "## Détail par saison", "", "| N° | " + " | ".join(JOUABLES) + " | Durée |",
            "|" + "---|" * (len(JOUABLES) + 2)]
    for e in essais:
        t = e.get("scores") or {}
        out.append(f"| {e['numero']} | " + " | ".join(f"{t[s]:.0f}" if s in t else "—" for s in JOUABLES)
                   + f" | {e['duree']:.0f} s |")
    _ecrire(ICI / "JOURNAL.md", "\n".join(out) + "\n")


def noter_au_journal(entree, essai):
    """Numéro, archive, ligne, tableau : d'un seul tenant, même à plusieurs."""
    with verrou("journal"):
        numero = max((e["numero"] for e in lire_jsonl("journal.jsonl")), default=0) + 1
        sans_accent = unicodedata.normalize("NFKD", entree["nom"]).encode("ascii", "ignore").decode()
        slug = re.sub(r"[^a-z0-9]+", "-", sans_accent.lower()).strip("-")[:50] or "essai"
        (ICI / "essais").mkdir(exist_ok=True)
        archive = ICI / f"essais/{numero:03d}-{slug}.py"
        with open(archive, "xb") as f:
            f.write(essai)
        entree = {"numero": numero, **entree, "fichier": f"essais/{archive.name}"}
        ajouter_jsonl("journal.jsonl", entree)
        ecrire_journal()
    return entree


# ----------------------------------------------------------------- le verdict ----

def avertissements(source):
    return [f"à relire : {pourquoi}" for motif, pourquoi in SUSPECT.items() if re.search(motif, source)]


def _trancher(e, r, copie, champion, options):
    """Remplit `e` ; lève Rejet à la première règle manquée."""
    parties, saisons = options["parties"], options["saisons"]
    rc = resultat(champion, parties, saisons=saisons)
    refs = {n: resultat(f, parties, saisons=saisons) for n, f in REFERENCES.items()}
    e.update(scores=totaux(r), scores_champion=totaux(rc), contre_champion=ecart(r, rc),
             contre_reel=ecart(r, refs["en service, réel"]),
             contre_simulateur=ecart(r, refs["en service, simulateur"]))
    print("  test anti-fuite…", flush=True)
    t0 = time.time()
    e["anti_fuite"] = antifuite(copie, r, options.get("coupures"))
    e["duree_anti_fuite"] = round(time.time() - t0, 1)
    c = e["contre_champion"]
    manque = []
    if c["ecart"] == 0 and c["haut"] == 0:
        manque.append("mêmes points que le champion")
    elif c["ecart"] <= 0:
        manque.append("fait moins de points que le champion")
    if c["gagnees"] < SAISONS_A_GAGNER:
        manque.append(f"gagne {c['gagnees']} saisons sur {c['saisons']}, il en faut {SAISONS_A_GAGNER}")
    if c["ecart"] > 0 and c["bas"] <= 0:
        manque.append("l'écart peut venir de la chance")
    if not manque or options.get("calendrier_cache"):
        print("  calendrier caché…", flush=True)
        v = resultat(copie, parties, True, saisons)
        e["calendrier_cache"] = ecart(v, resultat(champion, parties, True, saisons))
        e["scores_calendrier_cache"] = totaux(v)
        if e["calendrier_cache"]["ecart"] <= 0:
            manque.append("le gain disparaît quand les journées doubles sont cachées")
    if manque:
        raise Rejet("rejeté", " ; ".join(manque))


def juger(chemin, nom, hypothese, parties=PARTIES, saisons=JOUABLES, **options):
    """Joue, compare, note au journal et, si l'essai gagne, le nomme champion."""
    verifier_gel()
    source = Path(chemin).read_bytes()
    with verrou("calcul", "Un autre essai calcule ; celui-ci attend son tour."), \
            tempfile.TemporaryDirectory(dir=_dossier_tmp()) as tmp:
        # Le verrou est gardé jusqu'à la promotion : le champion ne peut pas changer
        # entre la comparaison et le sacre.
        copie = Path(tmp) / "essai.py"
        copie.write_bytes(source)
        champion = ICI / "champion.py"
        debut = time.time()
        e = {"nom": nom, "hypothese": hypothese,
             "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "empreinte": sha(copie), "champion": sha(champion), "parties": parties}
        trace = ""
        try:
            print(f"« {nom} » : {parties} parties × {len(saisons)} saisons…", flush=True)
            r = resultat(copie, parties, saisons=saisons)
            e["duree_parties"] = round(r["duree"], 1)
            _trancher(e, r, copie, champion, dict(options, parties=parties, saisons=saisons))
            e.update(verdict="gardé", raison="bat le champion sur toutes les règles")
        except Rejet as x:
            e.update(verdict=x.verdict, raison=x.raison)
            trace = x.trace
        e["avertissements"] = avertissements(source.decode("utf-8", "replace"))
        if e["verdict"] == "gardé" and e["avertissements"]:
            e["raison"] += " ; " + " ; ".join(e["avertissements"])
        e["duree"] = round(time.time() - debut, 1)
        e = noter_au_journal(e, source)
        if e["verdict"] == "gardé":
            tmpc = champion.with_suffix(".nouveau")
            shutil.copyfile(copie, tmpc)
            tmpc.replace(champion)
    if trace:
        print(trace, file=sys.stderr)
    return e


def brouillon(chemin, nom, parties=PARTIES_BROUILLON):
    """Aperçu rapide. Pas un essai, mais un regard de plus : il est compté."""
    verifier_gel()
    with verrou("calcul", "Un autre essai calcule ; celui-ci attend son tour."):
        r = resultat(chemin, parties)
        c = ecart(r, resultat(ICI / "champion.py"), parties)
    with verrou("journal"):
        ajouter_jsonl("brouillons.jsonl", {
            "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "nom": nom,
            "empreinte": r["essai"], "scores": totaux(r), "contre_champion": c})
        ecrire_journal()
    return r, c


def main(argv=None):
    ap = argparse.ArgumentParser(prog="recherche.juge", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--essai", type=Path)
    ap.add_argument("--nom")
    ap.add_argument("--hypothese", help="une phrase : ce qui change et pourquoi ça rapporterait")
    ap.add_argument("--brouillon", action="store_true",
                    help=f"aperçu à {PARTIES_BROUILLON} parties, sans verdict ni anti-fuite, compté au journal")
    ap.add_argument("--calendrier-cache", action="store_true",
                    help="joue aussi le calendrier caché, même si l'essai est déjà perdu")
    ap.add_argument("--references", action="store_true", help="scores des systèmes en service")
    ap.add_argument("--journal", action="store_true", help="refait JOURNAL.md")
    ap.add_argument("--geler", action="store_true",
                    help="ORCHESTRATEUR SEULEMENT : accepte l'état actuel du juge comme référence")
    a = ap.parse_args(argv)
    if a.geler:
        geler()
        print(f"{GEL} : {len(json.loads(GEL.read_text()))} fichiers gelés.")
        return 0
    if a.journal:
        with verrou("journal"):
            ecrire_journal()
        return 0
    if a.references:
        verifier_gel()
        with verrou("calcul", "Un autre essai calcule ; attente."):
            for voile in (False, True):
                print("Calendrier caché" if voile else "Calendrier du simulateur")
                for n, f in {**REFERENCES, "champion": ICI / "champion.py"}.items():
                    r = resultat(f, voile=voile)
                    print(f"  {n:<24}{_moyenne(totaux(r)):>6}   " + "  ".join(
                        f"{s} {t:.0f}" for s, t in totaux(r).items())
                        + f"   ({r['duree']:.0f} s, calendriers devinés : {r['devines']})")
        return 0
    if not a.essai or not a.essai.exists():
        ap.error("--essai : fichier introuvable")
    if a.brouillon:
        try:
            r, c = brouillon(a.essai, a.nom or a.essai.stem)
        except Rejet as x:
            print(x.trace, file=sys.stderr)
            print(f"{x.verdict} : {x.raison}")
            return 1
        print(f"Brouillon, {r['parties']} parties : {_moyenne(totaux(r))} points par saison, "
              f"{_ic(c)} par journée contre le champion, {c['gagnees']}/{c['saisons']} saisons "
              f"({r['duree']:.0f} s). Bruité, sans valeur de verdict.")
        return 0
    if not a.nom or not a.hypothese:
        ap.error("--nom et --hypothese sont obligatoires")
    e = juger(a.essai, a.nom, a.hypothese, calendrier_cache=a.calendrier_cache)
    print(f"\nEssai n° {e['numero']}, {e['nom']} : {e['verdict'].upper()}. {e['raison']}.")
    if e.get("scores"):
        print(f"  {_moyenne(e['scores'])} points par saison : "
              + "  ".join(f"{s} {t:.0f}" for s, t in e["scores"].items()))
        for titre, k in (("champion", "contre_champion"), ("service réel", "contre_reel"),
                         ("service du simulateur", "contre_simulateur"),
                         ("champion, calendrier caché", "calendrier_cache")):
            if e.get(k):
                print(f"  contre {titre} : {_ic(e[k])} par journée, {e[k]['gagnees']}/{e[k]['saisons']} saisons")
    for x in e["avertissements"]:
        print("  " + x)
    print(f"  {e['duree']:.0f} s en tout. Archivé : recherche/{e['fichier']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
