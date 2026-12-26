# -*- coding: utf-8 -*-
"""La seule porte par laquelle un essai atteint des données. Fait partie du juge : gelé.

Pour un essai :

    guichet.charger("2022-23")                une AUTRE saison entière, pour s'entraîner
    guichet.par_saison(f, saisons, *args)     [f(saison, *args)], gardé sur disque, partagé
                                              entre les processus du même essai
    from recherche import dates, marche       blessés, calendrier d'époque, cotes : voir SOURCES

Pendant un jugement, `surveiller` ferme tout le reste : la saison jouée et les saisons
cachées ne se chargent pas, les données datées s'arrêtent à la journée en cours, et un
fichier ouvert directement est refusé. Hors jugement, rien n'est bloqué."""

import fcntl
import functools
import hashlib
import importlib
import inspect
import json
import os
import pickle
import sys
import tempfile
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path

from simulateur import donnees

RACINE = Path(__file__).resolve().parent.parent
JOUABLES = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26")

AVANCE = 16              # le mail part 16 h avant la deadline : rien de plus frais n'est permis

# Fonctions datées : leurs deux premiers arguments sont (saison, gw), et elles ne
# rendent que ce qui était connu 16 h avant la deadline de `gw`. Toute autre fonction de
# ces modules est fermée aux essais, dont Understat : le site est hors service et les
# saisons de l'examen ne l'ont pas.
SOURCES = {
    "recherche.dates": ("deadline", "etat_joueurs", "calendrier_connu",
                        "matchs_sans_date", "age_calendrier", "presence"),
    "recherche.marche": ("buts_attendus", "proba_sans_but_encaisse"),
}


class Fuite(RuntimeError):
    """L'essai a tenté de lire ce qu'il n'a pas le droit de voir."""


class _Garde:
    saison = None            # saison jouée ; None hors jugement
    gw = 0                   # journée en cours : rien de plus récent ne sort
    permises = None          # pendant `par_saison`, seules saisons chargeables
    confiance = 0            # > 0 : c'est le juge lui-même qui lit
    lus = set()              # fichiers de données lus, pour la clé du cache


_g = _Garde()
_charger = donnees.charger
_telecharger = donnees.telecharger


def _telecharger_si_absent(saisons=donnees.SAISONS, examen_final=False):
    """Le simulateur réécrit empreintes.json à chaque chargement : à plusieurs processus,
    l'un le lit vide et plante. Ici, on ne l'appelle que s'il manque une archive ; le juge
    compare lui-même les archives aux empreintes avant chaque essai."""
    voulues = set(saisons) | {donnees.saison_avant(s) for s in saisons}
    if not all(donnees._chemin(s, f).exists() for s in voulues for f in donnees.FICHIERS):
        _telecharger(saisons, examen_final)


donnees.telecharger = _telecharger_si_absent
_cache = None


@contextmanager
def _confiance():
    _g.confiance += 1
    try:
        yield
    finally:
        _g.confiance -= 1


def _refuser_saison(saison):
    if saison not in JOUABLES:
        raise Fuite(f"{saison} est une saison cachée ou inconnue")
    if saison == _g.saison:
        raise Fuite(f"l'essai demande {saison}, la saison qu'il est en train de jouer")
    if _g.permises is not None and saison not in _g.permises:
        raise Fuite(f"{saison} n'est pas dans les saisons annoncées à par_saison")


def charger(saison, examen_final=True):
    """Une saison entière, avenir compris : pour l'entraînement seulement."""
    _refuser_saison(saison)
    with _confiance():
        return _charger(saison, True)


def _dossier_cache():
    global _cache
    if _cache is None:                   # hors jugement : jetable, propre à ce processus
        _cache = tempfile.TemporaryDirectory(prefix="essai-")
        return Path(_cache.name)
    return Path(getattr(_cache, "name", _cache))


