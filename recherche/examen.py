# -*- coding: utf-8 -*-
"""L'examen final, passé UNE SEULE FOIS sur 2016-17 à 2019-20.

    python3 -m recherche.examen --candidat X.py --repetition
        répétition générale, sur 2020-21 et 2021-22 dépouillées ; autant de fois qu'on veut

    python3 -m recherche.examen --candidat X.py
        vérifie que tout est prêt, ne joue rien, donne la commande exacte de l'examen

    python3 -m recherche.examen --candidat X.py --passer-l-examen "PHRASE"
        l'examen. La phrase contient l'empreinte du candidat.

La règle : docs/superpowers/specs/2026-12-26-examen-2016-2020.md. Candidat contre système en
service, 12 parties par saison, mêmes blessés datés. Réussi si le candidat fait plus de points
en moyenne, gagne au moins 3 saisons sur 4, et si le bas de l'intervalle à 90 % dépasse zéro.

Aucun point n'est compté avant que toutes les parties soient jouées et que le test anti-fuite
soit passé. Le résultat est écrit avant d'être affiché : `examen_resultat.json`, à verser."""

import argparse
import hashlib
import json
import multiprocessing
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from recherche import donnees_examen, juge, salle_examen, saisons_cachees
from recherche.guichet import JOUABLES
from simulateur.classement import comparer
from simulateur.partie import jouer

RACINE = juge.RACINE
RESULTAT = RACINE / "recherche/examen_resultat.json"
TRAVAIL = RACINE / "data/recherche/examen"
REGLE = "docs/superpowers/specs/2026-12-26-examen-2016-2020.md"
SERVICE = juge.REFERENCES["en service, réel"]
SAISONS = saisons_cachees.CACHEES
PARTIES = 12                             # écrit dans la règle
SAISONS_A_GAGNER = 3
# La répétition : une saison sans aucun relevé, comme 2016-17 et 2017-18, et une avec les seuls
# relevés de l'archive, comme 2018-19 et 2019-20.
REPETITION = {
    "2020-21": {"genre": "depouillee", "blesses": False, "calendrier": False, "cotes": True},
    "2021-22": {"genre": "depouillee", "blesses": True, "calendrier": True, "cotes": True}}
# Ce qui doit être versé tel quel dans Git avant l'examen.
CODE = ("simulateur", "fpl_advisor/systeme.py", "recherche/__init__.py", "recherche/references",
        "recherche/gel.json", "recherche/juge.py", "recherche/bac.py", "recherche/guichet.py",
        "recherche/dates.py", "recherche/marche.py", "recherche/collecte_commun.py",
        "recherche/collecte_cotes.py", "recherche/collecte_dates.py", "recherche/calendrier_cache.py",
        "recherche/saisons_cachees.py", "recherche/saisons_cachees_empreintes.json",
        "recherche/donnees_examen.py", "recherche/donnees_examen_empreintes.json",
        "recherche/salle_examen.py", "recherche/examen.py", REGLE)


class Echec(Exception):
    """L'épreuve s'arrête ; le texte ne contient aucun score."""

    def __init__(self, raison, trace=""):
        super().__init__(raison)
        self.trace = trace


# ---------------------------------------------------------------- les verrous ----

def _rel(chemin):
    return os.path.relpath(Path(chemin).resolve(), RACINE)


def _git(*args):
    return subprocess.run(["git", "-C", str(RACINE), *args], capture_output=True, check=False)


def _verse(chemin):
    """(commit, objet) si le fichier est, octet pour octet, celui du dernier commit."""
    rel = _rel(chemin)
    r = _git("show", f"HEAD:{rel}")
    if r.returncode or r.stdout != Path(chemin).read_bytes():
        return None
    return (_git("rev-parse", "HEAD").stdout.decode().strip(),
            _git("rev-parse", f"HEAD:{rel}").stdout.decode().strip())


def _dire(t):
    print(t, flush=True)


def tentatives():
    f = salle_examen.TENTATIVES
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l] if f.exists() else []


