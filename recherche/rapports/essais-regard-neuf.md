# Regard neuf : apprendre la décision, un modèle de match, et retirer la chance

Écrit le 26/12/2026. 12 parties par saison au juge ; « caché » : calendrier connu à l'époque, le vrai cas des mails.
Base : le champion 28 (2416 en normal, 2387 en caché). Écarts par journée, intervalle à 90 % entre parenthèses.

## En bref

- **Aucun nouveau champion.** Six essais jugés (31 à 35, et 38), tous rejetés. L'essai 28 reste devant.
- **Le meilleur est la réunion 5 (essai 38)** : 2422 en normal, 2399 en caché, soit +6 et +12 points par saison. Non prouvé.
  Presque tout vient de 2025-26, donc de la contribution défensive. Hors 2025-26, je ne vois rien de sûr.
- **Régler la politique directement sur les points ne marche pas** : le gain appris sur cinq saisons devient une perte sur la sixième.
- **Outil neuf, utile à tous** : relire les parties déjà jouées en retirant une part de la chance. Il dit que le progrès du champion vient de son
  plan de transferts, et que la contribution défensive vaut 64 à 81 points en 2025-26, pas 38 à 45.

## Essais jugés

| N° | Essai | Normal | Contre le champion 28 | Saisons | Caché | Contre le champion 28 | Verdict |
|---|---|---|---|---|---|---|---|
| 31 | Match joué des milliers de fois, un tiers du mélange | 2414 | −0,05 (−0,51 ; +0,42) | 4/6 | 2384 | −0,08 (−0,52 ; +0,38) | rejeté |
| 32 | Valeur apprise d'un effectif au bout du plan | 2409 | −0,17 (−0,54 ; +0,20) | 3/6 | 2392 | +0,14 (−0,20 ; +0,49) | rejeté |
| 33 | Trois oublis : buts des absents, suspensions, retours | 2401 | −0,38 (−0,67 ; −0,07) | 2/6 | 2374 | −0,33 (−0,65 ; −0,01) | rejeté |
| 34 | Réunion 4 : 31 + 32 + contribution défensive | 2415 | −0,03 (−0,60 ; +0,55) | 3/6 | 2397 | +0,28 (−0,22 ; +0,82) | rejeté |
| 35 | La saison en cours corrige le modèle | 2398 | −0,48 (−0,91 ; −0,06) | 1/6 | 2380 | −0,17 (−0,60 ; +0,27) | rejeté |
| **38** | **Réunion 5 : essai 30 + match joué + valeur d'effectif** | **2422** | +0,15 (−0,36 ; +0,68) | 3/6 | **2399** | +0,33 (−0,13 ; +0,81) | rejeté |

Réunion 5, annoncée à 23 h 30, avant d'être mesurée (ses pièces ont été choisies sur la relecture ci-dessous) : essai 30 (champion + défense + statut de titulaire) + match joué + valeur
d'effectif. Règle fixée d'avance : elle ne va au juge que si, sur 12 parties neuves du labo (100 à 111), elle gagne au moins
10 points par saison, chance retirée, dans les deux calendriers.

## Relire les parties sans la chance

Le hasard des matchs cache les petits gains. J'ai donc relu les parties **déjà jouées** par le juge, sans rien rejouer, en comptant les
buts et passes attendus au lieu des buts et passes, et la probabilité de ne pas encaisser au lieu du résultat. L'écart d'une partie à
l'autre tombe de 56 points à 40. Une commande : `python3 -m recherche.relire_sans_chance 28 12 25 30`.

Contre le champion 28, par journée :

| N° | Essai | Réel, normal | Sans chance, normal | Réel, caché | Sans chance, caché |
|---|---|---|---|---|---|
| 12 | Ancien champion | −1,06 | −0,89 | −0,80 | −0,60 |
| 17 | Réseaux, ancien plan | −0,62 | −0,70 | — | — |
| 21 | Plan qui voit les jokers | −0,50 | −0,18 | −0,64 | −0,28 |
| 25 | Réunion 3 | −0,41 | −0,14 | −0,23 | −0,12 |
| 29 | Champion + défense | +0,16 | +0,28 | +0,20 | +0,36 |
| 30 | Champion + défense + titulaire | +0,18 | +0,29 | +0,48 | +0,40 |
| 31 | Match joué | −0,05 | +0,02 | −0,06 | +0,13 |
| 32 | Valeur d'effectif | −0,17 | +0,01 | +0,14 | +0,18 |
| 33 | Trois oublis | −0,38 | −0,18 | −0,32 | −0,23 |
| 34 | Réunion 4 | −0,02 | +0,15 | +0,29 | +0,42 |
| 35 | Saison en cours | −0,47 | −0,28 | −0,17 | +0,02 |
| 38 | Réunion 5 | +0,16 | +0,37 | +0,34 | +0,52 |

