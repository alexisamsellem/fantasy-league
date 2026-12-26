# Essais de prévision, vague 1

## En bref

- **Un essai gardé : le n° 12, nouveau champion.** 2375 points par saison contre 2347, soit
  +0,75 point par journée (+0,08 ; +1,42). En calendrier caché, le vrai niveau : **+1,31 par
  journée (+0,66 ; +1,94), environ 50 points par saison**.
- **Deux modèles font 2392 points sans être gardés** (n° 15 et 17). Ils battent nettement le
  système en service (+1,20 par journée), mais pas assez sûrement le champion 12 (+0,45).
- **Les prévisions plafonnent.** Neuf versions différentes finissent entre 2371 et 2392. Une
  trentaine d'idées testées hors jeu n'y ajoutent rien de net. La suite des gains est ailleurs.
- Sans xG ni blessés, comme dans les saisons cachées, environ les trois quarts du gain restent.

## Essais jugés

Points par journée, intervalle à 90 % entre parenthèses. 12 parties par saison.

| N° | Changement | Points par saison | Contre le champion du moment | Contre le service réel | Verdict |
|---|---|---|---|---|---|
| 4 | Prévisions refaites | 2372 | +0,66 (−0,20 ; +1,47), 4/6 | le même | rejeté |
| 10 | n° 4 + note durable du joueur, modèle en morceaux, moitié linéaire | 2371 | +0,63 (−0,18 ; +1,42), 4/6 | le même | rejeté |
| **12** | **un tiers du modèle en service, deux tiers du n° 10** | **2375** | **+0,75 (+0,08 ; +1,42), 4/6** | le même | **gardé** |
| 13 | n° 12 + réseau de neurones et arbres à signaux neufs | — | — | — | trop long (600 s) |
| 15 | le même, rendu quatre fois plus rapide | 2392 | +0,45 (−0,01 ; +0,90), 4/6 | +1,20 (+0,50 ; +1,89), 5/6 | rejeté |
| 17 | neuf réseaux pour moitié du mélange, sans le modèle en service | 2392 | +0,45 (−0,08 ; +1,01), 4/6 | +1,20 (+0,37 ; +2,00), 4/6 | rejeté |
| 19 | n° 17 + forme corrigée de l'adversaire, cinq derniers matchs bruts | 2388 | +0,35 (−0,30 ; +1,01), 3/6 | +1,10 (+0,25 ; +1,96), 4/6 | rejeté |
| 20 | toutes les familles réunies | 2381 | +0,15 (−0,42 ; +0,71), 3/6 | +0,89 (+0,15 ; +1,64), 4/6 | rejeté |
| 22 | n° 12, exemples pesés selon la chance d'être acheté | 2372 | −0,09 (−0,46 ; +0,30), 3/6 | +0,66 (+0,00 ; +1,30), 5/6 | rejeté |
| 23 | n° 12 + achats de la foule plus lourds | — | — | — | trop long (machine chargée) |
| 24 | n° 23 relancé tel quel, sans score vu avant | 2375 | +0,00 (−0,35 ; +0,37), 4/6 | +0,75 (+0,11 ; +1,42), 4/6 | rejeté |

Le n° 12 a passé la règle de justesse, après deux essais très proches rejetés. Une part de chance
est possible : à rejouer sur des parties neuves avant l'examen.

## Ce qui a marché

1. **Retirer une part de chance de la cible.** Les arbres apprennent sur 30 % des buts et passes
   réels et 70 % des xG ; 60 % du match sans but encaissé est remplacé par sa probabilité. C'est le plus gros
   progrès hors jeu : erreur −0,13 au lieu de −0,10 pour le même modèle.
2. **Une note durable du joueur** (saison, saison passée, prix), multipliée par l'adversaire et le temps
   de jeu. Sur les joueurs à 8 M et plus, le mélange n° 10 gagne −0,31 d'erreur contre −0,10 pour le n° 4.
3. **Mélanger des modèles qui se trompent autrement.** Arbres seuls : mauvais capitaine. Linéaire seul :
   mauvaise erreur moyenne. Ensemble : bons sur les deux.
4. **De petits réseaux de neurones.** La meilleure famille prise seule, et la plus rapide.
5. **Réparer un trou des archives.** De la J1 à la J16 de 2022-23, xG, xA et titularisations valent zéro pour
   tout le monde. Le système en service les prend pour de vrais zéros. Son effet seul n'a pas été mesuré.

## Hors jeu

`recherche/labo_previsions.py` prévoit chaque saison avec un modèle qui ne l'a pas vue, puis mesure,
contre le système en service. « Tenue » : une équipe refaite de zéro chaque journée puis gardée cinq
journées, en points par journée. Elle annonce le mieux le jeu, mais elle est optimiste.

