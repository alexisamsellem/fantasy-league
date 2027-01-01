---
name: preparer-gw
description: Prépare une journée Fantasy Premier League avant sa deadline (joker, transferts, capitaine, onze, banc). À utiliser pour « prépare ma GW », « quel joker », « qui je transfère », « je fais quoi ce soir ».
---

# Préparer une journée

Résultat attendu : le manager sait quoi taper dans l'app, sans avoir à choisir.

## 1. Calculer

```bash
python3 -m pip install -q numpy scipy
python3 scripts/preparer_gw.py --manager <numéro>
```

Le numéro est dans l'adresse de sa page Points : `/entry/<numéro>/`. Il est peut-être déjà dans la variable `FPL_TEAM_ID` ; sinon, c'est la seule question à poser. **Il ne va jamais dans un fichier versé.**

L'outil lit l'équipe, la banque, les transferts gratuits, les jokers restants et les prix de vente à la dernière deadline. Il ne voit pas ce qui a déjà été fait pour la journée à venir : demander au manager s'il a déjà transféré ou activé un joker. Si l'app dit autre chose, corriger avec `--libres`, `--banque`, `--jokers` ou `--equipe`.

Un joker joué mais mal enregistré reste listé : ce que le manager croit avoir joué se vérifie ici.

## 2. Choisir

La ligne ★ est le conseil, calculée comme dans les mails : un transfert gardé vaut 1 point.

**Joker : suivre « Joker conseillé ».** L'outil dit d'attendre tant qu'il reste plus de journées que de jokers et que la date prévue n'est pas venue. Le tableau montre ce qu'un joker rapporterait aujourd'hui : ce n'est pas une raison de le jouer. Quand il reste autant de jokers que de journées, un joker part à chaque journée.

Fini quand le joker et la ligne sont choisis.

## 3. Vérifier les joueurs

Chercher les nouvelles du jour pour chaque entrant, le capitaine, le vice-capitaine, et chaque nom des « Alertes » : blessure, suspension, rotation, composition probable. Pour un Bench Boost, vérifier les 15.

Un joueur douteux : relancer avec `--snapshot <collecte> --absents "Nom/CLUB"`. Fini quand chaque nom vérifié a une réponse.

## 4. Répondre

Dans cet ordre, et rien d'autre :

1. Le joker et la deadline, heure de Paris.
2. Le tableau « je vends / j'achète », avec les prix.
3. Onze, banc dans l'ordre, capitaine, vice-capitaine.
4. Les gestes dans l'app, numérotés, avec **coût : 0 point** avant de confirmer.
5. « Ferme l'app, rouvre Pick Team, vérifie que le joker est actif. »
6. Un plan B si le budget est négatif : relancer avec `--marge 0.3` donne la liste.
7. Les transferts gratuits de la journée suivante, donnés par l'outil.

Si le mail du robot dit autre chose, le signaler en une phrase, avec la raison : données plus fraîches, ou transfert payant (les mails en proposent parfois, l'outil jamais).
