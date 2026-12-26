# Journal des essais

Écrit par `recherche/juge.py`. Ne pas modifier à la main.

**30 essais jugés, 2 gardé(s), 0 brouillon(s) regardé(s).** Plus on regarde, plus un essai peut gagner par chance : l'examen final seul tranche.

**Champion : essai n° 28, Essai 25, remplacements comptés joueur par joueur**, 2416 points par saison, +1,82 (+0,86 ; +2,83) point par journée contre le système en service réel.

Écarts en points par journée, intervalle à 90 % entre parenthèses. « Calendrier caché » : le même match quand les journées doubles ne sont montrées qu'à leur annonce.

| N° | Essai | Ce qu'on espérait | Points par saison | Contre le champion | Saisons gagnées | Contre le service réel | Contre le service du simulateur | Calendrier caché | Verdict | Pourquoi |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Effectif préparé pour les jokers prévus | Les transferts et le wildcard savent quels jokers viennent : banc compté plein la semaine du banc renforcé, semaines sans cet effectif comptées zéro (free hit, après wildcard), capitaine triple | 2369 | +0,59 (−0,03 ; +1,22) | 4/6 | +0,59 (−0,03 ; +1,22) | +0,51 (−0,14 ; +1,19) | +0,67 (+0,21 ; +1,15) | rejeté | l'écart peut venir de la chance |
| 2 | Dates des jokers par valeur prévue | Chaque joker part la semaine où son gain prévu est le plus grand, tous choisis ensemble (affectation), l'effectif préparé comme à l'essai 1 | 2374 | +0,71 (−0,28 ; +1,70) | 3/6 | +0,71 (−0,28 ; +1,70) | +0,64 (−0,39 ; +1,68) | +1,41 (+0,64 ; +2,22) | rejeté | gagne 3 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 3 | Jokers joués comme des options | Comme l'essai 2, mais un joker ne part que si le jouer maintenant bat la moyenne de scénarios : prévisions qui bougent, et journées doubles pas encore annoncées comme dans les autres saisons | 2358 | +0,30 (−0,70 ; +1,32) | 2/6 | +0,30 (−0,70 ; +1,32) | +0,22 (−0,80 ; +1,29) | +0,89 (+0,07 ; +1,74) | rejeté | gagne 2 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 4 | Prévisions refaites : clubs par les cotes, cible sans chance, variables fines | Force des clubs par loi de Poisson (scores, xG, cotes), arbres entraînés sur des points où une part de chance est retirée, présence apprise, 2025-26 à l'entraînement, trous xG de 2022-23 réparés | 2372 | +0,66 (−0,20 ; +1,47) | 4/6 | +0,66 (−0,20 ; +1,47) | +0,58 (−0,24 ; +1,38) | — | rejeté | l'écart peut venir de la chance |
| 5 | Options, wildcard vu sur huit semaines | Comme l'essai 3, sans valeur inventée après J38, et l'équipe de départ comme celle du wildcard choisies sur huit semaines au lieu de cinq : elles servent longtemps | 2361 | +0,38 (−0,58 ; +1,39) | 2/6 | +0,38 (−0,58 ; +1,39) | +0,31 (−0,68 ; +1,33) | +1,01 (+0,13 ; +1,94) | rejeté | gagne 2 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 6 | Free hit au plus grand écart | Essai 1 (effectif préparé), et seul le free hit change de date : la semaine où l'équipe idéale dépasse le plus la nôtre, au lieu de la plus grosse journée blanche | 2357 | +0,26 (−0,33 ; +0,88) | 4/6 | +0,26 (−0,33 ; +0,88) | +0,19 (−0,41 ; +0,83) | +0,48 (−0,09 ; +1,08) | rejeté | l'écart peut venir de la chance |
| 7 | Options, free hit compté à sa vraie valeur | Comme l'essai 5, mais le gain d'un free hit est corrigé d'après les autres saisons : surestimé en journée double, sûr en journée blanche | 2368 | +0,56 (−0,36 ; +1,54) | 3/6 | +0,56 (−0,36 ; +1,54) | +0,49 (−0,48 ; +1,49) | +1,01 (+0,13 ; +1,93) | rejeté | gagne 3 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 8 | Options, un onze par semaine à venir | Comme l'essai 7, mais le programme choisit un onze et un capitaine différents pour chaque semaine future au lieu d'un seul : mieux pour les journées blanches, doubles et de joker | 2374 | +0,71 (−0,24 ; +1,67) | 4/6 | +0,71 (−0,24 ; +1,67) | +0,63 (−0,35 ; +1,63) | +0,81 (−0,17 ; +1,84) | rejeté | l'écart peut venir de la chance |
| 9 | Réunion 1 : jokers par gain prévu et prévisions refaites | Les dates des jokers par gain prévu (essai 2) et les prévisions refaites (essai 4) gagnent des points à des endroits différents : réunies, elles s'additionnent. Corrigé d'avance : part d'écart réalisée mesurée sur les cinq autres saisons, wildcard sans valeur après J38 | 2380 | +0,87 (−0,31 ; +2,06) | 4/6 | +0,87 (−0,31 ; +2,06) | +0,80 (−0,35 ; +1,94) | +1,38 (+0,31 ; +2,46) | rejeté | l'écart peut venir de la chance |
| 10 | Mélange plus linéaire, niveau durable, temps de jeu à cinq journées | Essai 4, plus : note durable du joueur (saison, saison passée, prix) croisée avec l'adversaire ; chance de 60 minutes jusqu'à J+4 en morceaux ; linéaire à moitié du mélange pour les joueurs chers | 2371 | +0,63 (−0,18 ; +1,42) | 4/6 | +0,63 (−0,18 ; +1,42) | +0,55 (−0,23 ; +1,33) | — | rejeté | l'écart peut venir de la chance |
| 11 | Contribution défensive | Depuis 2025-26, 2 points au-dessus d'un seuil d'actions défensives : le modèle n'en voit que 15 à 20 %. On les retire de la forme récente et on ajoute la valeur attendue de chaque joueur. Les cinq autres saisons ne doivent pas bouger | 2352 | +0,15 (−0,15 ; +0,42) | 1/6 | +0,15 (−0,15 ; +0,42) | +0,07 (−0,34 ; +0,49) | +0,31 (+0,01 ; +0,62) | rejeté | gagne 1 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 12 | Correction du modèle en service par le nouveau modèle | Un tiers du modèle en service, deux tiers des prévisions de l essai 10 : erreurs différentes, écart moins bruité | 2375 | +0,75 (+0,08 ; +1,42) | 4/6 | +0,75 (+0,08 ; +1,42) | +0,67 (+0,02 ; +1,33) | +1,31 (+0,66 ; +1,94) | **gardé** | bat le champion sur toutes les règles |
| 13 | Mélange large : réseau de neurones et arbres à signaux neufs | Deux familles de plus dans le mélange : un petit réseau, trois arbres qui lisent aussi coups de pied arrêtés, prévision officielle, retours de blessure, points laissés par l'adversaire et rotation | — | — | — | — | — | — | trop long | coupé à 600 s (charge de la machine : 13.7) |
| 14 | Plan avec transferts futurs | Le calcul prévoit aussi les transferts, le onze et le capitaine de chacune des quatre semaines suivantes (en fractions de joueur, donc vite), au lieu d'un effectif figé avec un seul onze | — | — | — | — | — | — | trop long | coupé à 600 s (charge de la machine : 8.3) |
| 15 | Mélange large, version rapide | Essai 13 coupé à 600 s ; mêmes modèles, arbres appris sur 30 % des lignes : réseau de neurones et arbres à signaux neufs en plus | 2392 | +0,45 (−0,01 ; +0,90) | 4/6 | +1,20 (+0,50 ; +1,89) | +1,12 (+0,47 ; +1,76) | — | rejeté | l'écart peut venir de la chance |
| 16 | Plan avec transferts futurs, calcul rapide | Essai 14 sans dépasser le temps : le plan est d'abord résolu en fractions de joueur, puis en entiers sur les seuls joueurs qui comptent | 2377 | +0,06 (−0,60 ; +0,73) | 2/6 | +0,81 (−0,07 ; +1,66) | +0,73 (−0,15 ; +1,59) | +0,09 (−0,46 ; +0,63) | rejeté | gagne 2 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 17 | Trois familles de modèles, réseaux en tête, sans le modèle en service | Neuf petits réseaux (moitié du mélange), arbres à signaux neufs, mélange de l'essai 10 ; meilleurs hors jeu sur les 21 préférés, les joueurs chers et le capitaine | 2392 | +0,45 (−0,08 ; +1,01) | 4/6 | +1,20 (+0,37 ; +2,00) | +1,12 (+0,35 ; +1,89) | — | rejeté | l'écart peut venir de la chance |
| 18 | Réunion 2 : jokers par gain prévu sur le champion 12 | Les dates des jokers par gain prévu (essai 2, corrigé comme à la réunion 1) ajoutent des points aux prévisions du champion 12, qui ne changent pas | 2394 | +0,50 (−0,29 ; +1,33) | 4/6 | +1,25 (+0,31 ; +2,25) | +1,18 (+0,27 ; +2,13) | +0,01 (−0,71 ; +0,76) | rejeté | l'écart peut venir de la chance |
| 19 | Forme corrigée de l'adversaire et cinq derniers matchs bruts | Essai 17, plus, pour les réseaux : production rapportée à la difficulté des matchs joués, régularité et cinq derniers matchs un par un | 2388 | +0,35 (−0,30 ; +1,01) | 3/6 | +1,10 (+0,25 ; +1,96) | +1,02 (+0,22 ; +1,84) | — | rejeté | gagne 3 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 20 | Réunion des prévisions : service, essai 10, arbres à signaux, deux lots de réseaux | Toutes les familles de la vague réunies, poids 1, 3, 3 et 5 fixés avant de jouer : le mélange le plus large doit être le plus stable | 2381 | +0,15 (−0,42 ; +0,71) | 3/6 | +0,89 (+0,15 ; +1,64) | +0,82 (+0,09 ; +1,55) | — | rejeté | gagne 3 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 21 | Plan qui voit les jokers prévus | Le plan de l'essai 16 connaît aussi les dates de jokers déjà prévues : effectif refait au wildcard, banc plein au banc renforcé, triple capitaine, semaine du free hit comptée zéro | 2397 | +0,57 (−0,12 ; +1,25) | 4/6 | +1,32 (+0,43 ; +2,19) | +1,24 (+0,33 ; +2,12) | +0,15 (−0,46 ; +0,74) | rejeté | l'écart peut venir de la chance |
| 22 | Exemples pesés selon la chance d être acheté | Champion 12 ; ses modèles neufs apprennent surtout sur les joueurs bien notés (poids 0,15 à 1,5) | 2372 | −0,09 (−0,46 ; +0,30) | 3/6 | +0,66 (+0,00 ; +1,30) | +0,58 (−0,05 ; +1,20) | — | rejeté | fait moins de points que le champion ; gagne 3 saisons sur 6, il en faut 4 |
| 23 | Achats de la foule plus lourds | Champion 12 ; achats, élan et possession en racine carrée et croisés avec le jour, le match et le temps de jeu | — | — | — | — | — | — | trop long | coupé à 600 s (charge de la machine : 10.9) |
| 24 | Achats de la foule plus lourds (n° 23 relancé) | Même fichier que le n° 23, coupé à 600 s par une machine chargée, aucun score vu | 2375 | +0,00 (−0,35 ; +0,37) | 4/6 | +0,75 (+0,11 ; +1,42) | +0,68 (+0,03 ; +1,32) | — | rejeté | l'écart peut venir de la chance |
| 25 | Réunion 3 : plan de l'essai 21 sur les prévisions de l'essai 17 | Annoncée d'avance : le plan (transferts futurs, jokers prévus) et les prévisions de l'essai 17, débarrassées de leur fuite A_PRIORI, gagnent des points à des endroits différents ; aucun réglage | 2400 | +0,66 (−0,18 ; +1,53) | 3/6 | +1,41 (+0,43 ; +2,42) | +1,34 (+0,38 ; +2,32) | +0,58 (−0,20 ; +1,35) | rejeté | gagne 3 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 26 | Statut de titulaire dans les réseaux | Base 17 sans fuite, plus vingt signaux de place dans l'équipe (statut quand il est disponible, concurrents valides du poste, retour de blessure daté, rythme) lus par les réseaux : mieux prévoir les minutes de cinq semaines | 2390 | +0,39 (−0,13 ; +0,93) | 4/6 | +1,14 (+0,34 ; +1,92) | +1,06 (+0,29 ; +1,83) | −0,04 (−0,58 ; +0,48) | rejeté | l'écart peut venir de la chance ; le gain disparaît quand les journées doubles sont cachées |
| 27 | Contribution défensive sur la base 17 | Le barème de 2025-26 récompense les actions défensives, que la base 17 ignore exprès dans sa cible : les ajouter doit faire gagner 2025-26. Les cinq autres saisons ne bougent pas : l'essai ne peut pas passer la règle, il sert de mesure | 2385 | +0,27 (−0,40 ; +0,93) | 4/6 | +1,02 (+0,17 ; +1,84) | +0,94 (+0,12 ; +1,75) | +0,20 (−0,48 ; +0,90) | rejeté | l'écart peut venir de la chance |
| 28 | Essai 25, remplacements comptés joueur par joueur | Un titulaire absent est remplacé par le banc et un capitaine absent par son vice : à points prévus égaux, un joueur incertain vaut un peu plus. Le plan ajoute chance d'absence × 2 points (4 pour le brassard), nombres fixés d'avance | 2416 | +1,07 (+0,24 ; +1,94) | 4/6 | +1,82 (+0,86 ; +2,83) | +1,75 (+0,77 ; +2,75) | +0,81 (+0,06 ; +1,55) | **gardé** | bat le champion sur toutes les règles |
| 29 | Champion 28 + contribution défensive | En 2025-26 tous nos modèles sous-estiment les défenseurs de 0,5 point par match, car la règle est née cette année-là ; hors jeu la correction rend +1,8 par journée cette saison. Les cinq autres saisons, sans la règle, ne bougent pas : gain visible dans une seule saison, donc rejet attendu | 2422 | +0,17 (−0,18 ; +0,50) | 1/6 | +1,99 (+1,05 ; +2,98) | +1,91 (+0,96 ; +2,92) | +0,20 (−0,17 ; +0,56) | rejeté | gagne 1 saisons sur 6, il en faut 4 ; l'écart peut venir de la chance |
| 30 | Réunion vague 2 : champion 28 + défense + statut de titulaire | Annoncée d'avance : la contribution défensive corrige 2025-26, les vingt signaux de titulaire lus par les réseaux baissent l'erreur dans les six saisons ; aucun réglage. Hors jeu, le gain des signaux sur les équipes n'est pas prouvé | 2423 | +0,18 (−0,23 ; +0,59) | 4/6 | +2,00 (+1,05 ; +2,98) | +1,93 (+0,96 ; +2,93) | +0,49 (+0,06 ; +0,93) | rejeté | l'écart peut venir de la chance |