def _noter_tentative(ligne):
    with open(salle_examen.TENTATIVES, "a", encoding="utf-8") as f:
        f.write(json.dumps({"date": _maintenant(), **ligne}, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def deja_passe():
    """Pourquoi l'examen ne peut plus être passé, ou None. Effacer le fichier ne suffit pas."""
    if RESULTAT.exists():
        return f"{RESULTAT.name} existe : l'examen a déjà été passé"
    if any(t["etape"] == "fini" for t in tentatives()):
        return f"{salle_examen.TENTATIVES.name} dit que l'examen est allé au bout"
    r = _git("log", "--all", "--format=%h", "--", "recherche/examen_resultat.json")
    if r.returncode:
        return "l'historique Git ne se lit pas"
    if r.stdout.strip():
        return f"un résultat d'examen est dans l'historique Git ({r.stdout.decode().split()[0]})"
    return None


def controles(candidat):
    """[(bon, texte)] : tout ce qui doit être vrai avant d'ouvrir l'examen."""
    out = []
    deja = deja_passe()
    out.append((not deja, deja or "l'examen n'a jamais été passé"))
    v = _verse(candidat)
    out.append((bool(v), f"candidat identique au fichier versé (objet Git {v[1][:12]}, commit {v[0][:12]})" if v
                else "le candidat n'est pas, à l'octet près, un fichier du dernier commit"))
    essais = [e for e in juge.lire_jsonl("journal.jsonl") if e["empreinte"] == juge.sha(candidat)]
    out.append((bool(essais), f"candidat au journal : essai n° {essais[-1]['numero']}, {essais[-1]['verdict']}"
                if essais else "le candidat n'est pas au journal ; la règle dit « la meilleure version du journal »"))
    sale = _git("status", "--porcelain", "--untracked-files=all", "--", *CODE)
    sale = [l[3:] for l in sale.stdout.decode().splitlines()] if not sale.returncode else ["git status échoue"]
    out.append((not sale, "code, règle et empreintes versés" if not sale else "pas versé dans Git : " + ", ".join(sale)))
    if re.search(r"""["']xP["']|\.xP\b""", Path(candidat).read_text(encoding="utf-8")):
        out.append((False, "le candidat lit la colonne xP, interdite"))
    for nom, f in (("juge et archives gelés", juge.verifier_gel),
                   ("saisons cachées conformes à leurs empreintes",
                    lambda: saisons_cachees._comparer(saisons_cachees._empreintes())),
                   ("cotes et blessés datés conformes à leurs empreintes", donnees_examen.verifier)):
        try:
            f()
            out.append((True, nom))
        except (Exception, SystemExit) as e:      # noqa: BLE001 — la raison suffit
            out.append((False, f"{nom} : NON. {e}"))
    return out


def phrase(candidat):
    return salle_examen.PHRASE.format(juge.sha(candidat)[:12])


# --------------------------------------------------------------- les parties ----

def _calculer(taches, coeurs, dire=_dire):
    """Un processus par tâche, `coeurs` à la fois. Au premier échec, tout s'arrête."""
    attente, encours, sorties, t0 = list(enumerate(taches)), {}, [None] * len(taches), time.time()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0", LOKY_MAX_CPU_COUNT="1",
               **{f"{b}_NUM_THREADS": "1" for b in ("OMP", "OPENBLAS", "MKL")})
    try:
        while attente or encours:
            while attente and len(encours) < coeurs:
                k, t = attente.pop(0)
                Path(t["cache"]).mkdir(parents=True, exist_ok=True)
                # Ce que le fichier imprime n'est pas gardé : cela pourrait être une donnée.
                encours[k] = (time.time(), subprocess.Popen(
                    [sys.executable, "-m", "recherche.salle_examen", json.dumps(t)], cwd=RACINE,
                    env=dict(env, TMPDIR=t["cache"]), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    start_new_session=True))
            for k, (debut, p) in list(encours.items()):
                if p.poll() is None:
                    continue
                del encours[k]
                t, f = taches[k], Path(taches[k]["sortie"])
                d = json.loads(f.read_text()) if f.exists() else {
                    "erreur": f"processus arrêté sans un mot (code {p.returncode} ; −9 : mémoire ?)"}
                if "erreur" in d or p.returncode:
                    raise Echec(f"{t['nom']} : {'FUITE, ' if d.get('fuite') else ''}{d.get('erreur')}",
                                d.get("trace", ""))
                sorties[k] = d
                fini = len(taches) - len(attente) - len(encours)
                dire(f"  [{fini}/{len(taches)}] {t['nom']} : joué en {time.time() - debut:.0f} s "
                     f"({d['memoire'] / 2**30:.1f} Go), {time.time() - t0:.0f} s en tout")
            time.sleep(0.1)
    finally:
        for _, p in encours.values():
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
    return sorties


def _anti_fuite(base, sources, gws, decisions, parties, tmp, coeurs, dire):
    """Le test du juge (`juge.antifuite`) : l'avenir faussé ne doit rien changer avant lui.
    Une coupure par quart de saison, un monde par processus, cache vide, dernière partie seule."""
    v = parties - 1
    points = juge.coupures(base["essai"], gws)
    taches = [dict(base, nom=f"anti-fuite, {s} J{g}", saison=s, source=sources[s], parties=[v], coupure=g,
                   cache=f"{tmp}/monde{k}", sortie=f"{tmp}/monde{k}.json") for k, (s, g) in enumerate(points)]
    for (s, g), d in zip(points, _calculer(taches, coeurs, dire)):
        vrai = [x for x in decisions[s][str(v)] if x["gw"] <= g]
        change = [a["gw"] for a, b in zip(vrai, d["parties"][str(v)]) if a != b]
        if not change:
            continue
        bis, = _calculer([dict(base, nom=f"vérification, {s}", saison=s, source=sources[s], parties=[v],
                               cache=f"{tmp}/bis", sortie=f"{tmp}/bis.json")], 1, dire)
        if bis["parties"][str(v)] != decisions[s][str(v)]:
            raise Echec(f"{s} : la partie {v} rejouée seule change. Hasard sans graine, mémoire gardée d'une "
                        "partie à l'autre, ou calcul coupé par le temps sur une machine chargée")
        raise Echec(f"FUITE, {s} : fausser l'avenir après la deadline de J{g} change la décision de J{change[0]}")
    return [f"{s} J{g}" for s, g in points]


def _compter(x):
    """Compte une saison dans un processus propre. Rend les points, ou une erreur masquée."""
    saison, source, permis, parties = x
    try:
        s = salle_examen.charger(saison, source, permis)
        s = juge._Memo(**{c: getattr(s, c) for c in juge.Saison.__dataclass_fields__})
        ps = [jouer(s, juge._Rejoue(parties[str(v)])) for v in range(len(parties))]
        return {"gws": s.gws, "points": [[j.points - j.cout for j in p.journees] for p in ps],
                "couts": [sum(j.cout for j in p.journees) for p in ps]}
    except Exception as e:                        # noqa: BLE001 — masquée
        erreur, trace = salle_examen.decrire(e)
        return {"erreur": erreur, "trace": trace}


def epreuve(candidat, service, sources, parties=PARTIES, coeurs=juge.COEURS, permis=None,
            exclure=(), dire=_dire):
    """Joue tout, cherche les fuites, puis seulement compte. `candidat`, `service` : octets.

    Le même chemin pour l'examen et sa répétition ; seule change la source des saisons."""
    saisons, t0 = sorted(sources), time.time()
    apprendre = [s for s in JOUABLES if s not in exclure]
    TRAVAIL.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TRAVAIL, prefix="tmp-") as tmp:
        sources = {s: dict(sources[s]) for s in saisons}
        for s, source in sources.items():
            if source["genre"] == "depouillee":
                source["dossier"] = f"{tmp}/saisons/{s}"
                salle_examen.depouiller(s, source["dossier"])
        bases = {}
        for nom, octets in (("candidat", candidat), ("service", service)):
            f = Path(tmp) / f"{nom}.py"
            f.write_bytes(octets + (_sans_saisons(exclure) if exclure else b""))
            bases[nom] = {"essai": str(f), "permis": permis, "apprendre": apprendre}
        dire(f"{parties} parties × {len(saisons)} saisons × 2 systèmes, {coeurs} calcul(s) à la fois. "
             "Aucun score avant la fin.")
        taches = [dict(b, nom=f"{nom}, {s}", saison=s, source=sources[s], parties=list(range(parties)),
                       cache=f"{tmp}/cache-{nom}", sortie=f"{tmp}/{nom}-{s}.json")
                  for nom, b in bases.items() for s in saisons]
        sorties = _calculer(taches, coeurs, dire)
        decisions = {nom: {} for nom in bases}
        for (nom, s), d in zip(((n, s) for n in bases for s in saisons), sorties):
            decisions[nom][s] = d["parties"]
        dire("Test anti-fuite du candidat…")
        gws = {s: [d["gw"] for d in p["0"]] for s, p in decisions["candidat"].items()}
        fuites = _anti_fuite(bases["candidat"], sources, gws, decisions["candidat"], parties, tmp, coeurs, dire)
        dire("Tout est joué. Comptage…")
        cles = [(nom, s) for nom in bases for s in saisons]
        with ProcessPoolExecutor(coeurs, multiprocessing.get_context("spawn")) as ex:
            notes = list(ex.map(_compter, [(s, sources[s], permis, decisions[n][s]) for n, s in cles]))
    for (nom, s), n in zip(cles, notes):
        if "erreur" in n:
            raise Echec(f"comptage, {nom}, {s} : {n['erreur']}", n["trace"])
    resultats = {nom: {"saisons": {s: n for (m, s), n in zip(cles, notes) if m == nom}} for nom in bases}
    return {**bilan(resultats["candidat"], resultats["service"]), "anti_fuite": fuites,
            "parties": parties, "duree": round(time.time() - t0), "cpu": round(sum(d["cpu"] for d in sorties)),
            "memoire_max": max(d["memoire"] for d in sorties), "decisions": decisions}


