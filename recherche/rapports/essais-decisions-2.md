# Décisions, vague 2 : réunion 3, puis idées neuves

12 parties par saison au juge, six saisons. « Caché » : calendrier connu à l'époque, le vrai cas des mails.
**Base choisie avant de jouer la vague : l'essai 25** (prévisions de l'essai 17 sans fuite + plan de l'essai 21).
C'était le plus haut total en normal comme en caché, même sans être champion.

## En bref

- **Nouveau champion : l'essai 28.** 2416 points par saison en normal, **2387 en caché** ; l'essai 12 faisait 2375 et 2356.
- **D'où vient le gain** : surtout de la réunion 3 (+25 en normal, +22 en caché), un peu de l'idée neuve (+15 et +9).
- **Idée neuve gardée** : un titulaire absent est remplacé par le banc. À points prévus égaux, un joueur incertain vaut donc
  un peu plus.
- **Les autres idées ne donnent rien de mesurable.** Presque tout tient entre −6 et +5 points par saison. Les décisions sont
  proches de leur plafond, pour ces prévisions.
- Deux essais au juge au lieu de six à huit : aucune autre idée n'a passé le tri hors jeu.

## Essais du journal

| N° | Essai | Normal | Contre l'essai 12, par journée | Saisons | Caché | Contre l'essai 12, par journée | Verdict |
|---|---|---|---|---|---|---|---|
| 25 | Réunion 3 | 2400 | +0,66 (−0,18 ; +1,53) | 3/6 | 2378 | +0,58 (−0,20 ; +1,35), 5/6 | rejeté |
| **28** | **Essai 25, remplacements comptés joueur par joueur** | **2416** | **+1,07 (+0,24 ; +1,94)** | 4/6 | **2387** | **+0,81 (+0,06 ; +1,55), 5/6** | **gardé** |

| Contre l'essai 12, par saison | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Moyenne |
|---|---|---|---|---|---|---|---|
| Essai 28, normal | +47 | +32 | −35 | +57 | **+212** | **−70** | +41 |
| Essai 28, caché | +32 | +42 | +5 | +39 | **+114** | **−49** | +30 |
| Essai 28 contre essai 25, normal | +14 | +48 | −21 | +44 | +7 | +1 | +15 |

Contre le système en service réel, l'essai 28 fait +1,82 par journée (+0,86 ; +2,83), soit +69 par saison.

## Réunion 3 (essai 25)

- Annoncée d'avance, aucun réglage, un seul passage au juge.
- `prevision-17-propre.py` vérifiée avant de jouer : mêmes prévisions que l'essai 17 à 0,02 point près (une saison, trois journées).
- Rejouée au labo sur 12 autres parties par saison. Les 24 parties réunies, contre l'essai 12 : +26 par saison en normal
  (+0,67 par journée ; −0,12 à +1,52) et +25 en caché (+0,67 ; −0,08 à +1,40).

## Essai 28 : les remplacements, joueur par joueur

- Le système comptait la prévision du titulaire, mais pas les points de celui qui entre quand il ne joue pas. Le plan ajoute
  maintenant, pour chaque semaine : chance de ne pas entrer × 2 points, et × 4 points pour le brassard (le vice-capitaine).