## Détail par saison

| N° | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Durée |
|---|---|---|---|---|---|---|---|
| 1 | 2364 | 2374 | 2446 | 2418 | 2344 | 2268 | 583 s |
| 2 | 2303 | 2514 | 2406 | 2375 | 2300 | 2345 | 434 s |
| 3 | 2306 | 2497 | 2387 | 2365 | 2329 | 2265 | 519 s |
| 4 | 2391 | 2381 | 2369 | 2456 | 2255 | 2379 | 257 s |
| 5 | 2321 | 2448 | 2399 | 2378 | 2348 | 2274 | 502 s |
| 6 | 2366 | 2442 | 2413 | 2428 | 2239 | 2252 | 506 s |
| 7 | 2323 | 2478 | 2399 | 2388 | 2350 | 2271 | 575 s |
| 8 | 2298 | 2525 | 2448 | 2382 | 2343 | 2246 | 702 s |
| 9 | 2340 | 2447 | 2376 | 2473 | 2298 | 2344 | 506 s |
| 10 | 2377 | 2356 | 2326 | 2496 | 2346 | 2323 | 541 s |
| 11 | 2353 | 2409 | 2409 | 2379 | 2241 | 2324 | 483 s |
| 12 | 2382 | 2395 | 2384 | 2453 | 2277 | 2359 | 1238 s |
| 13 | — | — | — | — | — | — | 600 s |
| 14 | — | — | — | — | — | — | 600 s |
| 15 | 2411 | 2437 | 2375 | 2471 | 2311 | 2348 | 451 s |
| 16 | 2382 | 2372 | 2366 | 2473 | 2355 | 2317 | 1192 s |
| 17 | 2424 | 2377 | 2389 | 2480 | 2348 | 2333 | 523 s |
| 18 | 2369 | 2466 | 2385 | 2477 | 2351 | 2317 | 1375 s |
| 19 | 2431 | 2364 | 2376 | 2493 | 2354 | 2312 | 437 s |
| 20 | 2420 | 2381 | 2378 | 2476 | 2311 | 2319 | 512 s |
| 21 | 2392 | 2362 | 2386 | 2478 | 2412 | 2351 | 1097 s |
| 22 | 2400 | 2422 | 2337 | 2461 | 2267 | 2344 | 707 s |
| 23 | — | — | — | — | — | — | 600 s |
| 24 | 2405 | 2399 | 2336 | 2439 | 2300 | 2373 | 819 s |
| 25 | 2416 | 2380 | 2370 | 2466 | 2482 | 2288 | 737 s |
| 26 | 2408 | 2365 | 2408 | 2480 | 2347 | 2330 | 590 s |
| 27 | 2408 | 2372 | 2367 | 2473 | 2320 | 2372 | 598 s |
| 28 | 2429 | 2428 | 2349 | 2510 | 2490 | 2289 | 679 s |
| 29 | 2429 | 2428 | 2349 | 2510 | 2490 | 2327 | 686 s |
| 30 | 2456 | 2366 | 2370 | 2512 | 2479 | 2351 | 739 s |