def _sans_saisons(exclure):
    """Ajouté au bout des deux copies, en répétition : ne pas apprendre des saisons rejouées.
    Si un fichier ne s'en sert pas, le guichet refuse ces saisons et la répétition le dit."""
    return ("\n\nSAISONS_ENTRAINEMENT = tuple(s for s in SAISONS_ENTRAINEMENT "
            f"if s not in {tuple(exclure)!r})\n").encode()


# ------------------------------------------------------------------ le verdict ----

def bilan(candidat, service):
    """La règle, et rien d'autre. Même calcul que le juge : moyenne des parties, journée par
    journée, puis `simulateur.classement.comparer`, toutes saisons réunies, sans arrondi."""
    lignes = juge.lignes(candidat, "candidat") + juge.lignes(service, "service")
    e, bas, haut, gagnees, n = comparer(lignes, "candidat", "service")
    tot = {m: {l["saison"]: l["total"] for l in lignes if l["methode"] == m} for m in ("candidat", "service")}
    if not n == len(tot["candidat"]) == len(tot["service"]):
        raise Echec("saisons manquantes au comptage")
    moyenne = {m: sum(t.values()) / n for m, t in tot.items()}
    a_gagner = SAISONS_A_GAGNER if n == len(SAISONS) else n
    regles = {"plus de points en moyenne": moyenne["candidat"] > moyenne["service"],
              f"au moins {a_gagner} saisons sur {n}": gagnees >= a_gagner,
              "bas de l'intervalle à 90 % au-dessus de zéro": bas > 0}
    return {"scores": tot, "moyenne": moyenne, "par_journee": {"ecart": e, "bas": bas, "haut": haut},
            "saisons_gagnees": gagnees, "saisons": n, "regles": regles, "reussi": all(regles.values()),
            "points_par_journee": {m: {l["saison"]: l["points"] for l in lignes if l["methode"] == m}
                                   for m in tot},
            "totaux_par_partie": {m: {s: [sum(p) for p in d["points"]] for s, d in r["saisons"].items()}
                                  for m, r in (("candidat", candidat), ("service", service))}}


