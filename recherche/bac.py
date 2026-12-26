# -*- coding: utf-8 -*-
"""Bac à sable : UN processus joue UNE saison avec UN fichier d'essai. Gelé.

Lancé par le juge. Il ne note rien : il n'écrit que les décisions, et le juge les
rejoue lui-même dans un processus propre. Un essai ne peut donc ni changer les règles,
ni les prix, ni son score."""

import json
import random
import resource
import sys
import traceback
import types
from dataclasses import fields, replace
from pathlib import Path

from simulateur.donnees import Match, Saison
from simulateur.partie import jouer

from . import guichet

# Dans une ligne, ce qui est connu dès la deadline ; tout le reste vient du match.
CONNU = ("club", "prix", "selection", "achats", "ventes", "matchs", "a_xg")


def brouiller(s, coupure, graine=0):
    """La même saison, où tout ce qui suit la deadline de `coupure` est faux."""
    r = random.Random(f"{graine}-{s.nom}-{coupure}")
    lignes = {}
    for g, jour in s.lignes.items():
        if g < coupure:
            lignes[g] = jour
            continue
        ids = list(jour)
        melange = ids[:]
        r.shuffle(melange)
        lignes[g] = {}
        for i, j in zip(ids, melange):
            vrai, l = jour[i], dict(jour[j])       # l'exploit d'un autre…
            l["points"] = 15 - l["points"]         # … retourné
            l["minutes"] = 90 * l["matchs"] - l["minutes"]
            l["titulaire"] = l["matchs"] - l["titulaire"]
            for c in ("xg", "xa", "menace", "creation"):
                l[c] = 3 * r.random() + 0.5 * l[c]
            if g == coupure:
                l.update({c: vrai[c] for c in CONNU})
            else:
                l["prix"] = max(35, vrai["prix"] + r.randint(-15, 15))
                l["achats"], l["ventes"] = l["ventes"], l["achats"]
            lignes[g][i] = l
    matchs = [m if m.gw < coupure else m._replace(buts_dom=r.randint(0, 9), buts_ext=r.randint(0, 9))
              for m in s.matchs]
    return replace(s, lignes=lignes, matchs=matchs)


class _LignesFermees(dict):
    """Les journées existent, leur contenu ne se lit pas."""

    def _non(self, *a, **k):
        raise guichet.Fuite("l'essai lit les lignes de la saison jouée au lieu de sa vue")
    __getitem__ = get = items = values = pop = _non


class _Facade(Saison):
    """Ce que `commencer` reçoit : noms, clubs, calendrier, saison d'avant. Aucun résultat."""

    def vue(self, gw):
        raise guichet.Fuite("l'essai fabrique lui-même une vue de la saison jouée")


def facade(s):
    f = _Facade(**{c.name: getattr(s, c.name) for c in fields(Saison)})
    f.lignes = _LignesFermees.fromkeys(s.lignes)
    f.matchs = [Match(m.gw, m.domicile, m.exterieur, None, None) for m in s.matchs]
    return f


class _Surveillee:
    """Donne à la politique des copies, et avance l'horloge du guichet."""

    def __init__(self, politique, montree):
        self.p, self.montree, self.nom = politique, montree, getattr(politique, "nom", "essai")

    def commencer(self, saison):
        self.p.commencer(self.montree)

    def decider(self, vue, etat):
        guichet._g.gw = vue.gw
        return self.p.decider(
            replace(vue, **{c: dict(getattr(vue, c)) for c in
                            ("prix", "club", "poste", "selection", "achats", "ventes")}),
            replace(etat, effectif=dict(etat.effectif), jokers=set(etat.jokers)))


def charger_essai(chemin):
    m = types.ModuleType("essai_juge")
    m.__file__ = str(chemin)
    sys.modules["essai_juge"] = m
    exec(compile(Path(chemin).read_text(encoding="utf-8"), str(chemin), "exec"), m.__dict__)
    if not hasattr(m, "Politique"):
        raise AttributeError("le fichier d'essai doit définir Politique(variation=v)")
    return m


def _simple(d):
    n = lambda x: int(x)                                        # noqa: E731
    return {"entrants": [n(i) for i in d.entrants], "sortants": [n(i) for i in d.sortants],
            "equipe": [n(i) for i in d.equipe], "capitaine": n(d.capitaine),
            "vice": n(d.vice), "joker": d.joker}


def lancer(c):
    """`c` : essai, saison, parties, cache, et au choix coupure, voile, sans_facade."""
    s = guichet.charger_jouee(c["saison"])
    guichet.surveiller(c["saison"], c["essai"], c["cache"], c.get("coupure"))
    infos, gws = {}, s.gws
    if c.get("coupure"):
        s = brouiller(s, c["coupure"])
        gws = [g for g in gws if g <= c["coupure"]]
    if c.get("voile"):
        from .calendrier_cache import SaisonVoilee, calendriers
        with guichet._confiance():
            connus, infos["calendriers_devines"] = calendriers(s)
        s = SaisonVoilee(s, connus)
    montree = s if c.get("sans_facade") else facade(s)     # tests du juge seulement
    m = charger_essai(c["essai"])
    parties = {}
    for v in c["parties"]:
        guichet._g.gw = gws[0]
        p = jouer(s, _Surveillee(m.Politique(variation=v), montree), gws)
        parties[v] = [dict(_simple(j.decision), gw=j.gw) for j in p.journees]
    return {"parties": parties, "lus": sorted(guichet._g.lus), **infos}


def main():
    c = json.loads(sys.argv[1])
    try:
        out = lancer(c)
    except BaseException as e:                     # noqa: BLE001 — tout va au journal
        lignes = traceback.format_exception(e)
        out = {"erreur": f"{type(e).__name__} : {e}", "fuite": isinstance(e, guichet.Fuite),
               "trace": "".join(lignes)[-4000:]}
    u = resource.getrusage(resource.RUSAGE_SELF)
    out["cpu"] = u.ru_utime + u.ru_stime
    with guichet._confiance():
        Path(c["sortie"]).write_text(json.dumps(out))
    return 1 if "erreur" in out else 0


if __name__ == "__main__":
    sys.exit(main())