Ce que cela change :
- **Le champion est confirmé** contre l'ancien : l'essai 12 reste loin derrière, dans les deux lectures.
- **Son progrès vient du plan** (21 contre 12 : +0,7 en normal, +0,3 en caché), à peine des prévisions (17 contre 12 : +0,2) ni des remplacements (28 contre 25 : +0,13).
- **La contribution défensive est la seule pièce nette** : +1,7 (normal) et +2,1 (caché) par journée en 2025-26, soit 64 à 81 points
  sur la saison, au lieu des 38 à 45 comptés en points réels. Prudence : une seule saison, une recette en partie choisie sur elle, et −17 points
  en 16 journées de 2026-27 (`defense.md`).

Limites : avant 2022-23 les xG n'existent pas, tirs dangereux et buts les remplacent ; bonus, arrêts et minutes gardent leur chance ;
les saisons restent six. Ce n'est pas un verdict : la règle de garde ne change pas.

## Les pistes, une par une

| Piste | Ce qui a été fait | Résultat |
|---|---|---|
| **1. Apprendre la politique** | 17 réglages tirés au hasard à chaque partie (1008 parties), une seule régression pour les mesurer tous, choix fait sans la saison jouée | **Écartée.** Rejouée 12 fois par saison : −13 en normal, −27 en caché (sans chance : −12 et −15). Un gain prévu de +13 sur les saisons d'apprentissage devient une perte ailleurs |
| **2. Valeur d'un effectif** | 6636 situations de ces mêmes parties : que marque-t-on cinq à neuf journées plus tard ? | À points prévus égaux, un effectif plus possédé par les managers marque plus : +0,5 par journée par écart-type (±0,3). **Essai 32** : environ +5 par saison sans chance, non prouvé |
| **3. Comité de plans** | Les cinq modèles font chacun leur plan et votent le transfert | **Écarté.** −9 (±10) en normal et −12 (±5) en caché, 6 parties ; sans chance, −1 et −8 |
| **4. Régimes de saison** | Repos, charge, Europe, enjeu, clubs condamnés, J1 | **Écartés.** Un titulaire d'un club sans enjeu joue moins (−4,7 % de chances de 60 minutes, ±1,6), mais ce fait ne retire rien à l'erreur. J1 : prévisions trop basses, classement juste ; un modèle à part ne classe pas mieux |
| **5. Match complet** | Buts de chaque club selon les cotes, partagés entre les joueurs présents, bonus partagés entre les 22, 2000 tirages par match | Le modèle le plus indépendant trouvé (corrélation 0,93 avec le mélange, contre 0,98 et plus entre les autres). Son poids idéal est stable : 0,34 (±0,04), six saisons sur six. Erreur −0,4 % le jour même, 6/6. **Essai 31** : pas de points visibles |
| **6. Corrélations** | Banc et capitaine relèvent de la moyenne seule ; un vice du même match qu'un capitaine ne change rien, sauf match reporté après la deadline | **Non jouées** : un autre worker a déjà mesuré zéro pour le onze et le banc choisis avec les absences |

Mes ajouts :

| Idée | Résultat |
|---|---|
| **Balayer les erreurs** pour trouver ce que les modèles ne lisent pas | Trois faits vrais. Quand un attaquant manque, ses coéquipiers marquent plus (6/6). À quatre jaunes, 10 % de matchs manqués en plus à J+1 et J+2 (±2,7). Un absent de longue date remonte après une semaine (6/6). **Essai 33** : ils ne rapportent rien, car ils touchent peu de nos joueurs |
| **La saison en cours corrige le modèle** | Erreur −0,6 % le jour même, mais presque toute en 2025-26. **Essai 35** : perd, même en 2025-26. Plus juste en moyenne, moins bon pour choisir |
| Carrière du joueur, plusieurs saisons | Un joueur sous-estimé une saison ne l'est pas la suivante : pente 0,03 (±0,08). Écartée |
| Prévoir ce que la foule fera dans trois semaines | Le signal annonce une baisse, minuscule (−0,06 point par écart-type). Écartée |
| Triple capitaine selon un seuil appris | +2 à +3 par saison (±5). Écarté |