| Modèle | 21 préférés | Erreur, 8 M et plus | Erreur, achetables | 3 premiers | Équipe tenue |
|---|---|---|---|---|---|
| n° 4 | +0,07 | −0,10 | −0,10 | +0,24 | +0,60 (+0,27 ; +0,94) |
| n° 10 | +0,10 | −0,31 | −0,14 | +0,27 | +1,07 (+0,71 ; +1,47) |
| **n° 12** | +0,08 | −0,24 | −0,12 | +0,31 | +0,83 (+0,61 ; +1,09) |
| n° 15 | +0,12 | −0,25 | −0,15 | +0,35 | +1,04 (+0,68 ; +1,41) |
| n° 17 | +0,14 | −0,30 | −0,18 | +0,39 | +1,22 (+0,80 ; +1,69) |
| n° 20 | +0,12 | −0,30 | −0,18 | +0,43 | +1,08 (+0,67 ; +1,54) |

Mesures faites sur mes versions de travail, presque identiques aux fichiers jugés ; le n° 10 a été
vérifié sur le fichier lui-même. L'erreur moyenne du système en service est de 9,57.

### Idées écartées hors jeu, sans aller au juge

| Idée | Résultat |
|---|---|
| Se méfier des joueurs où les modèles se contredisent (C5) | pire : erreur +0,05 à +0,33, capitaine −0,06 à −0,27 |
| Garder une part de la prévision de la semaine passée | pire : la dernière prévision est la meilleure |
| Corriger chaque joueur par ses erreurs passées de la saison | rien : −0,01 à −0,44 de gain sur les joueurs chers |
| Coups de pied arrêtés, prévision officielle FPL, retours de blessure, rotation, points concédés, avant-dernière saison (P7, P10, P11, T9) | un par un : rien de net |
| Un modèle par poste, un par distance, courbes (P4, P16) | rien de net |
| Arbres sans la foule | moins bons : −0,08 d'erreur au lieu de −0,13 |
| Modèle spécial pour les cinq premières journées | erreur un peu plus basse en J1, préférés inchangés |
| Apprendre sans xG pour jouer une saison sans xG | rien : le modèle supporte déjà leur absence |
| Médiane au lieu de moyenne | moins bon capitaine (−0,09) |

Apprendre directement le classement (C8) n'a pas été mesuré : le calcul a été coupé, faute de mémoire.

## Sans xG et sans blessés

Contre le système en service privé des mêmes données, six saisons, équipe tenue :

| | Tout connu | Sans xG ni blessés |
|---|---|---|
| Champion n° 12 | +0,83 | **+0,62 (+0,33 ; +0,91)**, 5/6 |
| Essai n° 17 | +1,22 | **+0,82 (+0,47 ; +1,20)**, 3/6 |

- L'option `--sans-cotes` existe, mais je ne l'ai pas lancée.
- Les xG de la saison précédente sont restés visibles : cette épreuve est un peu trop facile.
- **Piège corrigé à partir du n° 10** : un arbre qui a toujours vu l'état des joueurs prend son absence pour
  « ne jouera pas ». Une journée d'entraînement sur cinq est donc montrée sans relevé.

## Limites

- Les constantes de force des clubs (`A_PRIORI`) viennent des six saisons, celle jouée comprise. Elles
  changent très peu quand on en retire une. C'est une petite entorse, à dire avant l'examen.
- J'ai choisi hors jeu parmi une cinquantaine de variantes sur ces mêmes six saisons : les gains hors
  jeu sont donc flattés.
- 2025-26 est la saison la plus faible des essais 17 à 20 : les modèles y ignorent la contribution
  défensive. Ajoutée hors jeu, elle y retire 0,13 d'erreur.
- Machine chargée : les essais lourds approchent 600 s. Partir de `prev-05.py` (arbres rapides).
- Le banc hors jeu a pris 10 à 50 minutes par fichier sur machine chargée, pas une ou deux. Durée sur
  machine libre non mesurée.

## Les cinq suivants

1. **Jokers et décisions sur les prévisions du n° 17**, pas sur celles du n° 12 : point de départ plus haut.
2. **Contribution défensive dans le n° 17**, jugée sur 2025-26 seule (code prêt : `bloc-def.py`).
3. **Rejouer les n° 12, 15 et 17 sur des parties neuves** (12 à 35) pour savoir lequel est vraiment le meilleur.
4. **Statut de titulaire sur cinq semaines** : la seule grosse réserve (237 points si on savait tout). Il
   faut une source neuve, par exemple l'historique complet des relevés de blessés et des transferts de clubs.
5. **Prévoir l'écart autour de la moyenne** (chance d'un gros score) pour le capitaine et le triple capitaine.

Fichiers : `data/recherche/prev-01.py` à `prev-10.py` ; scripts dans `data/recherche/labo-prev/scripts/`.
