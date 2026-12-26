# Essais de prévision, vague 2

Écrit le 26/12/2026. Points par journée, intervalle à 90 % entre parenthèses, 12 parties par saison.

## En bref

- **Aucun nouveau champion.** Quatre essais jugés (n° 26, 27, 29, 30), au lieu des 8 à 12 demandés. Une vingtaine d'idées ont été
  mesurées hors jeu, aucune n'y gagne nettement. Envoyer quand même des essais nuls au juge aurait surtout créé de faux gagnants
  (6 fois sur 100 chacun).
- **Le plus prometteur est le n° 30** : champion 28 + contribution défensive + signaux de titulaire. Rejeté en calendrier normal,
  +0,18 (−0,23 ; +0,59), mais **+0,49 (+0,06 ; +0,93) en calendrier caché**, le vrai niveau : environ 2405 points contre 2387.
- **La faiblesse de 2025-26 a deux causes** : un barème oublié (la contribution défensive) et le plan de transferts, qui y perd à lui
  seul 45 points. Les réseaux n'y sont pas plus sûrs d'eux que l'essai 12.
- **La mesure « équipe tenue » de la vague 1 trompait.** Corrigée, elle ne montre plus aucun progrès au-dessus de la base 17.

## Essais jugés

| N° | Changement | Normal | Contre le champion du moment | Caché, contre ce champion | Verdict |
|---|---|---|---|---|---|
| 26 | base 17 propre + 20 signaux de titulaire dans les réseaux | 2390 | +0,39 (−0,13 ; +0,93), 4/6 | −0,04 (−0,58 ; +0,48) | rejeté |
| 27 | base 17 propre + contribution défensive | 2385 | +0,27 (−0,40 ; +0,93), 4/6 | +0,20 (−0,48 ; +0,90) | rejeté |
| 29 | champion 28 + contribution défensive | 2422 | +0,17 (−0,18 ; +0,50), 1/6 | +0,20 (−0,17 ; +0,56) | rejeté, attendu |
| 30 | champion 28 + défense + signaux de titulaire (réunion annoncée d'avance) | 2423 | +0,18 (−0,23 ; +0,59), 4/6 | **+0,49 (+0,06 ; +0,93)**, 4/6 | rejeté |

Les n° 26 et 27 ont été joués contre l'essai 12, les n° 29 et 30 contre l'essai 28. Contre le système en service réel, le n° 30 fait
+2,00 (+1,05 ; +2,98) en normal.

## Étape 0 : la base propre

`recherche/bases/prevision-17-propre.py`. **Six saisons jouées en 228 et 234 s** (n° 26 et 27, avec un petit ajout chacun), contre 342 s pour
l'essai 17. Le champion 28 et les n° 29 et 30 gardent les anciens arbres, plus lents : 261 à 290 s.

| Constante | Ce qui a été fait |
|---|---|
| `A_PRIORI`, force des clubs | recalculée à chaque saison jouée, sur les cinq autres. Elle bouge peu : 0,17 à 0,28 au lieu de 0,23 |
| buts et passes attendus par poste et prix (`talent`) | étaient des nombres ronds choisis à la main ; maintenant mesurés sur les cinq autres saisons |
| arbres | un tiers de calcul en moins ; erreur identique à 0,001 près |

**Restent choisis en ayant vu les six saisons** : poids des cotes et des xG, demi-vie, poids des familles, part de chance gardée,
taille des modèles. Ce sont des réglages d'ensemble, pas des mesures d'une saison ; les refaire sans la saison jouée demanderait six
recherches complètes. À dire avant l'examen.

Autre point ancien, non corrigé : une saison d'entraînement contient le total de la saison d'avant, qui peut être la
saison jouée. Le système en service fait pareil.

## Le défaut de la mesure hors jeu

« Équipe tenue » bouge chaque prévision de 12 %. Le juge ne la bouge que de 5 %. Avec 12 %, la mesure récompense ce qui résiste au
bruit, pas ce qui prévoit mieux. Exemple : gonfler exprès les meilleures prévisions semblait très bon.

| Équipe tenue, points sans chance | Bruit 12 % | Bruit du juge, 5 % |
|---|---|---|
| gonfler de moitié tout ce qui dépasse 3 points | +0,25 (+0,13 ; +0,37) | **−0,23 (−0,37 ; −0,10)** |
| signaux de titulaire | +0,16 (+0,08 ; +0,25) | −0,02 (−0,13 ; +0,09) |

Deux outils nouveaux dans `recherche/labo_vague2.py` :
- `BRUIT_JUGE=1` : le bruit du juge ;
- des **points sans chance** (xG, probabilité de ne pas encaisser) à la place des points réels : intervalle un tiers plus étroit.

**Précision réelle** : deux versions presque identiques de la base s'écartent de 0,17. Sous ±0,2 par journée (8 points par saison), ce banc ne voit rien.
Son intervalle affiché est trop optimiste.

## Idées mesurées hors jeu

Équipe tenue, points sans chance, contre la base 17 propre. Un astérisque : bruit du juge ; sinon, ancien bruit.

| Idée | Résultat | Décision |
|---|---|---|
| **1. Titulaire sur cinq semaines** : statut quand il est disponible, rivaux valides, retour daté, rythme, nouveaux venus | erreur sur « jouera 60 minutes » 0 à −0,2 % seulement, selon la distance. Erreur en points −0,01, 6/6 | jugée (26, 30), sur l'ancienne mesure |
| **2. Niveau durable après le modèle** | le passé n'annonce rien : pente 0,14 sous 5,5 M, −0,07 de 7,5 à 9,5 M, 0,04 au-dessus, signe changeant selon les saisons | écartée |
| **3. Mélange réglé sur les points**, deux poids, 12 réglages | sur la saison laissée dehors : +0,05, 3/6. Le meilleur mélange change à chaque saison | écartée |
| **4. Apprendre le classement** (35 % des groupes, mémoire suffisante) | −0,97 (−1,31 ; −0,67)*, 0/6 | écartée |
| 4 bis. Écart à la moyenne du jour et du poste | −0,07 (−0,22 ; +0,06)* | écartée |
| **5. Chance d'un gros score** pour le capitaine | parmi les dix premiers, elle choisit moins bien : 6,9 à 7,4 points par capitaine contre 7,5 | écartée |
| 5 bis. Modèle appris sur les bons joueurs seuls | capitaine 7,3 contre 7,5 | écartée |
| **6. Contribution défensive**, 2025-26 seule | **+1,80***, soit +68 points sur cette saison (non prouvé pour une seule saison) | jugée (27, 29, 30) |
| **7. Réanalyse (météo)** : apprendre sur la moyenne des dix matchs suivants, moins bruitée | −0,21 (−0,45 ; +0,01)* sur une version allégée, autant que cette version sans réanalyse | écartée |
| 7 bis. Analogues (météo) : moyenne des situations passées semblables | −0,24 et −0,44 en mélange | écartée |
| Points du match réécrits par un modèle à partir des statistiques | −0,08 (−0,26 ; +0,09)* | écartée |
| Réseau à plusieurs tâches (présence, attaque, défense, bonus) | −0,03 (−0,15 ; +0,09)* | écartée |
| Prévoir d'un coup la somme des cinq journées | −0,13 (−0,23 ; −0,04) contre la version « titulaire » | écartée |
| Corriger les biais par poste, prix et distance | −0,14 (−0,29 ; 0,00)* | écartée |
| Saison passée match par match (statut et forme de fin de saison) | −0,18 (−0,34 ; −0,02)* ; l'erreur monte même de la J2 à la J4 | écartée |
| Remettre le modèle en service, 15 % puis 33 % | −0,02 et −0,21* | écartée |
| Tout mélanger | −0,16 (−0,27 ; −0,06)* | écartée |
| Une seule famille : réseaux, linéaire, morceaux, arbres | −0,31 à −0,45* | le mélange de base reste le meilleur |

## Pourquoi 2025-26 perd 70 points

Essai 12 : 2359 points cette saison. Champion 28 : 2289.

| Étape | Points | Lecture |
|---|---|---|
| Prévisions 12 → 17 | −26 | hors jeu, les deux se valent cette saison (+0,06 par journée pour l'essai 12*) |
| Plan de transferts (17 → 25) | −45 | même prévision à la fuite près : la perte vient des décisions |
| Remplacements (25 → 28) | +1 | |

- **Barème oublié : vrai.** Tous nos modèles sous-estiment les défenseurs de 0,5 point par match cette saison (service 0,56 ; essai 12 0,52 ;
  base 17 0,52), contre −0,09 à +0,16 les deux saisons d'avant. Avec la correction : 0,14.
- **Effet sur l'équipe** : les titulaires du champion 28 marquent 75 points de contribution défensive, ceux de l'essai 12 90, ceux du n° 27 **174**.
- **Réseaux trop sûrs : non.** Un point prévu en plus en vaut 0,78 en réel pour la base, 0,75 pour l'essai 12.
- **Le reste ressemble à de la chance** : une seule saison, 35 à 87 points d'écart-type d'une partie à l'autre, et surtout les milieux
  (−76 points contre l'essai 12). La baisse due au plan est à regarder côté décisions.

**Remède : la contribution défensive.** Il a un sens au-delà de cette saison, car la règle existe toujours en 2026-27. Les cinq saisons d'avant ne
bougent pas d'un point. Il rend +38 points en 2025-26 en normal et +45 en caché (n° 29), sans réglage nouveau. Limites : quelques nombres de la
recette ont été choisis sur 2025-26 par un autre worker, et sa vérification sur 2026-27 donnait −17 en 16 journées (−45 ; +15).

## Ce que j'ai appris

1. **Les prévisions sont au plafond de nos données.** Autres cibles, autres modèles, autres signaux : tout tombe à ±0,2 par journée.
2. **Savoir qui sera titulaire vaut cher, mais ne se lit pas dans le passé.** Vingt signaux de plus retirent au plus 0,2 % d’erreur. Il faut une vraie
   information neuve : compositions annoncées, conférences de presse.
3. **L'erreur moyenne est honnête, l'équipe est capricieuse.** Un modèle change de joueurs pour un rien, et le score suit le hasard.

## Limites et écarts

- Quatre essais jugés au lieu de 8 au moins, pour la raison dite plus haut.
- Le n° 26 a été choisi avec l'ancienne mesure, avant de découvrir son défaut. Sur la bonne, il n'aurait pas été envoyé.
- Le n° 30 contient ces mêmes signaux. Ce n'est pas un réglage voisin du n° 26, mais une réunion annoncée avant de jouer.
- Le n° 30 est le seul des quatre à gagner en caché : une part de chance est probable.
- Certaines lignes du tableau n'ont que l'ancien bruit. Aucune n'y était assez bonne pour être refaite.
- Non refait : l'épreuve sans xG ni blessés, utile avant l'examen.

## Suite conseillée

1. **Décision à prendre** : brancher la contribution défensive dans les mails comme correction de barème, même si la règle de garde ne peut pas l'accepter.
2. Si l'on rejoue des parties neuves, comparer le champion 28 et le n° 30 : le caché suggère +18 points.
3. Ne plus lancer d'essais de prévision sans donnée nouvelle.
4. Côté décisions : comprendre pourquoi le plan perd 45 points en 2025-26.

## Refaire

- Greffes : `recherche/greffe_titulaire.py` et `recherche/greffe_defense.py`, dans cet ordre, sur le champion : cela redonne le n° 30.
- Banc : `python3 -m recherche.labo_vague2 preparer` (26 s), puis les scripts de `recherche/labo_vague2_outils/` (voir `LISEZMOI.md`).
- Signaux de titulaire : `recherche/labo_titulaire.py`.
