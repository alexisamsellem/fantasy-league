# -*- coding: utf-8 -*-
"""Rejoue un essai contre le système en service réel, sur des parties que personne n'a vues.

    python3 -m recherche.parties_neuves --essai chemin.py                 variations 12 à 35
    python3 -m recherche.parties_neuves --essai chemin.py --variations 0-11   celles du juge

Un essai choisi parmi plusieurs doit une part de son score à la chance de ses 12 parties.
Ici, tout est comme chez le juge (portes fermées, points recomptés à part, même intervalle,
les deux calendriers, partie v de l'un contre partie v de l'autre), sauf les parties.

N'écrit rien au journal et ne nomme aucun champion : tout va dans
data/recherche/parties-neuves/. À lancer une seule fois par essai, sur la version finale :
des parties regardées deux fois ne sont plus neuves. Ne refait pas le test anti-fuite."""

import argparse
import hashlib
import json
import multiprocessing
import re
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from . import juge
from .guichet import JOUABLES

SORTIE = juge.RACINE / "data/recherche/parties-neuves"
NEUVES = (12, 35)
REFERENCE = "en service, réel"


def intervalle(texte):
    a, _, b = texte.partition("-")
    a, b = int(a), int(b or a)
    if not 0 <= a <= b:
        raise argparse.ArgumentTypeError("attendu : 12-35")
    return a, b


def resultat(chemin, variations=NEUVES, voile=False, saisons=JOUABLES, limite=None):
    """Comme `juge.resultat`, pour les parties `variations` (bornes comprises)."""
    if set(saisons) - set(JOUABLES):
        raise PermissionError("saison cachée ou inconnue : " + ", ".join(set(saisons) - set(JOUABLES)))
    source = Path(chemin).read_bytes()
    if re.search(r"""["']xP["']|\.xP\b""", source.decode("utf-8")):
        raise juge.Rejet("fuite", "lit la colonne xP des archives, relevée après les matchs")
    vs = list(range(variations[0], variations[1] + 1))
    empreinte = hashlib.sha256(source).hexdigest()
    cle = hashlib.sha256(json.dumps([empreinte, vs, bool(voile), list(saisons),
                                     juge._empreinte_du_banc()]).encode()).hexdigest()[:24]
    garde = SORTIE / f"cache/{cle}.json"
    if garde.exists():
        r = json.loads(garde.read_text())
        if all((juge.RACINE / f).exists() and juge.sha(juge.RACINE / f) == h for f, h in r["lus"].items()):
            return r
    # La limite du juge vaut pour 12 parties : elle grandit avec leur nombre.
    limite = limite or juge.LIMITE * max(1, len(vs) / juge.PARTIES)
    (SORTIE / "tmp").mkdir(parents=True, exist_ok=True)
    garde.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SORTIE / "tmp") as tmp:
        copie = Path(tmp) / "essai.py"
        copie.write_bytes(source)
        t0 = time.time()
        sorties = juge._lancer([{"essai": str(copie), "saison": s, "parties": vs, "voile": bool(voile),
                                 "cache": f"{tmp}/cache", "sortie": f"{tmp}/{s}.json"} for s in saisons], limite)
        duree = time.time() - t0
    # `juge._noter` compte les parties 0, 1, 2… : on lui donne les nôtres dans l'ordre.
    decisions = {t["saison"]: {str(k): d["parties"][str(v)] for k, v in enumerate(vs)} for t, d in sorties}
    with ProcessPoolExecutor(juge.COEURS, multiprocessing.get_context("spawn")) as ex:
        try:
            notes = dict(ex.map(juge._noter, sorted(decisions.items())))
        except (KeyError, ValueError) as e:
            raise juge.Rejet("planté", f"décision refusée au comptage : {e}") from e
    lus = sorted({f for _, d in sorties for f in d["lus"] if f.startswith("data/recherche/")})
    r = {"essai": empreinte, "voile": bool(voile), "variations": vs, "duree": duree, "saisons": notes,
         "lus": {f: juge.sha(juge.RACINE / f) for f in lus}, "decisions": decisions}
    juge._ecrire(garde, json.dumps(r))
    return r


def mesurer(chemin, variations=NEUVES, saisons=JOUABLES):
    """{calendrier: scores et écart}, essai contre système en service réel."""
    out = {}
    for nom, voile in (("normal", False), ("caché", True)):
        print(f"Calendrier {nom} : parties {variations[0]} à {variations[1]}, l'essai…", flush=True)
        r = resultat(chemin, variations, voile, saisons)
        print("  le système en service…", flush=True)
        ref = resultat(juge.REFERENCES[REFERENCE], variations, voile, saisons)
        e, s = juge.ecart(r, ref), {l["saison"]: len(l["points"]) for l in juge.lignes(r, "x")}
        out[nom] = {"scores": juge.totaux(r), "scores_service": juge.totaux(ref), "contre_reel": e,
                    "journees": s, "duree": round(r["duree"], 1),
                    "tient": e["ecart"] > 0 and e["bas"] > 0 and e["gagnees"] >= juge.SAISONS_A_GAGNER}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="recherche.parties_neuves", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--essai", type=Path, required=True)
    ap.add_argument("--variations", type=intervalle, default=NEUVES, help="bornes comprises, 12-35 par défaut")
    a = ap.parse_args(argv)
    if not a.essai.exists():
        ap.error("--essai : fichier introuvable")
    juge.verifier_gel()
    try:
        # La même file d'attente que le juge : un seul essai calcule à la fois.
        with juge.verrou("calcul", "Un autre essai calcule ; attente."):
            source = juge.sha(a.essai)
            m = mesurer(a.essai, a.variations)
    except juge.Rejet as x:
        print(x.trace, file=sys.stderr)
        print(f"{x.verdict} : {x.raison}")
        return 1
    for nom, c in m.items():
        e = c["contre_reel"]
        print(f"\nCalendrier {nom} : {juge._moyenne(c['scores'])} points par saison, service réel "
              f"{juge._moyenne(c['scores_service'])}")
        print("  " + "  ".join(f"{s} {t:.0f} ({juge._v(t - c['scores_service'][s], 0)})"
                               for s, t in c["scores"].items()))
        print(f"  {juge._ic(e)} par journée, {e['gagnees']}/{e['saisons']} saisons ; règle du juge : "
              + ("tenue" if c["tient"] else "pas tenue"))
    f = SORTIE / f"{a.essai.stem[:40]}-{source[:8]}-v{a.variations[0]}-{a.variations[1]}.json"
    juge._ecrire(f, json.dumps({
        "essai": str(a.essai), "empreinte": source, "variations": list(a.variations),
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "reference": REFERENCE,
        "calendriers": m}, ensure_ascii=False, indent=1) + "\n")
    print(f"\nÉcrit dans {f.relative_to(juge.RACINE)}. Rien au journal.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