- Les deux nombres (2 et 4) sont des ordres de grandeur fixés d'avance. Je n'en ai pas essayé d'autres.
- La chance d'entrer en jeu vient du modèle déjà présent dans l'essai 17. Elle est bien réglée : prévu 65 %, réel 64 % ; 86 % et 84 % ; 97 % et 95 %.
- **Hors jeu, avant le juge** (12 parties neuves, contre l'essai 25) : +14 (±9, une erreur-type) en normal et +12 (±11) en caché, 4 saisons sur 6,
  sans dépendre de 2024-25. En points attendus : +4 et 0 seulement.
- **Ma lecture** : l'idée est juste, mais son vrai gain est plutôt de 0 à +10 que de +15. Elle a fait passer la règle à la réunion 3,
  qui était tout près. Le champion est solide parce que ses trois morceaux gagnent, pas parce que celui-ci est grand.

## Idées écartées hors jeu

Écarts par saison contre la base, en **points attendus à la deadline**, remplacements compris quand c'est noté « + ».
± : une erreur-type entre saisons.

| Idée | Ce qui a été fait | Normal | Caché | Conclusion |
|---|---|---|---|---|
| **a. Plusieurs tirages : les modèles du mélange** | Cinq futurs, un par modèle. Jusqu'à six premiers pas possibles, chacun jugé sur les cinq futurs, la suite du plan s'y adaptant (6 parties) | +2 (±3) | +4 (±3) | 3 saisons sur 6 ; il ne change qu'une décision sur 32 (une partie) et coûte six fois le temps de calcul |
| **b. Agir ou attendre** | 12 futurs simulés : la prévision d'un joueur bouge en une semaine comme on l'a mesuré sur les autres saisons. Seuil fixe réduit de moitié, puisque l'attente est comptée à part (6 parties, contre l'essai 28) | −6 + (±3) | −1 + (±4) | 1 et 2 saisons sur 6, huit fois plus lent. Le seuil réduit seul donne −3 et −4 : simuler ne fait pas mieux que le seuil fixe |
| **c. Dates de jokers et transferts ensemble** | 24 calendriers de jokers au hasard, le plan averti à chaque fois | meilleur des 24, choisi après coup : +11 | +13 | Le plafond est trop bas. Nos dates battent déjà le hasard de 28 à 30 points |
| **d. Départ en vue d'un wildcard** | Même mesure : premier wildcard entre J2 et J5, J6 et J10, J11 et J15, J16 et J19 | +5, +12, −6, −11 | +1, +12, −6, −10 | La règle actuelle le met déjà en J9 dans la plupart des cas |
| **e. Effectif flexible** | Régression : que valent, cinq à neuf semaines plus tard, banque, prix, clubs, banc ? Seul le banc comptait. Banc plus lourd à la fin du plan (12 parties) | +2 (±1) | +1 (±1) | Trop petit |
| **f1. Onze et ordre du banc choisis en comptant les remplacements** | Même effectif, tous les onze possibles (6 parties) | −1,5 + (±2) | −0,6 + (±1) | Rien |
| **f2. Joueurs blessés ou incertains** | Voir ci-dessous (12 parties) | −1 + (±2,5) | 0 + (±2) | Rien, malgré un vrai biais |

**Le hasard des dates (c)** : pour 2021-22 en caché, le hasard bat nos dates de 11 points en moyenne. C'est la seule saison dans ce cas.

**Les blessés (f2), un biais réel mais sans effet.** Le modèle sait déjà qu'un joueur est touché, par ses minutes et par la foule. On
le punit ensuite une seconde fois avec la présence annoncée. Part de la prévision ordinaire vraiment marquée, et part utilisée :

| Statut annoncé | Cette semaine | +1 | +2 | +3 | +4 |
|---|---|---|---|---|---|
| Absent, sans date de retour : vrai / utilisé | 0,13 / 0,04 | 0,54 / 0,06 | 0,77 / 0,07 | 0,94 / 0,07 | 1,13 / 0,07 |
| Annoncé à 25 % | 0,41 / 0,27 | 0,52 / 0,99 | 0,76 / 1,00 | 0,92 / 1,00 | 0,91 / 1,00 |
| Annoncé à 50 % | 0,87 / 0,53 | 0,87 / 0,99 | 1,00 / 1,00 | 1,12 / 1,00 | 1,13 / 1,00 |
| Annoncé à 75 % | 0,98 / 0,77 | 1,05 / 1,00 | 1,14 / 1,00 | 1,18 / 1,00 | 1,13 / 1,00 |

La table, refaite sans la saison jouée, bouge très peu. Mais la corriger donne −9 points réels (±12), et zéro en points attendus :
ces joueurs sont rarement au bord d'un choix. À signaler au worker prévisions, sans en attendre de points.

## Ce que j'en retiens

1. **Les prévisions sont justes en moyenne, donc le plan sur la prévision moyenne est presque le meilleur.** Un tirage de plus ou une prudence
   de plus n'a rien à corriger. La prévision d'un joueur change peu en une semaine (médiane +2 %) et ne s'annonce pas.
2. **Le tri hors jeu a été utile.** À deux parties, le banc de fin de plan gagnait +8 et l'attente simulée +3 à +8 ; avec plus de parties, il ne reste rien. Ne rien conclure sous six parties, même
   en points attendus.
3. **La suite est dans les prévisions**, et d'abord en 2025-26, où l'essai 28 perd 70 points sur l'essai 12.

## Limites

- **2024-25 pèse lourd** : sans elle, l'essai 28 ne gagne que +6 par saison sur l'essai 12 en normal et +14 en caché.
- Un essai nul passe environ 6 fois sur 100, et 28 essais ont été joués. À rejouer sur les parties 12 à 35 avant l'examen : je n'y ai pas touché.
- L'essai 28 change plusieurs choses à la fois contre l'essai 12 : prévisions, plan, remplacements.
- Saisons cachées : sans relevés de blessés, la chance d'entrer vient du modèle seul. Je ne l'ai pas testé dans ce cas.

## Refaire

`python3 -m recherche.labo_decisions preparer`, puis `jouer FICHIER "REGLAGE=valeur;..."`. Les scripts de mesure sont dans
`recherche/labo_decisions_outils/` (lancer avec `PYTHONPATH=.`) ; ils lisent des copies figées dans `data/recherche/labo-decisions/`.