def par_saison(fonction, saisons, *args):
    """[fonction(s, *args) pour s dans saisons], calculé une seule fois par essai.

    `fonction` doit être définie au premier niveau du fichier et ne dépendre que de ses
    arguments (textes, nombres). Elle charge sa saison par `guichet.charger`."""
    if fonction.__closure__ or "<" in fonction.__qualname__:
        raise TypeError("par_saison veut une fonction de premier niveau, sans variable capturée")
    json.dumps(args)                     # des valeurs simples, rien qui cache une saison
    for s in saisons:
        _refuser_saison(s)
    chemins = {}
    for s in saisons:
        cle = json.dumps([fonction.__qualname__, s, args], sort_keys=True)
        nom = f"{fonction.__name__}-{s}-{hashlib.sha256(cle.encode()).hexdigest()[:16]}.pkl"
        chemins[s] = _dossier_cache() / nom
    # Chaque processus prend d'abord ce que personne ne calcule, puis attend le reste.
    reste, bloquer = list(chemins), False
    while reste:
        avance = False
        for s in list(reste):
            with _confiance(), open(chemins[s].with_suffix(".verrou"), "w") as v:
                try:
                    fcntl.flock(v, fcntl.LOCK_EX | (0 if bloquer else fcntl.LOCK_NB))
                except BlockingIOError:
                    continue
                if not chemins[s].exists():
                    niveau, _g.confiance = _g.confiance, 0
                    avant, _g.permises = _g.permises, (s,)
                    try:
                        valeur = fonction(s, *args)
                    finally:
                        _g.permises, _g.confiance = avant, niveau
                    provisoire = chemins[s].with_suffix(f".{os.getpid()}")
                    provisoire.write_bytes(pickle.dumps(valeur, protocol=5))
                    provisoire.replace(chemins[s])
                reste.remove(s)
                avance = True
        bloquer = not avance
    out = []
    for s in saisons:
        with _confiance(), open(chemins[s], "rb") as f:
            out.append(pickle.load(f))
    return out


# ------------------------------------------------------------ côté juge ----

def _datee(f, nom):
    signature = inspect.signature(f)

    @functools.wraps(f)
    def g(*a, **k):
        if _g.confiance:                 # une source en appelle une autre
            return f(*a, **k)
        args = signature.bind(*a, **k).arguments
        saison, gw = args["saison"], args["gw"]
        if saison not in JOUABLES:
            raise Fuite(f"{nom} : {saison} est une saison cachée ou inconnue")
        if saison == _g.saison and gw > _g.gw:
            raise Fuite(f"{nom}({saison}, {gw}) demandé pendant la journée {_g.gw}")
        if _g.permises is not None and saison not in _g.permises:
            raise Fuite(f"{saison} n'est pas dans les saisons annoncées à par_saison")
        if not args.get("avance_h", AVANCE) >= AVANCE:
            raise Fuite(f"{nom} : avance_h={args['avance_h']}, le mail part {AVANCE} h avant la deadline")
        with _confiance():
            return f(*a, **k)
    del g.__wrapped__
    return g


def _fermee(f, nom):
    @functools.wraps(f)
    def g(*a, **k):
        if not _g.confiance:
            raise Fuite(f"{nom} est interdite aux essais (permis : voir SOURCES dans guichet.py)")
        return f(*a, **k)
    del g.__wrapped__
    return g


def _fausser_sources(dates, marche, saison, coupure):
    """Pour le test anti-fuite : relevés et cotes postérieurs à la décision deviennent faux."""
    limite = dates.deadline(saison, coupure) - timedelta(hours=AVANCE)
    versions, cotes = dates._versions, marche._cotes
    statut, chance = dates.CHAMPS.index("status"), dates.CHAMPS.index("chance_of_playing_next_round")

    @functools.lru_cache(None)
    def fausses_versions(genre, s):
        instants, vs = versions(genre, s)
        if s != saison:
            return instants, vs
        out = []
        for quand, v in zip(instants, vs):
            if quand >= limite:
                v = dict(v)
                if "joueurs" in v:       # les blessés guérissent, les autres se blessent
                    v["joueurs"] = [
                        [("i" if j[statut] == "a" else "a") if k == statut else
                         (0 if j[statut] == "a" else None) if k == chance else x
                         for k, x in enumerate(j)] for j in v["joueurs"]]
                if "matchs" in v:
                    v["matchs"] = {g: [m[::-1] for m in ms[1:]] for g, ms in v["matchs"].items()}
                    v["sans_date"] = []
            out.append(v)
        return instants, out

    @functools.lru_cache(None)
    def fausses_cotes(s):
        out = []
        for l in cotes(s):
            tard = l["releve_probable"] and marche.date_utc(l["releve_probable"]) >= limite
            if s == saison and (int(l["gw"]) > coupure or tard):
                l = {**l, "buts_dom": "5", "buts_ext": "0.1", "cs_dom": "0.9", "cs_ext": "0.01"}
            out.append(l)
        return out
    dates._versions, marche._cotes = fausses_versions, fausses_cotes