def texte(b, titre):
    f = lambda x, n=2: f"{x:+.{n}f}".replace(".", ",").replace("-", "−")         # noqa: E731
    out = ["", titre, "", f"{'':<10}{'candidat':>10}{'service':>10}{'écart':>8}"]
    for s in sorted(b["scores"]["candidat"]):
        c, r = b["scores"]["candidat"][s], b["scores"]["service"][s]
        out.append(f"{s:<10}{c:>10.0f}{r:>10.0f}{f(c - r, 0):>8}")
    c, r, p = b["moyenne"]["candidat"], b["moyenne"]["service"], b["par_journee"]
    out += [f"{'moyenne':<10}{c:>10.0f}{r:>10.0f}{f(c - r, 0):>8}", "",
            f"Par journée : {f(p['ecart'])} ({f(p['bas'])} ; {f(p['haut'])}), "
            f"{b['saisons_gagnees']}/{b['saisons']} saisons gagnées.", ""]
    out += [f"  {'oui' if v else 'NON'}  {k}" for k, v in b["regles"].items()]
    return "\n".join(out)


# --------------------------------------------------------------------- les modes ----

def _maintenant():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _identite(candidat):
    v = _verse(candidat)
    return {"date": _maintenant(), "candidat": _rel(candidat),
            "empreinte": juge.sha(candidat), "commit": v and v[0], "objet_git": v and v[1],
            "service": _rel(SERVICE), "empreinte_service": juge.sha(SERVICE),
            "empreinte_regle": juge.sha(RACINE / REGLE),
            "versions": {"python": sys.version.split()[0],
                         **{n: version(n) for n in ("numpy", "scipy", "scikit-learn", "lightgbm")}}}


