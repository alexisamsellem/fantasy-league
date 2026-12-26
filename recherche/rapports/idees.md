# Idées d'essais : passer de 2346 à 2600 points

75 essais classés, plus 5 paris déraisonnables. Écrit le 26/12/2026. Rien n'a été codé ni joué.

## À retenir

1. **À essayer d'abord** : P8 (apprendre surtout sur les joueurs achetables), P1 (buts attendus selon les cotes), C2 (ajouter le moteur au mélange), C5 (se méfier des prévisions isolées), J3 (joker = option), T2 (blessé = zéro, retour daté), J1 (wildcard pensé pour le banc renforcé), J2 (banc renforcé dès la 1re journée).
2. **Les plus gros gains isolés** : les jokers joués comme des options (J3), les cotes (P1) et le temps de jeu (T3).
3. **2600 est peu probable avec ces seuls essais.** La somme des gains pondérés par leur confiance fait environ 270 points, mais beaucoup d'essais visent les mêmes points. Mon estimation : +60 à +120 points réels, soit environ 2400 à 2470. Il faut au moins un pari déraisonnable réussi pour aller plus loin.
4. **Piège trouvé : la colonne `xP` des archives connaît l'avenir.** Ne jamais l'utiliser (détail plus bas).
5. **Le juge ne voit pas les petits gains.** Un essai à moins de 13 points par saison a peu de chances de passer seul.

Les gains sont **mes estimations**, sauf quand un chiffre de source est cité. Aucun n'a été mesuré dans le simulateur.

## Trois alertes avant de lancer les essais

**1. `xP` est contaminé.** Il ressemble à la prévision officielle d'avant-match. J'ai comparé, parmi les joueurs réguliers ayant joué, `xP` et les points de la même journée, une fois retirée la moyenne des trois matchs précédents. La corrélation va de 0,50 à 0,70 de 2020-21 à 2024-25. Les meilleurs modèles ont un R² d'environ 0,15, soit une corrélation proche de 0,39 : une vraie prévision d'avant-match n'atteint pas ce niveau. La colonne a très probablement été relevée après les matchs. En 2025-26 elle est vide ou nulle dans la plupart des journées.

**2. Les cotes de clôture arrivent après la deadline FPL.** La deadline précède le premier match de la journée ; la cote de clôture d'un match du lundi est fixée le lundi. Prendre les cotes relevées avant la deadline, ou compter la donnée comme inconnue. L'heure de relevé est à confirmer par la tâche C.

**3. Le bruit du juge.** D'après les intervalles du README, un gain doit dépasser environ :

| Type d'essai | Demi-intervalle à 90 %, par journée | Par saison |
|---|---|---|
| Changer un seul joker | 0,35 | 13 points |
| Changer la politique | 0,95 | 36 points |
| Changer le modèle | 1,7 | 65 points |

Donc un bon essai de modèle à +15 points sera souvent jeté à tort. Trois remèdes, sans toucher au juge :
- noter aussi l'erreur de prévision et les points réels des 20 préférés, pour trier les idées avant la partie ;
- réunir en **un seul essai annoncé d'avance** les idées positives mais non prouvées ;
- rejouer tout gagnant avec d'autres graines. Avec 60 essais sans effet et un seuil de 5 %, environ 3 passeraient par chance avant le filtre des 4 saisons sur 6.

## Ce qui a déjà échoué (README)

| Idée | Résultat | Essais concernés |
|---|---|---|
| Planifier cinq semaines d'un coup, jokers compris | +0,3 par journée (−0,7 ; +1,2), six réglages | X7, X12, J1 en partie |
| Arbres seuls | 2286 contre 2360 pour le mélange | ne pas refaire |
| Arbres sans la foule | 2215 | ne pas refaire |
| Forme sur 5 journées seule | 1975 | ne pas refaire |
| Prix seul | 1657 | ne pas refaire |
| Savoir qui sera totalement absent | +0,2 (−0,5 ; +0,9) | plafonne T1, T2, T5 |

## L'article de Rieseberg en 10 lignes

1. Il distingue vitesse, hauteur, profondeur et largeur ; la vitesse est la moins intéressante.
2. **Hauteur** : viser le résultat final. Ici, les points de la saison, pas l'erreur de prévision.
3. Donc juger ensemble prévisions, transferts et jokers (J3, X12, pari 1).
4. **Profondeur** : utiliser les vrais outils des meilleurs, pas leur vocabulaire. Ici, solveur, cotes, calibration.
5. Partir de la matière brute : match par match, joueur par joueur (T3, P3, P7).
6. Se fixer un but déraisonnable et le traiter comme atteignable.
7. Attaquer ses propres certitudes avec les données. L'alerte `xP` vient de là.
8. Produire un savoir nouveau, puis le vérifier sur des données jamais vues.
9. Ne jamais laisser le modèle se juger lui-même : un juge extérieur et gelé.
10. **Largeur** : faire ce que fait un autre métier, sans jouer son rôle.

## La boucle de Karpathy

`autoresearch` tient en trois fichiers : un juge intouchable, un seul fichier modifiable, une consigne. Chaque essai dure 5 minutes, donne un seul score, puis il est gardé ou annulé. Tout est noté, plantages compris. Trois règles à reprendre : la référence d'abord, un essai de plus de 10 minutes est un échec, et **à score égal, le code le plus simple gagne**.

Une différence compte : sa mesure est peu bruitée, la nôtre l'est beaucoup. Garder tout ce qui monte un peu reviendrait ici à garder du hasard.

## Ce que font les meilleurs en FPL