def _brancher_sources(saison, coupure):
    with _confiance():
        modules = {n: importlib.import_module(n) for n in SOURCES}
        if coupure:
            _fausser_sources(modules["recherche.dates"], modules["recherche.marche"], saison, coupure)
    # Les collectes importées par les sources se ferment aussi.
    a_nous = (__name__, "recherche.bac", "recherche.calendrier_cache")
    for nom, m in list(sys.modules.items()):
        if not nom.startswith("recherche.") or nom in a_nous:
            continue
        for cle, f in list(vars(m).items()):
            if (callable(f) and not isinstance(f, type)
                    and str(getattr(f, "__module__", "")).startswith("recherche.")):
                setattr(m, cle, (_datee if cle in SOURCES.get(nom, ()) else _fermee)(f, f"{nom}.{cle}"))


def _guetteur(essai, cache):
    """Crochet d'audit : tout fichier ouvert passe ici, même depuis numpy ou pandas."""
    libres = tuple({os.path.realpath(p) + os.sep for p in
                    (sys.prefix, sys.base_prefix, "/usr", "/lib", "/lib64", "/etc", "/proc", "/sys",
                     "/dev", *(p for p in sys.path if "site-packages" in p or "dist-packages" in p))
                    if p and os.path.realpath(p) != "/"})
    racine, cache = str(RACINE) + os.sep, os.path.realpath(cache) + os.sep
    code = (racine + "simulateur" + os.sep, racine + "fpl_advisor" + os.sep)
    modules = {str(RACINE / (n.replace(".", "/"))) for n in
               ("recherche.__init__", "recherche.guichet", "recherche.bac",
                "recherche.calendrier_cache", *SOURCES)}
    essai = os.path.realpath(essai)

    def ouvrir(chemin, mode, drapeaux):
        if isinstance(chemin, int):
            return
        c = os.path.realpath(os.fsdecode(chemin))
        ecrit = (any(x in mode for x in "wax+") if isinstance(mode, str)
                 else bool((drapeaux or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)))
        if _g.confiance:
            if not ecrit and c.startswith(racine + "data" + os.sep) and not c.startswith(cache):
                _g.lus.add(os.path.relpath(c, racine))
            return
        if c.startswith(cache) or c == "/dev/null":
            return
        if ecrit:
            raise Fuite(f"écriture interdite : {c}")
        if c == essai or (c.startswith(libres) and not c.startswith(racine)):
            return
        if c.endswith((".py", ".pyc")):
            source = c.replace(os.sep + "__pycache__", "").split(".cpython-")[0].removesuffix(".py")
            if c.startswith(code) or source in modules:
                return
        elif c.startswith(code) and "previsions" not in c:
            return
        raise Fuite(f"lecture interdite : {c}. Un essai tient dans un seul fichier et "
                    "lit ses données par recherche.guichet ou une source datée.")

    def crochet(evenement, args):
        if evenement == "open":
            ouvrir(*args)
        elif evenement == "socket.connect":
            raise Fuite("connexion réseau interdite")
        elif evenement in ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn"):
            if "lscpu" not in str(args[0]) + str(args[1:2]):
                raise Fuite(f"programme extérieur interdit : {args[0]}")
        elif evenement in ("os.rename", "os.remove", "os.link", "os.symlink"):
            if not _g.confiance and not os.path.realpath(os.fsdecode(args[0])).startswith(cache):
                raise Fuite(f"modification de fichier interdite : {args[0]}")
    return crochet


def surveiller(saison, essai, cache, coupure=None):
    """Ferme les portes, pour tout le processus et jusqu'à sa fin.

    `coupure` : journée à partir de laquelle les données datées de `saison` sont fausses."""
    global _cache
    _cache, _g.saison = cache, saison
    donnees.charger = charger
    _brancher_sources(saison, coupure)
    sys.addaudithook(_guetteur(essai, cache))


def charger_jouee(saison):
    """La saison à jouer. Réservé au juge."""
    with _confiance():
        return _charger(saison, True)
