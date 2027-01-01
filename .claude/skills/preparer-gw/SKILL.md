---
name: preparer-gw
description: Prépare une journée Fantasy Premier League avant sa deadline (joker, transferts, capitaine, onze, banc). À utiliser pour « prépare ma GW », « quel joker », « qui je transfère », « je fais quoi ce soir ».
---

# Préparer une journée

Résultat attendu : le manager sait quoi taper dans l'app, sans avoir à choisir.

## 1. Lire la vraie situation

```bash
R=repos/alexisamsellem/fantasy-league
gh api "$R/actions/artifacts?per_page=3" --jq '.artifacts[]|[.id,.name,.created_at]|@tsv'
mkdir -p data/rapport && gh api "$R/actions/artifacts/<id>/zip" > data/rapport/r.zip && unzip -qo data/rapport/r.zip -d data/rapport
```

- **L'équipe** est dans `GW<n>-audit-effectif-*.md`. Elle date de la dernière deadline. Si un Free Hit a été joué à ce moment-là, prendre le rapport d'avant.
- **Les jokers restants** sont dans la section « Chips » de `GW<n>-recommandation-*.md`. Ce que le manager dit avoir joué se vérifie là : un joker mal enregistré reste listé.
- **Les transferts gratuits** ne sont visibles que dans l'app. S'il ne les a pas donnés, c'est la seule question à lui poser.

Fini quand les 15 joueurs, la banque, les transferts gratuits et les jokers sont connus. Ces fichiers restent dans `data/`, ignoré par Git.

## 2. Calculer

```bash
python3 scripts/preparer_gw.py --audit data/rapport/GW<n>-audit-effectif-*.md --libres <x> --jokers <jokers restants>
```

Noms des jokers : `wildcard`, `freehit`, `bboost`, `3xc`. La ligne ★ est le conseil : le moins de transferts à moins de 2 points du meilleur. Le Wildcard se juge sur les journées suivantes, pas sur la seule journée.

**Échéance des jokers :** un jeu pour GW1-19, un autre pour GW20-38, un joker par journée. Autant de jokers que de journées restantes : il faut en jouer un à chaque fois.

Fini quand le joker et la ligne retenue sont choisis.

## 3. Vérifier les joueurs

Chercher les nouvelles du jour pour chaque entrant, le capitaine, le vice-capitaine, et chaque nom des « Alertes » : blessure, suspension, rotation, composition probable. Pour un Bench Boost, vérifier les 15.

Un entrant douteux se remplace, puis on relance l'étape 2 avec `--equipe` ou on prend la ligne voisine. Fini quand chaque nom vérifié a une réponse.

## 4. Répondre

Dans cet ordre, et rien d'autre :

1. Le joker et la deadline, heure de Paris.
2. Le tableau « je vends / j'achète », avec les prix.
3. Onze, banc dans l'ordre, capitaine, vice-capitaine.
4. Les gestes dans l'app, numérotés, avec **coût : 0 point** avant de confirmer.
5. « Ferme l'app, rouvre Pick Team, vérifie que le joker est actif. »
6. Un plan B si le budget est négatif : relancer avec `--marge 0.3` donne la liste.

Le mail du robot dit parfois autre chose : il place les jokers selon un calendrier fixe. Le signaler en une phrase, avec la raison.