| Qui | Méthode | Résultat chiffré |
|---|---|---|
| [FPL Review](https://docs.fplreview.com/the-model/projections/massive-data-model/) | Cotes, données fines, minutes attendues revues à la main, 1000 simulations | R² 0,151 sur les journées 1 à 21 de 2022-23. Un modèle « parfait » simulé ferait 0,146 en moyenne |
| [Ultimate Truth](https://docs.fplreview.com/articles/ultimate-truth/), mélanges | Moyenne de 6 modèles | R² 0,145, contre 0,148 pour le meilleur modèle seul et 0,140 pour des poids appris |
| [OpenFPL](https://arxiv.org/html/2508.09992v1) | Un ensemble de 50 modèles par poste, données publiques | Erreur sur les gros scores 5,142 contre 5,172 pour FPL Review ; moins bon sur les joueurs à zéro (0,818 contre 0,689). Testé sur 7 journées seulement |
| [Solveur](https://github.com/sertalpbilal/FPL-Optimization-Tools) ouvert de Sertalp | Programme linéaire, horizon 8, actualisation 0,9, transfert gardé 1,5, zéro transfert payant par défaut | Pas de résultat en points trouvé |
| [AIrsenal](https://github.com/alan-turing-institute/AIrsenal) | Modèle d'équipe + modèle de joueur, plan sur 3 journées | Un extrait de recherche du site Turing indique 1,7 M sur 6,3 M ; page non ouverte |
| [Matthews 2012](https://cdn.aaai.org/ojs/8259/8259-13-11787-1-2-20201228.pdf) | Décision séquentielle bayésienne | 1981 points sans a priori par joueur, 2022 avec, 2069 au mieux en moyenne sur 2010-11 : environ le premier centile |
| [lisovoy](https://fpl.hashnode.dev/fpl-solver) | Solveur sur toute la fin de saison, jokers compris | 98,8e centile à la 29e journée, une seule saison, résultat déclaré par l'auteur |

**Conséquence.** Les meilleurs modèles sont déjà proches du plafond de prévision. Les gains restants viennent donc surtout des minutes, des jokers et de la qualité des décisions. Le R² de notre modèle n'est pas mesuré sur le même échantillon : la comparaison reste à faire.

## Quatre métiers, quatre mécanismes

| Métier | Ce qu'il fait vraiment | Mécanisme testable |
|---|---|---|
| Parieur professionnel | Il prend le marché comme prévision et cherche ce que son modèle y ajoute. Benter combine les deux : 0,1218 (public), 0,1245 (modèle), 0,1396 (ensemble). Il juge ses paris contre la cote de clôture | P1, P2, C7, K3 ; cible sans chance P9 |
| Gérant de portefeuille | Il avance partiellement vers la cible à cause des coûts et préfère les signaux lents. Sur 14 modèles d'optimisation, aucun ne bat régulièrement la répartition égale | X2, X6, X8, X9, P16, C5 |
| Joueur de poker | Il retire la chance de l'évaluation : AIVAT réduit l'écart-type de 85 % et demande 44 fois moins de parties. Il s'écarte du jeu d'équilibre quand la foule se trompe. Il compte la valeur des coups futurs | J3 à J6 (options) ; mesure annexe du bruit ; T8, K4, E3 (foule) |
| Météorologue | Il réunit plusieurs prévisions, corrige leur biais, puis vérifie la calibration. EMOS améliore nettement les scores face à l'ensemble brut | C1, C3, C4, C6, T3 |

La recherche de variance pour elle-même n'est pas retenue : notre but est la moyenne de points, pas le classement.

**Attention à une source contraire** : FPL Review affirme que son modèle de buteurs bat les cotes de buteurs (R² 0,353 contre 0,321). C'est l'auteur qui juge son propre produit.

## Classement complet

Score = gain espéré × confiance ÷ coût (petit 1, moyen 2, grand 4). La confiance est la chance que le gain soit réel, pas la chance de passer le juge.

Dépendances : **B** = blessés datés et calendrier tel que connu ; **C** = cotes et Understat.

| Rang | Essai | Gain par saison | Confiance | Coût | Dépend de | Score |
|---|---|---|---|---|---|---|
| 1 | **P8** Apprendre surtout sur les joueurs achetables | +14 | 40 % | petit | aucune | 5,6 |
| 2 | **P1** Buts attendus selon les cotes | +22 | 50 % | moyen | C | 5,5 |
| 3 | **C2** Ajouter le moteur au mélange | +12 | 45 % | petit | aucune | 5,4 |
| 4 | **C5** Se méfier des prévisions isolées | +12 | 45 % | petit | mieux avec C3 | 5,4 |
| 5 | **J3** Joker = option | +24 | 45 % | moyen | B pour les doubles | 5,4 |
| 6 | **T2** Blessé = zéro, retour daté | +9 | 55 % | petit | B | 5,0 |
| 7 | **J1** Wildcard pensé pour le banc renforcé | +14 | 35 % | petit | aucune | 4,9 |
| 8 | **J2** Banc renforcé dès la 1re journée | +12 | 40 % | petit | aucune | 4,8 |
| 9 | **T3** Trois états de jeu | +20 | 45 % | moyen | aucune | 4,5 |
| 10 | **P6** Force des clubs en xG | +10 | 45 % | petit | C avant 2022-23 | 4,5 |
| 11 | **J4** Triple capitaine au meilleur match | +9 | 50 % | petit | B | 4,5 |
| 12 | **E3** Départ plus proche de la foule | +10 | 45 % | petit | aucune | 4,5 |
| 13 | **X4** Ne pas voir au-delà du wildcard | +8 | 55 % | petit | aucune | 4,4 |
| 14 | **P4** Un modèle par poste | +9 | 45 % | petit | aucune | 4,0 |
| 15 | **P16** Un modèle par distance | +9 | 45 % | petit | aucune | 4,0 |
| 16 | **K3** Capitaine selon les cotes | +9 | 45 % | petit | C | 4,0 |
| 17 | **P13** Décote de la journée double | +8 | 50 % | petit | aucune | 4,0 |
| 18 | **C3** Vingt arbres au lieu d'un | +8 | 50 % | petit | aucune | 4,0 |
| 19 | **X2** Valeur décroissante du transfert gardé | +8 | 50 % | petit | aucune | 4,0 |
| 20 | **T1** Blessures datées en variable | +12 | 60 % | moyen | B | 3,6 |
| 21 | **X5** Sauter la semaine du free hit | +6 | 60 % | petit | aucune | 3,6 |
| 22 | **X8** Ne bouger que si c'est net | +9 | 40 % | petit | C3 | 3,6 |
| 23 | **J9** Premier wildcard tôt | +9 | 40 % | petit | aucune | 3,6 |
| 24 | **T5** Suspensions | +6 | 55 % | petit | aucune | 3,3 |
| 25 | **T8** Vente anormale de la foule | +8 | 40 % | petit | aucune | 3,2 |
| 26 | **P9** Apprendre sur des points sans chance | +14 | 45 % | moyen | C pour 2020-22 | 3,1 |
| 27 | **C7** Mélange final avec le marché | +14 | 45 % | moyen | C ; à comparer à P1, pas à additionner | 3,1 |
| 28 | **J6** Wildcard quand l'équipe est en retard | +14 | 45 % | moyen | entre en conflit avec J1 | 3,1 |
| 29 | **J8** Free hit en journée double | +9 | 35 % | petit | B | 3,1 |
| 30 | **T7** Série de titularisations | +7 | 40 % | petit | aucune | 2,8 |
| 31 | **C4** Recalibrer le haut du tableau | +7 | 40 % | petit | aucune | 2,8 |
| 32 | **X6** Transferts payants plus rares | +7 | 40 % | petit | aucune | 2,8 |
| 33 | **E1** Départ vu sur huit journées | +7 | 40 % | petit | prévisions jusqu'à +7 | 2,8 |
| 34 | **P5** Vrais xG avant 2022-23 | +12 | 45 % | moyen | C | 2,7 |
| 35 | **X9** Vote de vingt solveurs | +12 | 45 % | moyen | temps de calcul à surveiller | 2,7 |
| 36 | **J5** Free hit au plus grand écart | +12 | 45 % | moyen | B | 2,7 |
| 37 | **C1** Poids appris du mélange | +7 | 35 % | petit | aucune | 2,5 |
| 38 | **P2** Force durable tirée des anciennes cotes | +12 | 40 % | moyen | C | 2,4 |
| 39 | **P14** Arbres contraints | +6 | 40 % | petit | aucune | 2,4 |
| 40 | **E2** Modèle du début de saison | +11 | 40 % | moyen | aucune | 2,2 |
| 41 | **X1** Horizon de huit journées | +6 | 35 % | petit | aucune | 2,1 |
| 42 | **X3** Rien à garder en fin de saison | +3 | 70 % | petit | aucune | 2,1 |
| 43 | **P3** Prévoir chaque source de points | +18 | 40 % | grand | mieux avec T3 et P1 | 1,8 |
| 44 | **K1** Modèle réservé au capitaine | +10 | 35 % | moyen | aucune | 1,8 |
| 45 | **K2** Capitaine et vice ensemble | +3 | 55 % | petit | T3 ou T1 | 1,6 |
| 46 | **B3** Ordre du banc par simulation | +3 | 55 % | petit | T3 | 1,6 |
| 47 | **T4** Repos entre deux matchs | +8 | 40 % | moyen | dates de matchs telles que connues (B) | 1,6 |
| 48 | **P7** Tireur de penalties | +8 | 40 % | moyen | C, tirs détaillés | 1,6 |
| 49 | **P11** Deux saisons de passé | +8 | 40 % | moyen | ne pas lire les saisons cachées : effet limité à partir de 2022-23 | 1,6 |
| 50 | **K5** Compter un capitaine par semaine | +8 | 40 % | moyen | aucune | 1,6 |
| 51 | **T9** Rotation propre à chaque club | +5 | 30 % | petit | aucune | 1,5 |
| 52 | **B1** Poids du banc par place | +6 | 50 % | moyen | aucune | 1,5 |
| 53 | **T6** Concurrence au poste | +8 | 35 % | moyen | mieux avec B | 1,4 |
| 54 | **B4** Banc presque gratuit | +4 | 35 % | petit | à comparer à B1 | 1,4 |
| 55 | **J10** Échanger banc et triple capitaine | +4 | 35 % | petit | B | 1,4 |
| 56 | **E5** Calme en septembre | +4 | 35 % | petit | aucune | 1,4 |
| 57 | **V1** Anticiper les hausses de prix | +8 | 35 % | moyen | aucune | 1,4 |
| 58 | **J7** Meilleur ordre des jokers | +9 | 30 % | moyen | B | 1,4 |
| 59 | **P10** Points concédés par poste | +4 | 30 % | petit | aucune | 1,2 |
| 60 | **C9** Petit réseau de neurones | +4 | 30 % | petit | aucune | 1,2 |
| 61 | **K4** Capitaine et foule | +4 | 30 % | petit | aucune | 1,2 |
| 62 | **B2** Banc selon les doutes | +6 | 40 % | moyen | T1 ou T3 | 1,2 |
| 63 | **V2** Vendre avant la baisse | +3 | 40 % | petit | V1 | 1,2 |
| 64 | **C8** Apprendre le classement | +7 | 30 % | moyen | aucune | 1,1 |
| 65 | **X7** Onze et capitaine semaine par semaine | +7 | 30 % | moyen | aucune | 1,1 |
| 66 | **X12** Jouer la suite avant de choisir | +14 | 30 % | grand | T3 aide ; temps de calcul | 1,1 |
| 67 | **E4** Force des promus | +5 | 40 % | moyen | C | 1,0 |
| 68 | **P15** Saisons récentes plus lourdes | +3 | 30 % | petit | aucune | 0,9 |
| 69 | **P17** Points défensifs | +3 | 60 % | moyen | aucune ; à juger à part pour la vraie saison | 0,9 |
| 70 | **X10** Deux transferts au plus par semaine | +3 | 30 % | petit | aucune | 0,9 |
| 71 | **X11** Pas d'aller-retour | +3 | 30 % | petit | aucune | 0,9 |
| 72 | **V3** Prix juste du budget | +5 | 35 % | moyen | aucune | 0,9 |
| 73 | **V4** Garder un peu de banque | +2 | 30 % | petit | aucune | 0,6 |
| 74 | **C6** Poids qui suivent la saison | +4 | 25 % | moyen | C2 | 0,5 |
| 75 | **P12** Recrues venues de l'étranger | +6 | 30 % | grand | C, autres ligues | 0,5 |

**Ordre conseillé.** D'abord les essais sans dépendance du haut du tableau. Ensuite ceux qui attendent B et C. Avant tout essai de joker, installer le calendrier tel que connu : le plan actuel lit dès la 1re journée les doubles fixées des mois plus tard. La référence risque donc de baisser.

**Essais qui visent les mêmes points**, à ne pas additionner : P1, C7 et K3 ; T1, T2, T5 et T8 ; J1, J2, J6 et J9 ; X6, X8, X9 et C5 ; B1 et B4.

## T. Temps de jeu

**T1. Blessures datées en variable** (+12, confiance 60 %, coût moyen, dépend de : B)
- Hypothèse : Le statut officiel avant la deadline dit mieux qui jouera que les minutes passées.
- Changement : Ajouter la chance de jouer (0, 25, 50, 75, 100, inconnue) aux variables du modèle.
- Pourquoi : Moins de zéros dans le onze et moins d'achats de blessés. Plafond bas : savoir qui est totalement absent ne vaut que +0,2 par journée.
- Source : [OpenFPL](https://arxiv.org/html/2508.09992v1) utilise ce statut ; [README](../../simulateur/README.md)

**T2. Blessé = zéro, retour daté** (+9, confiance 55 %, coût petit, dépend de : B)
- Hypothèse : Un blessé long reste acheté ou gardé parce que le modèle ne connaît pas sa date de retour.
- Changement : Après la prévision, multiplier par la chance de jouer ; zéro jusqu'à la date de retour annoncée.
- Pourquoi : Libère des transferts et du budget plus tôt.
- Source : [xMins](https://docs.fplreview.com/the-model/projections/xmins/) ; [README](../../simulateur/README.md)

**T3. Trois états de jeu** (+20, confiance 45 %, coût moyen, dépend de : aucune)
- Hypothèse : Prévoir 0 minute, 1 à 59 et 60 ou plus est plus juste que prévoir les points d'un bloc.
- Changement : Remplacer le modèle direct par : probabilité de chaque état × points attendus dans cet état.
- Pourquoi : Savoir qui joue 60 minutes vaut jusqu'à 80 points par saison ; on vise un quart de ce plafond.
- Source : [README](../../simulateur/README.md) ; [OpenFPL](https://arxiv.org/html/2508.09992v1) : FPL Review garde l'avantage sur les joueurs à zéro

**T4. Repos entre deux matchs** (+8, confiance 40 %, coût moyen, dépend de : dates de matchs telles que connues (B))
- Hypothèse : Un titulaire est plus souvent ménagé avec trois jours de repos.
- Changement : Ajouter les jours depuis le dernier match et avant le suivant (championnat seul).
- Pourquoi : Évite des rotations prévisibles en décembre et dans les journées doubles.
- Source : [xMins](https://docs.fplreview.com/the-model/projections/xmins/) ; estimation

**T5. Suspensions** (+6, confiance 55 %, coût petit, dépend de : aucune)
- Hypothèse : Un joueur suspendu est connu avant la deadline mais le modèle l'ignore.
- Changement : Mettre à zéro après un carton rouge, le 5e jaune (avant la 19e journée) et le 10e (avant la 32e).
- Pourquoi : Certitude gratuite, déjà dans les archives. Vérifier la règle de chaque saison ; la durée exacte des rouges n'est pas dans les archives.
- Source : estimation ; règles à vérifier

**T6. Concurrence au poste** (+8, confiance 35 %, coût moyen, dépend de : mieux avec B)
- Hypothèse : Le temps de jeu dépend des coéquipiers du même poste, pas seulement du joueur.
- Changement : Ajouter la part des minutes du poste prise sur 3 matchs et le nombre de concurrents disponibles.
- Pourquoi : Repère le remplaçant qui devient titulaire, donc le joueur bon marché utile.
- Source : [xMins](https://docs.fplreview.com/the-model/projections/xmins/) : solidité du rôle

**T7. Série de titularisations** (+7, confiance 40 %, coût petit, dépend de : aucune)
- Hypothèse : Trois titularisations de suite disent plus qu'une moyenne lissée.
- Changement : Ajouter la longueur de la série en cours et les minutes quand il est titulaire.
- Pourquoi : Réagit plus vite aux changements de rôle.
- Source : [xMins](https://docs.fplreview.com/the-model/projections/xmins/) ; estimation

**T8. Vente anormale de la foule** (+8, confiance 40 %, coût petit, dépend de : aucune)
- Hypothèse : Une vague de ventes sans mauvais match signale une blessure.
- Changement : Ajouter l'écart entre les ventes du jour et celles attendues vu la forme et le calendrier.
- Pourquoi : Remplace en partie les blessures absentes des archives.
- Source : [README](../../simulateur/README.md) : la foule connaît les blessés

**T9. Rotation propre à chaque club** (+5, confiance 30 %, coût petit, dépend de : aucune)
- Hypothèse : Certains entraîneurs changent beaucoup leur onze.
- Changement : Ajouter, par club, le nombre moyen de changements dans le onze sur 6 matchs.
- Pourquoi : Baisse la prévision des faux titulaires des grands clubs.
- Source : [xMins](https://docs.fplreview.com/the-model/projections/xmins/) : rotation

## P. Prévision des points

**P1. Buts attendus selon les cotes** (+22, confiance 50 %, coût moyen, dépend de : C)
- Hypothèse : Le marché connaît mieux la force du jour que nos moyennes de buts.
- Changement : Remplacer la force d'attaque et de défense de la prochaine journée par les buts attendus tirés des cotes 1N2 et plus/moins 2,5.
- Pourquoi : Meilleurs matchs sans but encaissé, meilleur capitaine, meilleure semaine cible.
- Source : [Buchdahl](https://www.pinnacleoddsdropper.com/blog/closing-line-value--clv-demystified-by-expert-joseph-buchdahl), Wunderlich cité par [Betfair 2026](https://arxiv.org/html/2605.16066v1)

**P2. Force durable tirée des anciennes cotes** (+12, confiance 40 %, coût moyen, dépend de : C)
- Hypothèse : Les cotes passées donnent une force de club moins bruitée que les scores.
- Changement : Estimer une note par club à partir des cotes déjà connues, puis prévoir les journées +1 à +4.
- Pourquoi : Les transferts se jugent sur cinq semaines, où les cotes n'existent pas encore.
- Source : [Buchdahl](https://www.pinnacleoddsdropper.com/blog/closing-line-value--clv-demystified-by-expert-joseph-buchdahl) ; estimation

**P3. Prévoir chaque source de points** (+18, confiance 40 %, coût grand, dépend de : mieux avec T3 et P1)
- Hypothèse : Buts, passes, match sans but encaissé, arrêts et bonus suivent des lois différentes.
- Changement : Un modèle par source, puis application du barème, à la place du modèle direct.
- Pourquoi : Gère mieux défenseurs, gardiens et nouvelles règles.
- Source : [OpenFPL](https://arxiv.org/html/2508.09992v1) décrit cette voie sans l'avoir testée ; [lisovoy](https://fpl.hashnode.dev/fpl-solver)

**P4. Un modèle par poste** (+9, confiance 45 %, coût petit, dépend de : aucune)
- Hypothèse : Un gardien et un attaquant ne marquent pas pour les mêmes raisons.
- Changement : Entraîner quatre modèles au lieu d'un.
- Pourquoi : Tire parti de variables utiles à un seul poste. Risque : quatre fois moins de données.
- Source : [OpenFPL](https://arxiv.org/html/2508.09992v1)

**P5. Vrais xG avant 2022-23** (+12, confiance 45 %, coût moyen, dépend de : C)
- Hypothèse : Deux saisons d'entraînement prennent les buts à la place des xG.
- Changement : Remplacer buts et passes de 2020-21 et 2021-22 par les xG et xA d'Understat.
- Pourquoi : Signal cohérent dans toutes les saisons.
- Source : [OpenFPL](https://arxiv.org/html/2508.09992v1) ; [Massive Data](https://docs.fplreview.com/articles/massive-data/)

**P6. Force des clubs en xG** (+10, confiance 45 %, coût petit, dépend de : C avant 2022-23)
- Hypothèse : Les buts d'un club sont très bruités sur dix matchs.
- Changement : Calculer les forces avec les xG pour et contre, au lieu des buts.
- Pourquoi : Repère plus tôt un club sous-coté.
- Source : [Massive Data](https://docs.fplreview.com/articles/massive-data/) ; [OpenFPL](https://arxiv.org/html/2508.09992v1)

**P7. Tireur de penalties** (+8, confiance 40 %, coût moyen, dépend de : C, tirs détaillés)
- Hypothèse : Le xG mélange le talent dans le jeu et le droit de tirer les penalties.
- Changement : Séparer xG hors penalty et part des penalties du club.
- Pourquoi : Compte double pour le capitaine.
- Source : [Massive Data](https://docs.fplreview.com/articles/massive-data/) : hiérarchie des coups de pied arrêtés

**P8. Apprendre surtout sur les joueurs achetables** (+14, confiance 40 %, coût petit, dépend de : aucune)
- Hypothèse : Le modèle dépense son effort sur 500 joueurs que l'on n'achètera jamais.
- Changement : Donner plus de poids aux exemples dont la prévision ou la sélection est élevée.
- Pourquoi : Améliore les choix en haut du classement, les seuls qui comptent.
- Source : [OpenFPL](https://arxiv.org/html/2508.09992v1) pondère les exemples à fort score

**P9. Apprendre sur des points sans chance** (+14, confiance 45 %, coût moyen, dépend de : C pour 2020-22)
- Hypothèse : Un but est surtout du bruit ; les occasions se répètent mieux.
- Changement : Entraîner sur un mélange de points réels et de points attendus d'après xG, xA et xG encaissés.
- Pourquoi : C'est la régression vers la moyenne du parieur, appliquée à la cible.
- Source : [Massive Data](https://docs.fplreview.com/articles/massive-data/) : 5 matchs de xG R² 0,098 contre −0,01 pour 5 matchs de buts

**P10. Points concédés par poste** (+4, confiance 30 %, coût petit, dépend de : aucune)
- Hypothèse : Certains clubs concèdent surtout aux ailiers ou aux latéraux.
- Changement : Ajouter les points laissés par l'adversaire au poste du joueur, fortement rétrécis.
- Pourquoi : Affinage du calendrier. Effet sans doute petit.
- Source : estimation

**P11. Deux saisons de passé** (+8, confiance 40 %, coût moyen, dépend de : ne pas lire les saisons cachées : effet limité à partir de 2022-23)
- Hypothèse : Une seule saison d'avant juge mal un joueur blessé ou en transition.
- Changement : Ajouter l'avant-dernière saison, avec moitié moins de poids.
- Pourquoi : Aide surtout de la 1re à la 10e journée.
- Source : [Matthews 2012](https://cdn.aaai.org/ojs/8259/8259-13-11787-1-2-20201228.pdf) : des a priori par joueur font passer de 1981 à 2022 points sur 2010-11

**P12. Recrues venues de l'étranger** (+6, confiance 30 %, coût grand, dépend de : C, autres ligues)
- Hypothèse : Une recrue n'a aucun passé dans nos données.
- Changement : Donner aux recrues leur xG et leurs minutes d'une autre grande ligue, avec une décote apprise.
- Pourquoi : Trouve les bonnes recrues avant la foule.
- Source : [OpenFPL](https://arxiv.org/html/2508.09992v1) ne le fait pas ; estimation

**P13. Décote de la journée double** (+8, confiance 50 %, coût petit, dépend de : aucune)
- Hypothèse : On compte deux matchs pleins, alors que le second est souvent écourté.
- Changement : Multiplier la prévision des doubles par un facteur appris (au lieu de 2 matchs identiques).
- Pourquoi : Corrige capitaine et jokers les semaines les plus chères.
- Source : estimation d'après le code (`nombre_matchs`)

**P14. Arbres contraints** (+6, confiance 40 %, coût petit, dépend de : aucune)
- Hypothèse : Un arbre libre apprend des relations absurdes.
- Changement : Imposer le sens de quelques effets : xG, minutes et faiblesse adverse ne peuvent pas faire baisser la prévision.
- Pourquoi : Moins de bruit à données égales.
- Source : estimation

**P15. Saisons récentes plus lourdes** (+3, confiance 30 %, coût petit, dépend de : aucune)
- Hypothèse : Le jeu change ; 2020-21 ressemble peu à aujourd'hui.
- Changement : Pondérer les saisons d'entraînement par leur proximité.
- Pourquoi : Petit gain possible, mais moins de données utiles.
- Source : [Massive Data](https://docs.fplreview.com/articles/massive-data/) : données fraîches plus lourdes

**P16. Un modèle par distance** (+9, confiance 45 %, coût petit, dépend de : aucune)
- Hypothèse : La foule renseigne sur demain, le talent sur dans cinq semaines.
- Changement : Séparer le modèle de la journée à venir de celui des journées +1 à +4.
- Pourquoi : Achats fondés sur des signaux qui durent.
- Source : [Gârleanu-Pedersen](https://www.nber.org/system/files/working_papers/w15205/w15205.pdf) : plus de poids aux signaux lents

**P17. Points défensifs** (+3, confiance 60 %, coût moyen, dépend de : aucune ; à juger à part pour la vraie saison)
- Hypothèse : Le modèle ignore les points de contribution défensive.
- Changement : Ajouter, pour 2025-26 et après, la probabilité d'atteindre le seuil par joueur.
- Pourquoi : Corrige 0,4 point par match de défenseur. **Le juge ne peut le voir que sur une saison sur six.**
- Source : [README](../../simulateur/README.md)

## C. Combinaison et calibration

**C1. Poids appris du mélange** (+7, confiance 35 %, coût petit, dépend de : aucune)
- Hypothèse : La moyenne simple n'est pas la meilleure dose.
- Changement : Apprendre des poids positifs par poste et par distance, sur les saisons d'entraînement.
- Pourquoi : Même information, mieux dosée. Attention : chez FPL Review, les poids appris ont fait un peu moins bien que la moyenne.
- Source : [EMOS](https://sites.stat.washington.edu/raftery/Research/PDF/gneiting2005.pdf) ; [Ultimate Truth](https://docs.fplreview.com/articles/ultimate-truth/)

**C2. Ajouter le moteur au mélange** (+12, confiance 45 %, coût petit, dépend de : aucune)
- Hypothèse : Le moteur se trompe autrement : il a gagné 2024-25.
- Changement : Mélange = linéaire + arbres + moteur, à parts égales.
- Pourquoi : Des erreurs différentes se compensent.
- Source : [README](../../simulateur/README.md) ; [Ultimate Truth](https://docs.fplreview.com/articles/ultimate-truth/) ; [Benter](https://datagolf.com/static/blogs/benter_paper.pdf)

**C3. Vingt arbres au lieu d'un** (+8, confiance 50 %, coût petit, dépend de : aucune)
- Hypothèse : Le choix final dépend du tirage au sort de l'entraînement.
- Changement : Moyenne de 20 modèles d'arbres, graines et échantillons différents.
- Pourquoi : Moins de transferts causés par du bruit.
- Source : [EMOS](https://sites.stat.washington.edu/raftery/Research/PDF/gneiting2005.pdf) ; [OpenFPL](https://arxiv.org/html/2508.09992v1) : médiane de 50 modèles

**C4. Recalibrer le haut du tableau** (+7, confiance 40 %, coût petit, dépend de : aucune)
- Hypothèse : Les prévisions les plus fortes sont peut-être trop hautes ou trop basses.
- Changement : Ajuster la prévision par une courbe croissante apprise hors échantillon.
- Pourquoi : Change les arbitrages transfert payant, triple capitaine, banc.
- Source : [EMOS](https://sites.stat.washington.edu/raftery/Research/PDF/gneiting2005.pdf) ; [Benter](https://datagolf.com/static/blogs/benter_paper.pdf) tableaux de calibration

**C5. Se méfier des prévisions isolées** (+12, confiance 45 %, coût petit, dépend de : mieux avec C3)
- Hypothèse : L'optimiseur choisit surtout les joueurs surestimés.
- Changement : Retirer k fois le désaccord entre les modèles à chaque prévision.
- Pourquoi : Corrige la déception prévisible après sélection.
- Source : [Smith-Winkler](https://scholars.duke.edu/display/pub798952)

**C6. Poids qui suivent la saison** (+4, confiance 25 %, coût moyen, dépend de : C2)
- Hypothèse : Le meilleur modèle change d'une saison à l'autre.
- Changement : Mettre à jour les poids chaque semaine selon les erreurs déjà vues, avec fort rétrécissement.
- Pourquoi : Aurait pu aider en 2024-25. Signal faible en 38 semaines.
- Source : [EMOS](https://sites.stat.washington.edu/raftery/Research/PDF/gneiting2005.pdf) : apprentissage sur fenêtre glissante

**C7. Mélange final avec le marché** (+14, confiance 45 %, coût moyen, dépend de : C ; à comparer à P1, pas à additionner)
- Hypothèse : Le marché ajoute de l'information même quand notre modèle est bon.
- Changement : Garder le modèle tel quel et corriger sa prévision par un second étage qui lit les cotes.
- Pourquoi : Chez Benter, public 0,1218, modèle 0,1245, les deux ensemble 0,1396.
- Source : [Benter](https://datagolf.com/static/blogs/benter_paper.pdf)

**C8. Apprendre le classement** (+7, confiance 30 %, coût moyen, dépend de : aucune)
- Hypothèse : On a besoin du bon ordre, pas du bon nombre.
- Changement : Ajouter un modèle qui classe les joueurs par poste et par journée, remis à l'échelle en points.
- Pourquoi : Vise directement les 20 premiers.
- Source : estimation

**C9. Petit réseau de neurones** (+4, confiance 30 %, coût petit, dépend de : aucune)
- Hypothèse : Un troisième type de modèle fait des erreurs différentes.
- Changement : Ajouter au mélange un réseau à une couche.
- Pourquoi : Diversité. Résultats publiés inégaux selon le poste.
- Source : [Frees 2024](https://arxiv.org/html/2405.02412v1) : mieux pour gardiens et défenseurs, pas pour milieux

## X. Transferts et horizon

**X1. Horizon de huit journées** (+6, confiance 35 %, coût petit, dépend de : aucune)
- Hypothèse : Cinq journées coupent trop tôt les séries de matchs faciles.
- Changement : Horizon 8 et actualisation 0,90, politique simple inchangée.
- Pourquoi : Réglage par défaut du solveur ouvert le plus utilisé. Les prévisions doivent aller jusqu'à +7.
- Source : [Solveur](https://github.com/sertalpbilal/FPL-Optimization-Tools)

**X2. Valeur décroissante du transfert gardé** (+8, confiance 50 %, coût petit, dépend de : aucune)
- Hypothèse : Garder un 2e transfert vaut plus que garder un 5e.
- Changement : Remplacer la valeur fixe de 1,0 par 2 ; 1,6 ; 1,3 ; 1,1, et 0 quand la réserve est pleine.
- Pourquoi : Aujourd'hui, à cinq transferts, on hésite encore à en utiliser un qui serait perdu.
- Source : [Solveur](https://github.com/sertalpbilal/FPL-Optimization-Tools)

**X3. Rien à garder en fin de saison** (+3, confiance 70 %, coût petit, dépend de : aucune)
- Hypothèse : À la 38e journée un transfert gardé ne vaut plus rien.
- Changement : Faire tomber la valeur du transfert à 0 sur les trois dernières journées.
- Pourquoi : Petit mais presque sûr. Le coût de 1 point par transfert est appliqué jusqu'à la fin.
- Source : code de `politique.py`

**X4. Ne pas voir au-delà du wildcard** (+8, confiance 55 %, coût petit, dépend de : aucune)
- Hypothèse : On achète pour des semaines où l'équipe aura été refaite.
- Changement : Couper l'horizon à la veille du wildcard prévu.
- Pourquoi : Les semaines d'avant wildcard deviennent offensives.
- Source : code de `politique.py`

**X5. Sauter la semaine du free hit** (+6, confiance 60 %, coût petit, dépend de : aucune)
- Hypothèse : Notre effectif ne joue pas cette semaine-là, mais le calcul la compte.
- Changement : Mettre à zéro le poids de cette journée dans l'horizon.
- Pourquoi : Évite d'acheter pour une journée blanche déjà couverte.
- Source : code de `politique.py`

**X6. Transferts payants plus rares** (+7, confiance 40 %, coût petit, dépend de : aucune)
- Hypothèse : Le gain prévu d'un transfert payant est surestimé.
- Changement : Exiger 6 points prévus au lieu de 4 pour chaque transfert payant.
- Pourquoi : Moins de points perdus sur du bruit.
- Source : [Smith-Winkler](https://scholars.duke.edu/display/pub798952) ; le solveur ouvert met 0 transfert payant par défaut

**X7. Onze et capitaine semaine par semaine** (+7, confiance 30 %, coût moyen, dépend de : aucune)
- Hypothèse : Le calcul choisit un seul onze et un seul capitaine pour toutes les semaines à venir.
- Changement : Remplacer le onze futur unique par un onze par journée, sans planifier les transferts.
- Pourquoi : Valorise la rotation selon le calendrier. **Déjà contenu dans le plan à cinq semaines, qui a échoué.**
- Source : code ; [README](../../simulateur/README.md)

**X8. Ne bouger que si c'est net** (+9, confiance 40 %, coût petit, dépend de : C3)
- Hypothèse : Un petit avantage prévu ne survit pas à l'erreur de prévision.
- Changement : Exiger un gain supérieur à une marge proportionnelle au désaccord des modèles.
- Pourquoi : Avancer partiellement vers la cible coûte moins cher.
- Source : [Gârleanu-Pedersen](https://www.nber.org/system/files/working_papers/w15205/w15205.pdf)

**X9. Vote de vingt solveurs** (+12, confiance 45 %, coût moyen, dépend de : temps de calcul à surveiller)
- Hypothèse : Le meilleur transfert d'un seul calcul est fragile.
- Changement : Résoudre 20 versions bruitées ; jouer le transfert le plus fréquent.
- Pourquoi : Choix robuste, comme font les utilisateurs du solveur ouvert.
- Source : [Solveur](https://github.com/sertalpbilal/FPL-Optimization-Tools), script de simulations

**X10. Deux transferts au plus par semaine** (+3, confiance 30 %, coût petit, dépend de : aucune)
- Hypothèse : Les grosses vagues de transferts suivent souvent le bruit.
- Changement : Plafond de 2 transferts hors wildcard, au lieu de 7.
- Pourquoi : Limite les renversements d'équipe.
- Source : [DeMiguel](https://ideas.repec.org/a/oup/rfinst/v22y2009i5p1915-1953.html) : l'erreur d'estimation mange le gain d'optimisation

**X11. Pas d'aller-retour** (+3, confiance 30 %, coût petit, dépend de : aucune)
- Hypothèse : Racheter vite un joueur vendu trahit un signal instable.
- Changement : Ajouter 2 points de coût au rachat d'un joueur vendu depuis moins de 5 journées.
- Pourquoi : Économise des transferts.
- Source : [Gârleanu-Pedersen](https://www.nber.org/system/files/working_papers/w15205/w15205.pdf) ; estimation

**X12. Jouer la suite avant de choisir** (+14, confiance 30 %, coût grand, dépend de : T3 aide ; temps de calcul)
- Hypothèse : La vraie valeur d'un transfert dépend de ce qu'il permet ensuite.
- Changement : Pour les 5 meilleurs choix, simuler 4 semaines avec la politique simple et garder le meilleur.
- Pourquoi : Matthews gagne avec la profondeur, puis perd si l'on va trop loin. **Proche du plan à cinq semaines abandonné.**
- Source : [Matthews 2012](https://cdn.aaai.org/ojs/8259/8259-13-11787-1-2-20201228.pdf)

## K. Capitaine

**K1. Modèle réservé au capitaine** (+10, confiance 35 %, coût moyen, dépend de : aucune)
- Hypothèse : Départager les 20 meilleurs demande d'autres signaux que classer 500 joueurs.
- Changement : Entraîner un modèle sur les seuls candidats capitaine, utilisé pour le brassard uniquement.
- Pourquoi : Le brassard double un score chaque semaine.
- Source : [OpenFPL](https://arxiv.org/html/2508.09992v1) : gain sur les gros scores

**K2. Capitaine et vice ensemble** (+3, confiance 55 %, coût petit, dépend de : T3 ou T1)
- Hypothèse : Un capitaine incertain vaut plus avec un bon vice.
- Changement : Choisir la paire qui maximise : points du capitaine + chance qu'il soit absent × points du vice.
- Pourquoi : Correct par construction, effet petit.
- Source : [Solveur](https://github.com/sertalpbilal/FPL-Optimization-Tools) : poids de 0,1 pour le vice

**K3. Capitaine selon les cotes** (+9, confiance 45 %, coût petit, dépend de : C)
- Hypothèse : Les buts attendus du match départagent les stars.
- Changement : Pour le brassard seul, corriger la prévision par les buts attendus du club selon les cotes.
- Pourquoi : Utilise les cotes là où elles comptent double.
- Source : [Buchdahl](https://www.pinnacleoddsdropper.com/blog/closing-line-value--clv-demystified-by-expert-joseph-buchdahl) ; [Massive Data](https://docs.fplreview.com/articles/massive-data/)

**K4. Capitaine et foule** (+4, confiance 30 %, coût petit, dépend de : aucune)
- Hypothèse : La foule sait des choses la veille du match.
- Changement : Pour le brassard, ajouter un bonus lié à la part des managers.
- Pourquoi : Garde-fou contre un choix isolé. La foule est déjà dans le modèle.
- Source : [README](../../simulateur/README.md)

**K5. Compter un capitaine par semaine** (+8, confiance 40 %, coût moyen, dépend de : aucune)
- Hypothèse : Deux stars en rotation valent plus qu'une seule.
- Changement : Dans l'horizon, compter le meilleur capitaine de chaque semaine au lieu d'un seul pour toutes.
- Pourquoi : Pousse à posséder deux capitaines complémentaires.
- Source : code de `politique.py`

## B. Banc

**B1. Poids du banc par place** (+6, confiance 50 %, coût moyen, dépend de : aucune)
- Hypothèse : Le premier remplaçant entre souvent, le troisième jamais.
- Changement : Remplacer 0,08 pour tous par 0,03 (gardien), 0,21, 0,06 et 0,002.
- Pourquoi : L'argent va au bon remplaçant.
- Source : [Solveur](https://github.com/sertalpbilal/FPL-Optimization-Tools)

**B2. Banc selon les doutes** (+6, confiance 40 %, coût moyen, dépend de : T1 ou T3)
- Hypothèse : Le banc vaut plus quand un titulaire est incertain.
- Changement : Calculer le poids du banc avec les chances d'absence du onze.
- Pourquoi : Bon arbitrage argent/banc chaque semaine.
- Source : [Évaluation FPL Review](https://docs.fplreview.com/the-model/solvers/evaluation-score/) : probabilités de remplacement

**B3. Ordre du banc par simulation** (+3, confiance 55 %, coût petit, dépend de : T3)
- Hypothèse : L'ordre ignore les contraintes de formation.
- Changement : Tester les 6 ordres des joueurs de champ sur 1000 tirages d'absences.
- Pourquoi : Sans risque, effet petit.
- Source : [Évaluation FPL Review](https://docs.fplreview.com/the-model/solvers/evaluation-score/)

**B4. Banc presque gratuit** (+4, confiance 35 %, coût petit, dépend de : à comparer à B1)
- Hypothèse : Dépenser pour le banc hors banc renforcé ne rapporte pas.
- Changement : Mettre le poids du banc à 0,02 dans l'horizon, sauf avant un banc renforcé.
- Pourquoi : Plus d'argent dans le onze.
- Source : [arXiv 2505.02170](https://arxiv.org/html/2505.02170v2) : l'arbitrage onze/banc compte

## J. Jokers

**J1. Wildcard pensé pour le banc renforcé** (+14, confiance 35 %, coût petit, dépend de : aucune)
- Hypothèse : Le wildcard ne prépare pas la semaine suivante.
- Changement : La semaine du wildcard, compter le banc de la journée suivante à 100 %.
- Pourquoi : Le banc renforcé joue avec quinze titulaires. **Le plan à cinq semaines le faisait déjà et n'a pas gagné au total.**
- Source : demande de l'utilisateur ; [lisovoy](https://fpl.hashnode.dev/fpl-solver)

**J2. Banc renforcé dès la 1re journée** (+12, confiance 40 %, coût petit, dépend de : aucune)
- Hypothèse : La 1re équipe se choisit librement : pas besoin de wildcard pour la préparer.
- Changement : Jouer le banc renforcé en 1re journée et placer le wildcard vers la 8e.
- Pourquoi : Libère le wildcard pour corriger l'équipe. Une 1re journée blanche (2020-21) est un piège.
- Source : règles du simulateur ; estimation

**J3. Joker = option** (+24, confiance 45 %, coût moyen, dépend de : B pour les doubles)
- Hypothèse : Jouer un joker maintenant fait perdre le droit d'attendre mieux.
- Changement : Jouer un joker si son gain prévu dépasse la valeur d'attendre, apprise sur les autres saisons.
- Pourquoi : Remplace les dates fixes, surtout avant Noël où il n'y a presque pas de doubles.
- Source : [Longstaff-Schwartz](https://ideas.repec.org/a/oup/rfinst/v14y2001i1p113-47.html) ; [README](../../simulateur/README.md) : dates au hasard −1,1 par journée

**J4. Triple capitaine au meilleur match** (+9, confiance 50 %, coût petit, dépend de : B)
- Hypothèse : La meilleure semaine n'est pas toujours la plus grosse journée double.
- Changement : Choisir la semaine où la prévision du capitaine dépasse un seuil qui baisse avec le temps.
- Pourquoi : Une star seule à domicile peut battre un double moyen.
- Source : [Longstaff-Schwartz](https://ideas.repec.org/a/oup/rfinst/v14y2001i1p113-47.html)

**J5. Free hit au plus grand écart** (+12, confiance 45 %, coût moyen, dépend de : B)
- Hypothèse : Le free hit vaut la différence entre l'équipe idéale et la nôtre.
- Changement : Le jouer quand cet écart prévu est maximal, double ou blanche.
- Pourquoi : C'est le joker qui rapporte le moins aujourd'hui (0,3 par journée, non prouvé).
- Source : [lisovoy](https://fpl.hashnode.dev/fpl-solver) ; [README](../../simulateur/README.md)

**J6. Wildcard quand l'équipe est en retard** (+14, confiance 45 %, coût moyen, dépend de : entre en conflit avec J1)
- Hypothèse : La bonne date dépend de l'état de l'équipe, pas du calendrier.
- Changement : Le jouer quand l'écart prévu sur 5 semaines dépasse un seuil.
- Pourquoi : Le wildcard est le joker le plus rentable (1,5 par journée).
- Source : [README](../../simulateur/README.md) ; [Gârleanu-Pedersen](https://www.nber.org/system/files/working_papers/w15205/w15205.pdf)

**J7. Meilleur ordre des jokers** (+9, confiance 30 %, coût moyen, dépend de : B)
- Hypothèse : L'ordre fixe actuel n'a jamais été optimisé.
- Changement : Essayer 12 plans de dates sur les saisons d'entraînement, garder le meilleur pour la saison jugée.
- Pourquoi : Simple, mais risque fort d'apprendre le hasard : cinq saisons seulement.
- Source : [README](../../simulateur/README.md)

**J8. Free hit en journée double** (+9, confiance 35 %, coût petit, dépend de : B)
- Hypothèse : Une équipe d'une semaine profite plus d'un double que notre banc.
- Changement : Free hit à la plus grosse double, banc renforcé à la deuxième.
- Pourquoi : L'auteur du solveur annonce plus de 30 points prévus, pas réels.
- Source : [lisovoy](https://fpl.hashnode.dev/fpl-solver)

**J9. Premier wildcard tôt** (+9, confiance 40 %, coût petit, dépend de : aucune)
- Hypothèse : Les nouveaux rôles sont visibles dès la 5e journée.
- Changement : Wildcard de la 1re moitié en 5e journée au lieu de la veille du banc renforcé.
- Pourquoi : Corrige plus longtemps les erreurs de départ.
- Source : estimation

**J10. Échanger banc et triple capitaine** (+4, confiance 35 %, coût petit, dépend de : B)
- Hypothèse : La plus grosse double sert peut-être mieux le brassard.
- Changement : Triple capitaine à la plus grosse double, banc renforcé à la suivante.
- Pourquoi : Test direct, une ligne.
- Source : estimation

## E. Équipe de départ

**E1. Départ vu sur huit journées** (+7, confiance 40 %, coût petit, dépend de : prévisions jusqu'à +7)
- Hypothèse : La 1re équipe dure jusqu'au wildcard.
- Changement : Horizon 8 pour la 1re journée seulement.
- Pourquoi : Moins de transferts perdus en septembre.
- Source : [Solveur](https://github.com/sertalpbilal/FPL-Optimization-Tools) ; estimation

**E2. Modèle du début de saison** (+11, confiance 40 %, coût moyen, dépend de : aucune)
- Hypothèse : En août, le passé récent n'existe pas.
- Changement : Entraîner un modèle sur les seules journées 1 à 6.
- Pourquoi : Les poids des variables sont différents sans forme récente.
- Source : [Matthews 2012](https://cdn.aaai.org/ojs/8259/8259-13-11787-1-2-20201228.pdf) : les a priori comptent

**E3. Départ plus proche de la foule** (+10, confiance 45 %, coût petit, dépend de : aucune)
- Hypothèse : En août, la foule connaît les matchs amicaux et les transferts, pas nous.
- Changement : Mélanger moitié modèle, moitié popularité pour les journées 1 à 3.
- Pourquoi : Comble l'information qui manque le plus.
- Source : [README](../../simulateur/README.md) ; [Benter](https://datagolf.com/static/blogs/benter_paper.pdf)

**E4. Force des promus** (+5, confiance 40 %, coût moyen, dépend de : C)
- Hypothèse : Tous les promus reçoivent la même force fixe.
- Changement : Remplacer 0,82 et 1,18 par une force tirée des premières cotes.
- Pourquoi : Meilleur calendrier dès la 1re journée.
- Source : code de `modele.py`

**E5. Calme en septembre** (+4, confiance 35 %, coût petit, dépend de : aucune)
- Hypothèse : Trois matchs ne disent presque rien.
- Changement : Doubler la valeur du transfert gardé jusqu'à la 4e journée.
- Pourquoi : Évite les achats sur un coup d'éclat.
- Source : [DeMiguel](https://ideas.repec.org/a/oup/rfinst/v22y2009i5p1915-1953.html) ; estimation

## V. Valeur d'effectif

**V1. Anticiper les hausses de prix** (+8, confiance 35 %, coût moyen, dépend de : aucune)
- Hypothèse : Une hausse achetée tôt finance un meilleur joueur plus tard.
- Changement : Prévoir la variation à 3 semaines avec achats et ventes ; compter un petit bonus par 0,1 M gagné.
- Pourquoi : Les bons managers ont un effectif plus cher. On ne touche que la moitié des hausses.
- Source : [O'Brien 2021](https://arxiv.org/abs/2009.01206) : conscience financière des bons managers

**V2. Vendre avant la baisse** (+3, confiance 40 %, coût petit, dépend de : V1)
- Hypothèse : À égalité, mieux vaut vendre celui qui va baisser.
- Changement : Départager deux choix à moins de 0,3 point par la baisse prévue.
- Pourquoi : Presque sans risque.
- Source : estimation

**V3. Prix juste du budget** (+5, confiance 35 %, coût moyen, dépend de : aucune)
- Hypothèse : Un million de plus vaut un nombre de points mesurable.
- Changement : Mesurer combien de points rapporte 1 M de budget, puis le compter dans les achats.
- Pourquoi : Dose correctement V1 et la banque.
- Source : estimation

**V4. Garder un peu de banque** (+2, confiance 30 %, coût petit, dépend de : aucune)
- Hypothèse : L'argent en banque ouvre des transferts.
- Changement : Ajouter 0,08 point par million en banque.
- Pourquoi : Réglage par défaut du solveur, effet minime.
- Source : [Solveur](https://github.com/sertalpbilal/FPL-Optimization-Tools)

## Les 5 paris déraisonnables

| Pari | Ce qu'on fait | Gain si ça marche | Chance | Coût | Ce qui peut le tuer |
|---|---|---|---|---|---|
| **1. Apprendre à jouer la saison** | Une dizaine de réglages de la politique (seuils, valeur des transferts, jokers) optimisés ensemble sur des saisons entières simulées, jamais sur la saison jugée | +50 à +90 | 15 % | grand | Cinq saisons d'apprentissage : risque fort d'apprendre le hasard. Le calcul doit tenir en 10 minutes, donc être préparé avant |
| **2. Compositions probables** | Retrouver les onze probables publiés avant chaque deadline et en tirer les minutes | +50, plafond 80 | 20 % | grand | Archives datées peut-être introuvables ; ne rien inventer |
| **3. Le marché joueur par joueur** | Cotes de buteur, de passeur et de match sans but encaissé pour chaque joueur, converties en points | +50 à +70 | 15 % | grand | Historique de ces cotes non confirmé ; les cotes de clubs seules ne suffisent pas |
| **4. Entraîner sur les points gagnés** | Choisir le modèle qui donne les meilleures équipes, et non la plus petite erreur | +50 | 12 % | grand | Signal très bruité : une saison ne donne que 38 décisions |
| **5. Refaire toute la stratégie des jokers** | Les huit jokers, les transferts et l'équipe choisis ensemble comme un paquet d'options, avec doubles possibles mais non annoncées | +50 à +80 | 20 % | grand | Le plan à cinq semaines a déjà échoué. Une partie des 108 points actuels vient peut-être du calendrier connu d'avance |

Je commencerais par le 5, préparé par J3 à J6, puis le 2 si les archives existent.

**Idée écartée : copier les meilleurs managers.** Leurs équipes ne sont visibles qu'après la deadline, et je n'ai pas trouvé d'archive de leurs équipes passées. À collecter dès maintenant pour les saisons futures.

**P17, points défensifs : à traiter à part.** La règle n'existe que depuis 2025-26. L'essai ne peut donc pas gagner 4 saisons sur 6, alors qu'il est utile pour la vraie saison en cours.

## Sources

**Pages ouvertes et lues, en entier ou pour la plus grande partie**
- [Rieseberg](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/) ; [autoresearch, README](https://github.com/karpathy/autoresearch) et [program.md](https://raw.githubusercontent.com/karpathy/autoresearch/master/program.md)
- [OpenFPL](https://arxiv.org/html/2508.09992v1) : article arXiv 2508.09992
- [Ultimate Truth](https://docs.fplreview.com/articles/ultimate-truth/), [xMins](https://docs.fplreview.com/the-model/projections/xmins/), [Évaluation FPL Review](https://docs.fplreview.com/the-model/solvers/evaluation-score/), [FPL Review](https://docs.fplreview.com/the-model/projections/massive-data-model/) : documentation de FPL Review
- [README](../../simulateur/README.md) du simulateur, et code de `politique.py` et `modele.py`

**Pages ouvertes, lues en partie**
- [Solveur](https://github.com/sertalpbilal/FPL-Optimization-Tools) : présentation, [réglages par défaut](https://raw.githubusercontent.com/sertalpbilal/FPL-Optimization-Tools/main/data/comprehensive_settings.json), [explications](https://raw.githubusercontent.com/sertalpbilal/FPL-Optimization-Tools/main/data/README.md) et début du script de simulations
- [AIrsenal](https://github.com/alan-turing-institute/AIrsenal) : README ; [lisovoy](https://fpl.hashnode.dev/fpl-solver) ; [Massive Data](https://docs.fplreview.com/articles/massive-data/) ; [arXiv 2505.02170](https://arxiv.org/html/2505.02170v2) ; [Frees 2024](https://arxiv.org/html/2405.02412v1)
- [Matthews 2012](https://cdn.aaai.org/ojs/8259/8259-13-11787-1-2-20201228.pdf) ; [Benter](https://datagolf.com/static/blogs/benter_paper.pdf) ; [O'Brien 2021](https://arxiv.org/abs/2009.01206)
- [Betfair 2026](https://arxiv.org/html/2605.16066v1) : introduction, qui cite Wunderlich (2025) ; l'étude de Wunderlich elle-même n'a pas été lue

**Résumé ou extrait seulement**
- [AIVAT](https://poker.cs.ualberta.ca/publications/aaai18-burch-aivat.pdf), [Gârleanu-Pedersen](https://www.nber.org/system/files/working_papers/w15205/w15205.pdf), [DeMiguel](https://ideas.repec.org/a/oup/rfinst/v22y2009i5p1915-1953.html), [Longstaff-Schwartz](https://ideas.repec.org/a/oup/rfinst/v14y2001i1p113-47.html), [Smith-Winkler](https://scholars.duke.edu/display/pub798952), [EMOS](https://sites.stat.washington.edu/raftery/Research/PDF/gneiting2005.pdf), [Buchdahl](https://www.pinnacleoddsdropper.com/blog/closing-line-value--clv-demystified-by-expert-joseph-buchdahl)
- [Poker 2025](https://arxiv.org/html/2509.23747v1) : s'écarter de l'équilibre pour exploiter les erreurs

**Non ouvertes** (accès refusé ou page absente) : la page AIrsenal de l'institut Turing, l'article MDPI 2026 sur l'optimisation FPL, l'article de Venter et van Vuuren (2024), la page Dixon-Coles, les réglages du solveur de FPL Review. Le dépôt GitHub d'OpenFPL n'a pas été ouvert.

**Saisons cachées.** Quelques sources parlent de 2016-17 à 2019-20 : bilans de managers, dates de doubles, qualité de modèles, total du vainqueur. Je n'ai lancé aucun calcul sur ces saisons et aucun essai ne s'appuie sur ces détails. Les chiffres de [Massive Data](https://docs.fplreview.com/articles/massive-data/) cités ici portent sur des prévisions de buts de 2019-20, pas sur des points FPL. Pour garder l'examen propre, les agents qui codent ne devraient pas ouvrir [O'Brien 2021](https://arxiv.org/abs/2009.01206), [Massive Data](https://docs.fplreview.com/articles/massive-data/) ni le blog AlpsCode.
