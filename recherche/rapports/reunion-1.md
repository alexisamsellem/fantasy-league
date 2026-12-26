# Réunion 1 : jokers par gain prévu et prévisions refaites

Écrit le 26/12/2026. Essai n° 9 du journal, 12 parties par saison, six saisons, contre le système en
service réel, qui reste le champion.

## En bref

- **Rejeté : l'écart peut venir de la chance.** +33 points par saison en calendrier normal
  (+0,87 par journée, intervalle de −0,31 à +2,06), 4 saisons sur 6.
- **En calendrier caché : +52 points par saison** (+1,38 par journée, de +0,31 à +2,46), 4 saisons sur 6.
- **Les deux gains ne s'additionnent pas.** +27 et +25 séparément, +33 ensemble en normal. En caché, la
  réunion fait autant que l'essai 2 seul (−1 point par saison).
- Le test anti-fuite est passé. Un seul lancement, aucun plantage, aucun réglage après coup.
- `recherche/parties_neuves.py` est prêt. Je ne l'ai **pas** lancé sur la réunion.

## Ce qui a été réuni

| Partie du fichier | Vient de |
|---|---|
| Prévisions : force des clubs par scores, xG et cotes, arbres sans chance, 2025-26 à l'entraînement | essai 4, tel quel |
| Jokers : dates par gain prévu, effectif préparé pour les jokers qui viennent | essai 2, par `recherche/greffe_jokers.py` |
| Au-delà de cinq semaines, la prévision est calculée comme pour la cinquième | essai 2 |

J'ai comparé le résultat ligne à ligne aux deux essais : rien n'est perdu. Deux corrections, décidées avant de jouer :

**1. La part d'un écart prévu qui se réalise en points (`VRAI_ECART`).** L'ancien 0,7 est la pente « gain réel
du free hit selon le gain prévu », calendrier normal, six saisons ensemble : je retrouve 0,708. Refait sans la
saison jouée :

| Saison jouée | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Autre saison (examen) |
|---|---|---|---|---|---|---|---|
| Valeur tirée des cinq autres | 0,70 | 0,59 | 0,71 | 0,80 | 0,68 | 0,75 | 0,71 (les six) |

Elles ne s'arrondissent pas toutes à 0,7 (il y a un 0,6 et deux 0,8) : l'essai a donc une valeur par saison.

**2. Le wildcard ne vaut plus rien après J38**, comme dans l'essai 5.

**Les autres nombres ne viennent pas de points marqués**, je les garde. `FONTE` et `ECART_MOYEN`
comparent deux prévisions du même écart. `PART_WILDCARD` et `FIXE_WILDCARD` viennent d'une régression sur le gain
*prévu* d'un wildcard. En refaisant les calculs, je retrouve `FONTE`, `PART_WILDCARD` et `FIXE_WILDCARD` à l'arrondi près.
`ECART_MOYEN` donne 8,6 et non 9 : il avait été arrondi, je n'y touche pas.

Limite : ces prévisions portent sur les six saisons, saison jouée comprise, et une prévision de la J20 lit les
points de J1 à J19. Le lien avec la saison jouée est donc indirect, pas nul.

## Résultat, calendrier normal

| | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Moyenne |
|---|---|---|---|---|---|---|---|
| Service réel (champion) | 2353 | 2409 | 2409 | 2379 | 2241 | 2291 | **2347** |
| Essai 2 (jokers) | 2303 | 2514 | 2406 | 2375 | 2300 | 2345 | 2374 |
| Essai 4 (prévisions) | 2391 | 2381 | 2369 | 2456 | 2255 | 2379 | 2372 |
| **Réunion** | 2340 | 2447 | 2376 | 2473 | 2298 | 2344 | **2380** |
| Écart avec le champion, par saison | −12 | +39 | −33 | +94 | +57 | +53 | **+33** |
| Écart avec le champion, par journée | −0,33 | +1,01 | −0,90 | +2,48 | +1,51 | +1,40 | **+0,87** |

## Résultat, calendrier caché

| | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Moyenne |
|---|---|---|---|---|---|---|---|
| Service réel (champion) | 2224 | 2389 | 2288 | 2373 | 2325 | 2241 | **2307** |
| Essai 2 (jokers) | 2321 | 2378 | 2381 | 2395 | 2355 | 2331 | 2360 |
| **Réunion** | 2401 | 2334 | 2365 | 2482 | 2280 | 2292 | **2359** |
| Écart avec le champion, par saison | +177 | −55 | +77 | +109 | −45 | +50 | **+52** |
| Écart avec le champion, par journée | +4,66 | −1,45 | +2,09 | +2,87 | −1,18 | +1,32 | **+1,38** |

L'essai 4 n'a pas été joué en calendrier caché.

## Ce qu'on peut en conclure

| Comparaison | Normal, par journée | Caché, par journée |
|---|---|---|
| Réunion contre champion | +0,87 (−0,31 ; +2,06) | +1,38 (+0,31 ; +2,46) |
| Réunion contre essai 2 | +0,16 (−0,69 ; +1,01) | −0,03 (−0,88 ; +0,80) |
| Réunion contre essai 4 | +0,21 (−0,85 ; +1,31) | non joué |

- Rien ne montre que la réunion batte l'essai 2 ou l'essai 4 seul.
- Le gain en caché est réel au sens du juge, mais 2020-21 en porte plus de la moitié (177 des 314 points
  gagnés sur six saisons), et l'essai 2 est un choix fait parmi sept versions.
- Les parties neuves diront si le gain tient. Elles ne remplacent pas l'examen : ce sont les mêmes six saisons.

