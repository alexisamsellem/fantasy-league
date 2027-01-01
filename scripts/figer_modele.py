#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fige les prévisions du modèle des mails avant la deadline.

`freeze` ne garde que l'ancien moteur. Sans cette trace, le modèle en service
ne pourrait jamais être noté sur la saison en cours. Données publiques
seulement : aucun effectif, aucune ligue, aucun identifiant de manager.

    python3 scripts/figer_modele.py            # relit la dernière collecte"""

import gzip
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from fpl_advisor import systeme                                    # noqa: E402
from fpl_advisor.collect import latest_snapshot_dir, load_public_snapshot  # noqa: E402


def figer(parsed, dossier):
    from simulateur import direct
    saison, gw, _ = direct.charger(parsed["run_dir"])
    gws, points, _ = systeme.previsions(parsed, saison.vue(gw))
    f = Path(dossier) / f"modele-GW{gw}.json.gz"
    f.write_bytes(gzip.compress(json.dumps({
        "gw": gw, "journees": gws, "connu_au": parsed.get("as_of"),
        "points": {i: [round(float(x), 3) for x in p] for i, p in points.items()}},
        sort_keys=True).encode(), mtime=0))
    return f


if __name__ == "__main__":
    d = latest_snapshot_dir(RACINE / "data")
    if d is None:
        raise SystemExit("Aucune collecte : lancer d'abord `python3 -m fpl_advisor collect --with-history`.")
    print("Modèle figé :", figer(load_public_snapshot(d, RACINE / "reference" / "team_priors.csv"),
                                 RACINE / "projections-figees").name)