def _garder_decisions(b, nom):
    """Hors dépôt : de quoi relire l'épreuve sans la rejouer."""
    f = TRAVAIL / f"decisions/{nom}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(b.pop("decisions")))


def repeter(candidat, coeurs, parties=PARTIES):
    for bon, t in controles(candidat):
        print(f"  {'ok ' if bon else 'à régler avant l examen :'} {t}")
    ident = _identite(candidat)
    b = epreuve(Path(candidat).read_bytes(), SERVICE.read_bytes(), REPETITION, parties, coeurs,
                exclure=tuple(REPETITION))
    nom = f"repetition-{ident['empreinte'][:8]}-{parties}"
    _garder_decisions(b, nom)
    juge._ecrire(TRAVAIL / f"{nom}.json", json.dumps({**ident, **b}, ensure_ascii=False, indent=1) + "\n")
    print(texte(b, "RÉPÉTITION, sur des saisons déjà connues. Ce n'est pas un résultat."))
    print(f"\nAllée au bout en {b['duree']} s ({b['cpu']} s de calcul pour les parties, "
          f"{b['memoire_max'] / 2**30:.1f} Go par processus au plus). Anti-fuite : {', '.join(b['anti_fuite'])}.")
    return 0


def passer(candidat, dite, coeurs, corrige=None):
    """L'examen. Tout ce qui peut le refuser le refuse avant qu'une saison soit ouverte."""
    if dite != phrase(candidat):
        raise SystemExit("Phrase inexacte : rien n'est joué. Sans --passer-l-examen, la commande vérifie tout "
                         "et donne la phrase.")
    signal.signal(signal.SIGTERM, lambda *a: sys.exit("arrêté"))
    # La file du juge : personne d'autre ne calcule pendant l'examen.
    with juge.verrou("calcul", "Un essai calcule ; l'examen attend son tour."):
        manque = [t for bon, t in controles(candidat) if not bon]
        if manque:
            raise SystemExit("Examen refusé, rien n'est joué :\n  " + "\n  ".join(manque))
        avant = tentatives()
        if avant and not corrige:
            raise SystemExit(f"Une tentative du {avant[-1]['date']} n'est pas allée au bout. Pour relancer, dire ce "
                             "qui a été corrigé : --apres-plantage \"…\", et le noter aussi dans la règle.")
        ident = _identite(candidat)
        permis = {"candidat": ident["empreinte"], "phrase": dite}
        octets = Path(candidat).read_bytes()
        _noter_tentative({"etape": "ouvert", "candidat": ident["empreinte"], "commit": ident["commit"],
                          **({"corrige": corrige} if corrige else {})})
        try:
            b = epreuve(octets, SERVICE.read_bytes(), {s: {"genre": "cachee"} for s in SAISONS},
                        PARTIES, coeurs, permis)
            _garder_decisions(b, f"examen-{ident['empreinte'][:8]}")
            juge._ecrire(RESULTAT, json.dumps({**ident, "tentatives": sum(x["etape"] == "ouvert" for x in tentatives()), **b},
                                              ensure_ascii=False, indent=1) + "\n")
        except BaseException as e:                # noqa: BLE001 — jamais de donnée à l'écran
            raison, trace = ((str(e), e.trace) if isinstance(e, Echec) else salle_examen.decrire(e))
            _noter_tentative({"etape": "planté", "raison": raison})
            print(f"\nL'examen s'est arrêté avant tout score.\n  {raison}\n{trace}\n\nCorriger, noter le plantage "
                  f"dans {REGLE}, verser, puis relancer avec --apres-plantage.")
            return 1
        _noter_tentative({"etape": "fini", "candidat": ident["empreinte"]})
    print(texte(b, "EXAMEN FINAL, 2016-17 à 2019-20"))
    print("\n" + ("RÉUSSI." if b["reussi"] else "ÉCHOUÉ : rien n'est branché sur les mails."))
    print(f"\nÀ verser maintenant : {_rel(RESULTAT)}, "
          f"{_rel(salle_examen.TENTATIVES)} et la section « Résultat » de {REGLE}.")
    return 0


