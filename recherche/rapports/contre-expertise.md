# Contre-expertise : 2600 est-il vraiment hors d'atteinte ?

Écrit le 26/12/2026. Six saisons, 2020-21 à 2025-26. Intervalles à 90 % entre parenthèses.
« Mesuré » : calculé ici. « Estimé » : mon jugement. « Lu » : trouvé ailleurs, avec le lien.

## 1. Réponse

- **Oui, 2600 de moyenne reste hors d'atteinte.** Mais le diagnostic a raison pour une mauvaise raison : son plafond est
  beaucoup trop bas.
- **Ce qu'il a sous-estimé.** Il donnait +35 points au vrai niveau futur des joueurs. Rejoué pour de bon, avec une mesure
  pourtant bruitée, cela vaut **+198 (+134 ; +264)**, soit 5,2 par journée.
- **L'information qui mène à 2600 existe.** Savoir les minutes des cinq semaines et le niveau futur donne **2694 points**. Mais
  il faudrait en connaître près de 90 % à l'avance.
- **Le meilleur repère est humain.** De très bons managers, choisis sur cinq saisons et notés sur la sixième, font
  **2439 (2430 ; 2447)** par saison, pas 2578. Aucun groupe testé ne tient 2600.
- **Total crédible : 2420** en calendrier caché (2380 à 2450). **Optimiste : 2490.** C'est mieux que les 2350 à 2400 du diagnostic.
- **2600 sur une seule saison peut arriver par chance** : 0,2 % des saisons au niveau actuel, environ 4 % à 2420, 14 % à 2490.

## 2. Le plafond, refait

### L'erreur de méthode du diagnostic

1. **Le niveau futur était mesuré avec du bruit.** J'ai coupé les matchs futurs en deux moitiés indépendantes. La baisse d'erreur passe
   de 0,61 % à **1,23 % (0,89 ; 1,65)** une fois le bruit retiré : le double.
2. **Le test « l'erreur se répète-t-elle ? » ne prouvait rien.** Il comparait des prévisions refaites chaque semaine, donc déjà
   corrigées par le match d'avant. J'ai comparé les erreurs d'**une même prévision figée** sur deux matchs différents. La chance
   d'un match ne se répète pas ; un joueur mal jugé, si. L'erreur commune vaut **10,1 % du total (9,6 ; 10,7)**.
3. **La conversion en points était fausse pour ce cas.** 0,5 % × 70 donnait 35. Le gain rejoué est cinq fois plus grand.

### D'où vient l'erreur (mesuré, joueurs achetables, cinq journées)

| Part de l'erreur | Combien | Nature |
|---|---|---|
| Ce qui se passe dans le match, minutes connues | 77 % | presque tout hasard |
| Minutes, surprise d'un seul match | 15 % | en partie prévisible (compositions) |
| Minutes, statut qui dure | 6,9 % (6,6 ; 7,2), dont 3,9 % déjà en place à la décision | place dans l'équipe, blessure |
| Niveau de jeu mal vu, qui dure | **1,7 % (1,2 ; 2,2)** | le vrai « niveau du joueur » |

Le total dépasse 100 à cause d'un petit terme croisé et des arrondis.

- **Joueurs à 8 M et plus** : la part de niveau mal vu monte à 6,4 % de l'erreur de jeu (3,8 ; 8,9), contre 1 à 2 % pour les autres. L'autre
  méthode ne confirme pas cet écart (1,2 % ; 0,1 à 2,6). À lire comme un indice.
- **Force des clubs** : l'erreur sur un club se répète à peine. Défenseurs : 0,1 % pour leur club (−1,1 ; 1,2) et 1,1 % pour
  l'adversaire (0,1 ; 2,2). Attaquants : 0,4 % et 0,4 %. Le plafond est donc d'environ 1 %, pas 0,2 %, avec une grande marge.