## Ce que j'en retiens

1. **Le paysage des décisions est plat.** Autour du champion, 17 réglages bougés ensemble ne donnent rien ; trop s'en éloigner coûte cher.
2. **Régler sur les points apprend le hasard**, même avec 1000 parties : six saisons ne suffisent pas.
3. **Un fait vrai ne suffit pas.** Trois pièces baissent l'erreur dans presque toutes les saisons, aucune ne donne de points visibles.
4. **Le juge ne voit rien sous 20 points par saison.** La relecture sans chance descend vers 10 à 15.

## Réunion 5 en détail

Écart avec le champion 28, en points par saison :

| Mesure | Normal | Caché |
|---|---|---|
| Labo, 12 parties neuves, sans chance (avant le juge) | +25 (±12) | +18 (±21) |
| Juge, sans chance | +14 | +20 |
| Labo, points réels | +18 (±14) | +5 (±21) |
| Juge, points réels | +6 | +13 |
| Juge, sans chance, **sans 2025-26** | 0 | +3 |

± : une erreur-type entre saisons. La réunion 5 perd 41 à 53 points sans chance en 2021-22 au juge, et en gagne 86 à 103 en 2025-26.

## Ce qu'il faudrait réunir

1. **La contribution défensive, d'abord.** C'est la seule pièce au gain net, et la règle existe toujours en 2026-27. La règle de garde ne peut pas
   l'accepter, car une seule saison bouge : c'est une décision pour l'utilisateur.
2. **Avec elle, la réunion 5** si l'on veut tout prendre : +10 à +20 par saison estimés, presque tous en 2025-26. Sinon le champion 28 + défense
   (essai 29) fait presque aussi bien, en bien plus simple. Je choisirais l'essai 29.
3. **Ne pas réunir** : politique apprise, comité, trois oublis, saison en cours.
4. **Aucune de ces pièces ne sert à l'examen** sur 2016-2020 : la contribution défensive n'y existait pas.

## Écarts et incidents

- Six essais jugés au lieu de 8 à 12. Politique, comité et régimes n'ont pas été envoyés : le tri les donnait nuls ou perdants.
- Le poids du match (un tiers) a été annoncé avant ses mesures ; trois autres poids et deux façons de le caler ont ensuite été regardés hors jeu.
  Le calage gardé (même niveau moyen par poste) était le meilleur des deux.
- La réunion annoncée à 22 h 27 contenait les trois oublis. Je les ai retirés après leur échec, avant de jouer.
- Le premier calcul du modèle de match décalait la 2022-23 (journée 7 annulée) ; corrigé avant tout essai.
- Plusieurs de mes calculs légers ont tourné à côté du juge (une minute chacun). Aucun essai n'a dépassé 600 s (269 à 361 s).
- Mes parties de labo (nuit du 26 au 27) ont tourné pendant deux jugements d'un autre worker (essais 36 et 37).
- L'essai 34 et l'essai 38 se ressemblent (deux pièces de plus). Le second était annoncé avec sa règle d'envoi avant toute mesure.

## Refaire

- Relecture : `python3 -m recherche.relire_sans_chance 28` (deux minutes ; il faut `labo_vague2 preparer`).
- Labo : `python3 -m recherche.labo_neuf` (`jouer`, `plan`, `preparer`, `rejouer`), 5 secondes par partie.
- Greffes sur le champion : `greffe_match.py`, `greffe_valeur.py`, `greffe_oublis.py`, `greffe_enligne.py`, `greffe_politique.py`, `greffe_comite.py`.
- Mesures : `recherche/labo_neuf_outils/` (`regimes`, `carriere`, `match`, `politique_choisir`, `valeur`, `oublis`, `enligne`, `triple`...).
