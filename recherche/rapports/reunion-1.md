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