- **Le score du match est commun à toute une défense** (56 % de l'erreur des défenseurs) : c'est du hasard, les cotes n'en
  retirent que 0,2 % (diagnostic).

### En points (parties rejouées, 4 par saison ; toutes ces lignes regardent l'avenir)

| Savoir… | Par saison | Par journée |
|---|---|---|
| le niveau de jeu de chacun, sans la chance | +104 (+69 ; +138) | +2,7 |
| la moitié de ce niveau | +54 (+24 ; +84) | +1,4 |
| la moyenne de points du joueur de J+5 à J+18 | **+198 (+134 ; +264)** | +5,2 |
| … seulement ses points quand il joue une heure | +93 (+49 ; +137) | +2,4 |
| … seulement sa part de matchs d'une heure | +97 (+46 ; +148) | +2,6 |
| les minutes des cinq semaines, pour un joueur sur quatre | +72 (+38 ; +106) | +1,9 |
| les minutes des cinq semaines (diagnostic) | +237 (+182 ; +292) | +6,2 |
| les minutes **et** la moyenne future | **+332 (+258 ; +402), soit 2694** | +8,7 |

Limites. La première et la deuxième ligne sont jouées dans un monde simulé, où j'ajoute aux joueurs un écart de la taille mesurée.
« J+5 à J+18 » ne révèle aucun match de la fenêtre de décision, mais contient des changements que personne ne
peut connaître : transfert, blessure à venir. Ce sont des plafonds, pas des objectifs.

## 3. « 1 % d'erreur en moins = 30 points » : à ne plus utiliser

**Pour un indice propre, la règle dépend de ce qu'on apprend** (mesuré, 2 % d'erreur en moins, monde simulé) :

| Le même progrès de 2 %… | Par saison | Pour 1 % |
|---|---|---|
| sur un seul match à la fois | +51 (+20 ; +82) | 25 |
| commun à une attaque ou une défense, durable | +137 (+99 ; +174) | 69 |
| sur un joueur, durable | +153 (+121 ; +184) | 76 |

**Pour un vrai modèle, elle ne marche pas du tout** (points mesurés, contre le service) :

| Modèle | Erreur en moins, cinq journées | Règle | Vrai |
|---|---|---|---|
| Linéaire seul | −1,3 % | −39 | +8 (−37 ; +53) |
| Arbres seuls | −0,3 % | −10 | −98 (−147 ; −50) |
| Trois états | −0,3 % | −7 | −92 (−142 ; −42) |
| La foule | −13,4 % | −403 | −126 (−188 ; −65) |
| Linéaire + arbres + trois états, poids réglés sur l'erreur | **+0,2 %** | +5 | **−56 (−89 ; −25)** |

La dernière ligne est la plus parlante : un modèle un peu plus juste en moyenne perd des points dans les six saisons. L'indice du diagnostic ajoute un savoir neuf et
sans biais. Un vrai modèle déplace toutes ses erreurs, et l'équipe achète justement là où il se trompe vers le haut.
**Conséquence : « 8 % d'erreur en moins » n'est pas la bonne façon de décrire la distance à 2600.**

## 4. Le repère humain

J'ai lu l'historique public de 3 800 managers, tirés au hasard parmi les 100 000 premiers du classement provisoire 2026-27. 1 699 ont joué
les six saisons. Ni nom ni identifiant gardé ; les saisons d'avant 2020-21 sont écartées à la lecture.

| | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Moyenne |
|---|---|---|---|---|---|---|---|
| 5 % meilleurs, choisis sur les **cinq autres** saisons | 2339 | 2523 | 2521 | 2485 | 2484 | 2282 | **2439** |
| Système, calendrier caché | 2224 | 2389 | 2288 | 2373 | 2325 | 2241 | **2307** |
| Système, calendrier normal | 2353 | 2409 | 2409 | 2379 | 2241 | 2291 | **2347** |