def preparer(candidat):
    tout = controles(candidat)
    for bon, t in tout:
        print(f"  {'ok ' if bon else 'NON'} {t}")
    for t in juge.avertissements(Path(candidat).read_text(encoding="utf-8")):
        print(f"  {t}")
    champion = juge.sha(juge.ICI / "champion.py") == juge.sha(candidat)
    print(f"  {'ok ' if champion else '!! '} le candidat {'est' if champion else 'N EST PAS'} le champion actuel")
    if not all(bon for bon, _ in tout):
        print("\nPas prêt. Rien n'a été joué.")
        return 1
    print("\nPrêt. Rien n'a été joué. L'examen ne se passe qu'une fois ; pour le passer :\n\n"
          f"  python3 -m recherche.examen --candidat {candidat} --passer-l-examen \"{phrase(candidat)}\"")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="recherche.examen", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--candidat", type=Path, required=True)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--repetition", action="store_true", help="saisons connues, dépouillées")
    mode.add_argument("--passer-l-examen", metavar="PHRASE", help="le vrai, une seule fois")
    ap.add_argument("--apres-plantage", metavar="CORRECTION", help="ce qui a été corrigé depuis le plantage")
    ap.add_argument("--coeurs", type=int, default=juge.COEURS, help="calculs en même temps")
    a = ap.parse_args(argv)
    if not a.candidat.is_file():
        ap.error("--candidat : fichier introuvable")
    if a.coeurs < 1:
        ap.error("--coeurs : au moins 1")
    if a.passer_l_examen is not None:
        return passer(a.candidat, a.passer_l_examen, a.coeurs, a.apres_plantage)
    if a.apres_plantage:
        ap.error("--apres-plantage ne va qu'avec --passer-l-examen")
    if not a.repetition:
        return preparer(a.candidat)
    try:
        return repeter(a.candidat, a.coeurs)
    except Echec as e:
        print(f"\nLa répétition s'est arrêtée : {e}\n{e.trace}")
        return 1


if __name__ == "__main__":
    # Par le module importé et non `__main__` : les processus de comptage le retrouvent.
    from recherche import examen
    sys.exit(examen.main())