## Lancer les parties neuves

    OMP_NUM_THREADS=1 python3 -m recherche.parties_neuves --essai recherche/essais/009-reunion-1-jokers-par-gain-prevu-et-previsions-refa.py

Sans autre option : variations 12 à 35, calendrier normal puis caché, essai contre service réel. La commande attend
son tour dans la file du juge, et la garde jusqu'au bout. À lancer en arrière-plan.

- **Comme le juge** : il fait jouer les parties et recompte les points, avec les mêmes portes fermées, le même
  intervalle, et la partie 12 de l'un contre la partie 12 de l'autre. La limite de temps grandit avec le nombre de parties.
- **Pas refait** : le test anti-fuite, déjà passé au jugement.
- **Où** : un fichier de résultats dans `data/recherche/parties-neuves/`. Rien au journal, aucun champion nommé.
- « Règle du juge : tenue » veut dire : moyenne et bas de l'intervalle au-dessus de zéro, et 4 saisons sur 6.
- **Une seule fois par essai** : des parties regardées ne sont plus neuves.

**Vérifié.** L'essai 2 rejoué en variations 0 à 11 redonne le journal dans les deux calendriers : mêmes scores
par saison, mêmes écarts, mêmes intervalles, et chaque décision identique à celle du juge, pour l'essai comme pour le
service réel. Vingt minutes environ, attente comprise, machine chargée ; compter plus pour 24 parties.

Test : `python3 -m unittest recherche.tests.test_parties_neuves` (4 tests, 50 secondes).

## Refaire

    python3 recherche/greffe_jokers.py recherche/essais/004-previsions-refaites-clubs-par-les-cotes-cible-sans.py sortie.py

puis les deux corrections ci-dessus. Le résultat exact est archivé dans `recherche/essais/009-…`.

# Réunion 2 : les mêmes jokers sur le champion 12

Écrit le 26/12/2026. Essai n° 18, contre l'essai 12, champion au moment du jugement et toujours après.

## En bref

- **Rejeté : l'écart peut venir de la chance.** Contre le champion, +19 points par saison en calendrier normal
  (+0,50 par journée, de −0,29 à +1,33), 4 saisons sur 6.
- **En calendrier caché, les jokers n'ajoutent rien au champion** : +1 point par saison
  (+0,01 par journée, de −0,71 à +0,76), 3 saisons sur 6.
- Contre le service réel, le gain dépasse la chance dans les deux calendriers, mais celui du champion 12 aussi.
- Anti-fuite passé, un seul jugement, pas de coupure.

## Résultat, points par saison

| Calendrier normal | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Moyenne |
|---|---|---|---|---|---|---|---|
| Service réel | 2353 | 2409 | 2409 | 2379 | 2241 | 2291 | 2347 |
| Champion (essai 12) | 2382 | 2395 | 2384 | 2453 | 2277 | 2359 | 2375 |
| **Réunion 2** | 2369 | 2466 | 2385 | 2477 | 2351 | 2317 | **2394** |
| Contre le champion, par journée | −0,35 | +1,86 | +0,02 | +0,64 | +1,94 | −1,11 | **+0,50** |

| Calendrier caché | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Moyenne |
|---|---|---|---|---|---|---|---|
| Service réel | 2224 | 2389 | 2288 | 2373 | 2325 | 2241 | 2307 |
| Champion (essai 12) | 2305 | 2375 | 2283 | 2436 | 2403 | 2335 | 2356 |
| **Réunion 2** | 2362 | 2287 | 2332 | 2434 | 2415 | 2310 | **2357** |
| Contre le champion, par journée | +1,50 | −2,32 | +1,33 | −0,04 | +0,31 | −0,67 | **+0,01** |

| Réunion 2, par journée | Normal | Caché |
|---|---|---|
| Contre le champion | +0,50 (−0,29 ; +1,33), 4/6 | +0,01 (−0,71 ; +0,76), 3/6 |
| Contre le service réel | +1,25 (+0,31 ; +2,25), 5/6 | +1,32 (+0,50 ; +2,18), 5/6 |
| Contre la réunion 1 | +0,38 (−0,32 ; +1,09), 5/6 | −0,06 (−0,76 ; +0,64), 2/6 |

En caché, l'essai 2, la réunion 1, le champion 12 et la réunion 2 finissent tous entre 2356 et 2360. Le calendrier
caché est celui des vrais mails : c'est lui qui compte pour décider de poursuivre les jokers.

## Ce qui a été fait

- Greffe automatique sur l'essai 12, puis les deux corrections de la réunion 1, avec les mêmes valeurs. Comparée ligne
  à ligne, la partie jokers est celle de la réunion 1.
- **Un ajout que la greffe ne faisait pas** : le champion contient deux modèles, et la greffe ne bloquait la variable
  « horizon » à la cinquième semaine que dans le premier. Je l'ai bloquée aussi dans le second. Sans cela, ce modèle
  aurait prévu loin hors de ce qu'il a appris.
- **Calculs allégés, décisions identiques** : données d'entraînement rangées une fois au lieu de trois, moyennes par
  club au lieu de par joueur. Prévisions et décisions sont identiques sur 2024-25 caché et 2022-23 normal, trois parties
  chacun. Le gain est petit : 5 à 8 % du temps d'entraînement.
- **Durée** : 480 s à l'essai de chronométrage (sans regarder de score), 507 s et 515 s au jugement, pour une limite
  de 600 s et une machine chargée (8 à 10). La marge est mince. Presque tout part dans l'entraînement des modèles.

Limite : `VRAI_ECART` a été mesuré sur les parties de l'ancien champion, pas de l'essai 12. Gardé tel quel, comme demandé.

Je n'ai pas lancé `parties_neuves` en variations 12 à 35.