- **Écart à combler : +132 en caché** (environ +80 à +184), dans les six saisons. C'est la preuve qu'il reste plus que les +40 à +90 du diagnostic.
- **Le chiffre de 2578** (top 10 000) décrit des gens choisis après coup, donc chanceux. Les 1 % meilleurs font 2446 la saison où on ne les a pas choisis.
- **La comparaison nous flatte.** Avant 2025-26, les managers n'avaient qu'un banc renforcé, un triple capitaine et un free hit
  ([changement de 2025-26](https://www.premierleague.com/en/news/4373187/whats-new-for-202526-changes-in-fantasy-premier-league)) ; le simulateur en donne deux.
  Je l'estime à environ 40 points : leur niveau serait vers **2480** avec nos règles.
- **Dans l'autre sens** : en 2025-26, seule saison aux mêmes jokers, l'écart n'est que de 41 points en caché, et nul en normal.
- **2600 n'a pas la même valeur chaque année.** En 2025-26, le 41e mondial avait 2502 points et personne dans mon échantillon n'atteignait 2600. En 2021-22, le 18 000e y était encore.
- **La chance d'une saison pèse 100 points** (écart-type), pareil dans nos parties et chez les bons managers. D'où ces probabilités (estimé, loi normale) :

| Niveau moyen | 2307 | 2350 | 2400 | 2450 | 2500 | 2550 |
|---|---|---|---|---|---|---|
| Chance de finir une saison à 2600 | 0,2 % | 0,6 % | 2 % | 7 % | 16 % | 31 % |

## 5. Ce que ferait chaque expert

| Expert | La seule chose qu'il ferait et pas nous | Chiffre |
|---|---|---|
| **Spécialiste des compositions** | Annoncer les onze à la main, d'après conférences de presse et fuites. [FPL Review](https://docs.fplreview.com/the-model/projections/xmins/) le fait toute la semaine | Lu : Fantasy Football Scout, **1,63 erreur par onze**, RotoWire 2,02 ([comparateur de janvier 2021](https://europeangaming.eu/portal/latest-news/2021/01/08/84395/the-best-place-to-get-fpl-line-ups-predictions-a-new-tool-to-compare-the-rivals/), lu en extrait). Mesuré : notre modèle, **1,95** sur la même demi-saison. Soit 16 % d'erreurs en moins : **+20 à +50** (estimé d'après « un joueur sur quatre ») |
| **Parieur, teneur de cotes** | Partir du prix du marché, puis n'y ajouter que ce qu'il sait en plus ([Benter](https://www.gwern.net/doc/statistics/decision/1994-benter.pdf)), y compris les cotes de buteur | Cotes de match : 0 à 0,2 % d'erreur (diagnostic). Cotes de buteur et de minutes : **non mesurable ici**, pas d'archive datée |
| **Chercheur en optimisation** | Planifier les transferts futurs et en garder. Réglage usuel : [horizon 6, transfert gardé à 1,75](https://docs.fplreview.com/the-model/solvers/settings/) | Nous n'avons qu'un transfert en main 97,5 % des semaines. Doubler sa valeur : −8 (−33 ; +16). Plan complet : +0,3 par journée, non prouvé (README) |
| **Gérant quantitatif** | Payer pour les signaux lents, ignorer les rapides ([Gârleanu et Pedersen](https://www.nber.org/papers/w15205)) | Mesuré : à erreur égale, un savoir durable vaut **trois fois** un savoir d'un match (+153 contre +51) |
| **Météorologue** | Mélanger des prévisions **indépendantes** | Nos erreurs se ressemblent trop : corrélation de 0,98 à 0,995 entre nos trois modèles. Le mélange gagne 0,2 % d'erreur tel que joué (0,5 % avec une constante en plus) et perd 56 points. Il faut une source extérieure |
| **Analyste d'un club** | Juger le joueur sur son rôle : tirs, place sur le terrain, coups de pied arrêtés, pas sur ses points | Plafond **+104**, dont +54 si on en voit la moitié. Réaliste : +10 à +25 (estimé). Données de position : non mesurable ici |
| **Managers très bien classés** | Attendre les nouvelles, choisir selon les minutes, payer rarement un transfert ([entretien d'un des meilleurs](https://www.fantasyfootballscout.co.uk/2020/07/15/top-fpl-tips-and-advice-from-ffscout-hall-of-fame-number-three-fabio-borges)) | Ils font **+132** de plus que nous. Un groupe suivi par Scout a payé [environ deux transferts en 2025-26](https://www.fantasyfootballscout.co.uk/2026/05/29/who-finished-1st-in-fpls-the-great-and-the-good), nous 15. Mais les interdire coûte 53 points (diagnostic) : la cause est ailleurs |

**Une idée de spécialiste qui ne marche pas** : forcer chaque club à aligner onze joueurs. L'erreur sur les minutes ne baisse que
de 0,1 % (−0,2 ; +0,4). Le modèle le sait déjà.

## 6. Les hypothèses que personne ne discutait

| Hypothèse | Verdict | Mesure |
|---|---|---|
| Décider 16 h avant la deadline | **Ne coûte rien** pour les blessures officielles | Lire l'état à la deadline : −5 (−16 ; +6). Les fuites de composition ne sont pas dans cette mesure |
| Prévoir une moyenne | **Ne coûte rien** | Compter les absences pour capitaine et vice : −2 (−7 ; +3) ; pour le onze : +1 (−2 ; +5) |
| Juger un modèle à son erreur moyenne | **Coûte cher** | Voir section 3 : 0,2 % d'erreur en moins, −56 points |
| Équipe de départ sans information | **Peu, non prouvé** | Connaître le niveau futur en J1 seulement (plafond) : +25 (−12 ; +64) |
| Valeur fixe d'un transfert gardé | **Changer le nombre ne sert à rien** | −8 (−33 ; +16). C'est le plan qui manque, pas le réglage |
| Horizon fixe de cinq journées | Non refait | 1 → 3 → 5 rapportait +26 puis +27 (diagnostic). Un autre worker mesure 7 et 8 |
| Un seul modèle pour tous les postes | **Non mesuré** | L'erreur durable est proche d'un poste à l'autre (9 à 11 %) : pas de poste oublié visible |
| Le même objectif chaque année | **À changer** | Viser un rang ou un écart avec les bons managers est plus stable que 2600 |

## 7. Le chemin

Départ : 2307, calendrier caché. Tout est estimé, sauf la première ligne.

| Étape | Crédible | Optimiste |
|---|---|---|
| Essai 12, nouveau champion : +50 mesurés en caché, un peu gonflés par le choix | +35 | +50 |
| Jokers selon le gain prévu (essai 2 : +54 en caché, seul) | +20 | +35 |
| Compositions de spécialistes | +25 | +50 |
| Niveau durable, joueurs chers | +15 | +25 |
| Contribution défensive, depuis 2025-26 | +15 | +20 |
| **Total** | **2420** (2380 à 2450) | **2490** |
| Par journée | 63,7 | 65,5 |

Le total optimiste revient à égaler les meilleurs humains à règles égales (2480). **Pour 2600 de moyenne, il manque alors encore
110 points.** Il faudrait +293 depuis le départ, soit 88 % de tout ce que rapportent les minutes et le niveau futurs réunis (+332).
Je ne connais aucun métier qui y arrive.

## 8. Les cinq essais, dans l'ordre

1. **Jokers par gain prévu sur le champion actuel** (+15 à +35 en caché).
   Greffer l'essai 2 sur l'essai 12 avec `greffe_jokers.py`, corrections de la réunion 1 comprises : part réalisée par saison, wildcard à zéro après J38.
   Aucun nouveau réglage. Juger surtout en calendrier caché. Attention : la réunion 1 n'avait pas additionné les gains.
2. **Compositions prévues par des spécialistes** (+20 à +50).
   Chercher des pages archivées avec une heure antérieure à la deadline moins 16 h ; sinon commencer la collecte maintenant. Avant de jouer, compter les erreurs par
   onze : continuer seulement sous 1,75 (nous : 1,9). Ajouter à nos trois états une variable « annoncé titulaire » et
   garder son effet sur cinq semaines, en le réduisant selon la covariance des minutes (1 ; 0,76 ; 0,61 ; 0,46 de J+1 à J+4).
3. **Niveau durable du joueur, à part** (+10 à +25).
   Pour chaque joueur, une note par match d'une heure : somme de ses écarts à la prévision de base, ramenée vers zéro par
   n / (n + k). Régler k par tranche de prix sur les autres saisons ; ordre de grandeur, variance de l'écart : 0,1 à 0,2 sous 8 M, environ 1 au-dessus.
   Ajouter la **même** correction aux cinq journées, multipliée par la chance de 60 minutes. Remplacer les buts par les buts attendus quand ils existent.
   Différence avec l'essai 10 : c'est une correction après le modèle, pas une variable de plus.
4. **Choisir le mélange sur les points, pas sur l'erreur** (+5 à +20).
   Garder les modèles existants. Régler deux poids au plus sur la mesure « tenue » de `labo_previsions.py` (équipe de 15 gardée cinq journées),
   en laissant chaque fois une saison dehors. Refuser tout mélange qui n'améliore pas aussi les 21 préférés du jour.
5. **Équipes des bons managers, semaine précédente** (0 à +30, peu sûr).
   Choisir environ 200 managers sur leurs saisons passées, par une règle fixée d'avance. Lire leur équipe de la journée N−1, publique après sa deadline, et calculer
   leur part de possession moins celle de la foule. L'ajouter comme variable. Les équipes des saisons passées manquent : à juger sur 2026-27 seulement.

Après cela seulement : le plan avec transferts futurs (essai 14, coupé car trop long), quand il tiendra dans le temps.

## 9. Limites

- Quatre parties par saison : sous 30 points d'écart, ne rien conclure.
- Le monde simulé suppose un écart de niveau en cloche et stable, qui change lentement. La valeur des joueurs chers y repose sur une mesure large (3,8 à 8,9 %).
- Le comparateur de compositions date d'une demi-saison, compte les erreurs à sa façon et lit les nouvelles plus tard que nous. C'est un indice.
- L'échantillon de managers contient des gens encore actifs et bien classés cette année. Les 5 % sont donc les meilleurs parmi des joueurs déjà
  bons ; cela ne dépend pas de leur chance passée. Les règles ont changé en route (free hit de plus en 2021-22, joker entraîneur en 2024-25).
- Le R² de 0,151 [publié par FPL Review](https://docs.fplreview.com/articles/ultimate-truth/) n'est pas comparable : selon les joueurs retenus, le nôtre va de 0,04 à 0,19 sur les mêmes journées.
- **Variantes réalistes regardées hors journal** : état à la deadline, transfert gardé à 2, mélange à trois modèles,
  capitaine et onze avec absences, onze par club. À compter comme cinq regards ; aucune n'a gagné.
- Deux de mes calculs se sont chevauchés quelques secondes à quelques minutes, contre la consigne d'un seul processus.
- Saisons 2016-17 à 2019-20 : rien d'ouvert. xP, cotes de clôture, Understat : non utilisés.

## 10. Refaire

```bash
export OMP_NUM_THREADS=1
python3 -m recherche.contre_expertise mesurer niveau matrice moities clubs reperes
python3 -m recherche.contre_expertise mesurer managers elite conversion melange hypotheses club11 onze2020
python3 -m recherche.contre_expertise rejouer futur minutes5-futur niveau-100 joueur-2 match-2 club-2   # 3 à 5 minutes par nom
```

Il faut les tables de `recherche.diagnostic prep` et ses parties. Sorties : `data/recherche/contre-expertise/`. `collecter` refait
un échantillon de managers, sur d'autres pages que le mien, et remplace le fichier.
