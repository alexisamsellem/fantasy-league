# Cotes et Understat, 2020-21 à 2025-26

## À retenir
- Les cotes sont complètes : 380 matchs par saison, 2 280 en tout, tous reliés.
- Understat est complet de 2020-21 à 2023-24 et en 2025-26. **Trou en 2024-25** : aucune
  ligne joueur après le 7 avril 2025 (71 matchs). Le xG par équipe, lui, est complet.
- **understat.com ne répond plus** (26/12/2026) : toutes les adresses renvoient la page
  « We will come back soon ». Impossible donc de compter dessus en direct aujourd'hui.
- Les copies de tiers sont fiables là où on a pu les recouper (section 3).
- À 16 h de la deadline (heure du mail principal), les cotes ne couvrent que 38 à 65 %
  des matchs.

## Refaire les données
```
python -m recherche.collecte_cotes              # --rafraichir pour retélécharger
python -m recherche.collecte_understat          # demande git et pyarrow (installé ici par pip)
python -m recherche.verif_copies                # section 3
python -m unittest recherche.tests.test_marche  # 8 tests, passés
```
Sorties dans `data/recherche/cotes/` et `data/recherche/understat/`. Lecture :
`recherche/marche.py` (`buts_attendus`, `proba_sans_but_encaisse`, `understat`,
`understat_equipes`). `recherche/collecte_commun.py` sert aux deux collectes.
La deadline vient de `recherche/dates.py` (sinon : premier coup d'envoi moins 90 min).

## 1. Cotes (football-data.co.uk)
Ce que dit le site :
- notes.txt : « Betting odds for weekend games are collected Friday afternoons, and on
  Tuesday afternoons for midweek games. »
- matches.php : « odds are collected for the downloadable weekend fixtures on Fridays
  afternoons generally not later than 17:00 British Standard Time. Odds for midweek
  fixtures are collected Tuesdays not later than 13:00 British Standard Time. »

Règle retenue : relevé = vendredi 17 h (match de vendredi à lundi) ou mardi 13 h (mardi à
jeudi), heure de Londres. La cote est « connue » si le relevé précède la deadline **et**
si le match se joue au plus 48 h après la deadline.

La limite des 48 h est une prudence voulue. D'après le site, la cote d'un match du lundi
serait relevée le vendredi, donc avant une deadline du samedi. Je l'écarte quand même
(consigne). Pour l'assouplir : `ECART_MAX` dans `collecte_cotes.py`. L'heure du relevé est
une estimation : le fichier ne la donne pas.

| Saison | Matchs reliés | Corrélation buts attendus / réels | Moyenne attendue / réelle | Cote connue avant la deadline | Écartées seulement par les 48 h (dont lundi) |
|---|---|---|---|---|---|
| 2020-21 | 380 | 0,316 | 1,38 / 1,35 | 274 (72,1 %) | 55 (37) |
| 2021-22 | 380 | 0,455 | 1,39 / 1,41 | 324 (85,3 %) | 19 (12) |
| 2022-23 | 380 | 0,376 | 1,40 / 1,43 | 324 (85,3 %) | 22 (16) |
| 2023-24 | 380 | 0,425 | 1,54 / 1,64 | 319 (83,9 %) | 23 (17) |
| 2024-25 | 380 | 0,357 | 1,53 / 1,47 | 347 (91,3 %) | 22 (16) |
| 2025-26 | 380 | 0,312 | 1,42 / 1,38 | 345 (90,8 %) | 28 (21) |

### Couverture selon l'heure de décision
`buts_attendus(saison, gw, avance_h=16)` et `proba_sans_but_encaisse` ne gardent une cote
que si son relevé probable précède la deadline d'au moins `avance_h` heures.
**La valeur par défaut est 16** (mail principal) ; `avance_h=0` juge à la deadline.

| Saison | À 16 h de la deadline | À 0 h |
|---|---|---|
| 2020-21 | 146 / 380 (38,4 %) | 274 (72,1 %) |
| 2021-22 | 209 (55,0 %) | 324 (85,3 %) |
| 2022-23 | 221 (58,2 %) | 324 (85,3 %) |
| 2023-24 | 225 (59,2 %) | 319 (83,9 %) |
| 2024-25 | 248 (65,3 %) | 347 (91,3 %) |
| 2025-26 | 196 (51,6 %) | 345 (90,8 %) |

Le site dit « au plus tard » 17 h (13 h le mardi) : je prends cette borne, donc ces parts
sont prudentes. Les corrélations du tableau ci-dessus portent sur tous les matchs.

Buts attendus : marge retirée en proportion, puis deux lois de Poisson indépendantes
ajustées à 1X2 et plus/moins 2,5 buts (cotes moyennes du marché). Proba de ne pas
encaisser = exp(-buts attendus adverses). Les cotes de clôture sont à part, dans
`cloture-<saison>.csv` : **à ne jamais utiliser**, `marche.py` ne les lit pas.

## 2. Understat
Sources, toutes figées à un commit (détail en tête de `collecte_understat.py`) :
vaastav (fiches joueur, 2020-21 à avril 2025), TheodorUtvik/fpl-intelligence (2025-26),
ganendraditya/understat-data sur Hugging Face (xG par équipe 2020-21 à 2024-25),
ChrisMusson/FPL-ID-Map (identifiants). Les trois dernières sont des copies de tiers.

| Saison | Lignes joueur | Matchs avec lignes joueur | Matchs avec xG équipe | Minutes FPL avec un joueur relié | Minutes FPL avec une ligne Understat | Minutes à 5 min près de FPL | Corrélation xG équipe / somme des joueurs |
|---|---|---|---|---|---|---|---|
| 2020-21 | 10 393 | 380 | 380 | 100 % | 100 % | 99,3 % | 0,996 |
| 2021-22 | 10 485 | 380 | 380 | 100 % | 100 % | 97,8 % | 0,996 |
| 2022-23 | 11 345 | 380 | 380 | 100 % | 100 % | 96,8 % | 0,997 |
| 2023-24 | 11 384 | 380 | 380 | 100 % | 100 % | 89,6 % | 0,997 |
| 2024-25 | 9 133 | **309** | 380 | 100 % | **79,2 %** | 92,7 % | 0,980 |
| 2025-26 | 11 452 | 380 | 380 | 100 % | 99,7 % | 92,0 % | 1,000 (xG équipe = somme) |

Liens : table d'identifiants, gardée seulement si les matchs concordent avec les minutes
FPL (au moins 80 % ; tous les liens gardés sont à 95 % ou plus) ; sinon nom + mêmes
matchs. Aucun joueur ayant joué n'est resté non relié. Quelques joueurs à très peu de
minutes (10 en 2024-25, 7 en 2025-26) sont liés par la table sans match pour le vérifier
(« table, sans match pour vérifier » dans `liens-<saison>.csv`). Les joueurs sans aucune
minute restent sans lien.

Limites :
- le xG équipe 2025-26 est la somme des joueurs (sans buts contre son camp) ;
- les fiches sont des photos prises après coup : Understat a pu corriger des chiffres ;
- une ligne est visible 3 h après le coup d'envoi, avant la deadline demandée ;
- un complément par les tirs (JaseZiv/worldfootballR_data) n'apportait rien (ses tirs
  s'arrêtent en janvier 2025) : retiré.

**Sans donnée n'est pas zéro.** Un joueur qui a joué (d'après FPL) sans ligne Understat a
une ligne `donnee = 0`, `source = manquant`, tous les chiffres vides (`None`), minutes
comprises : 2 434 lignes en 2024-25, 40 en 2025-26, aucune avant. Tout calcul de moyenne
doit les écarter. En 2025-26, la copie oublie 16 joueurs entiers (1 942 minutes, dont
Kinsky, Kepa, Maddison, Colwill).

## 3. Peut-on faire confiance aux copies ?
`python -m recherche.verif_copies`

| Copie | Comparée à | Recoupement | Résultat |
|---|---|---|---|
| Hugging Face, xG équipe 2020-21 à 2023-24 | vaastav (fiches d'équipe) | 3 040 lignes, toutes retrouvées | xG, xGA, npxG : 100 % identiques, écart max 0 |
| Hugging Face, 2024-25 | vaastav | 618 lignes (jusqu'au 5 avril) | 99,68 % identiques, écart max 0,024 |
| fpl-intelligence, 2025-26 | vaastav | **aucun match commun** | comparaison impossible |
| fpl-intelligence, 2025-26 | footyseasons (autre collecte, cumuls saison) | 521 joueurs | minutes, xG, xA : 100 % identiques à 0,01 près |
| vaastav, 2020-21 à 2023-24 (témoin) | footyseasons | 524 à 570 joueurs par saison | 100 % identiques |
| FPL-ID-Map | id_dict de vaastav 2021-22 et 2022-23 | 608 et 620 joueurs | tous d'accord |

Chaque joueur-match contre l'API FPL (xG d'Opta, un autre modèle : on n'attend pas
l'égalité). Buts identiques : 100 % partout, 99,991 % en 2025-26.

| Saison | Source des lignes | Corrélation xG | Corrélation xA |
|---|---|---|---|
| 2022-23 (xG FPL incomplet en début de saison) | vaastav | 0,735 | 0,599 |
| 2023-24 | vaastav | 0,947 | 0,748 |
| 2024-25 | vaastav | 0,933 | 0,738 |
| 2025-26 | fpl-intelligence | 0,927 | 0,725 |

**Verdict.** Oui pour le xG équipe et la table d'identifiants. Oui aussi pour la copie
2025-26, avec une réserve : elle n'est recoupée qu'avec une autre copie tierce (au niveau
des cumuls, pas match par match) et avec le xG FPL, où elle ressemble à vaastav.

**Source directe.** Essayée le 26/12 à une requête par seconde (`/league/EPL/2026`,
`getLeagueData/EPL/2025` et `2026`, `getMatchData/28778`, `js/league.min.js`, avec
`X-Requested-With`) : réponse 200, mais toujours la même page d'attente, sans aucun
JavaScript. Même chose depuis un second réseau (Firecrawl). Rien à contourner : arrêt.
Aucun échantillon comparé à la source.

**Trou 2024-25 après le 7 avril : laissé.** Aucune copie vérifiée ne le couvre match par
match (footyseasons n'a que des cumuls de saison).

## 4. En direct, saison 2026-27 (urllib, sans clé, testé le 26/12/2026)
- `fixtures.csv` : OK, 10 matchs de Premier League (26-27/12) avec AvgH et Avg>2.5.
  Fichier daté du jeudi 24/12 à 14 h 45 GMT (semaine de Noël).
- `mmz4281/2627/E0.csv` : OK, 160 matchs joués jusqu'au 21/12, mis à jour le 21/12 au soir.
- Moment d'apparition des cotes : le site annonce vendredi au plus tard 17 h et mardi au
  plus tard 13 h. Je ne l'ai pas observé sur plusieurs semaines ; le fichier actuel, daté
  d'un jeudi, montre que ce calendrier varie. Si la deadline tombe avant le relevé, il n'y
  aura pas de cote.
- understat.com (`/league/EPL/2026` et `getLeagueData`) : **hors service**, page
  d'attente. Durée inconnue. Ne rien faire dépendre d'Understat en service sans repli
  (l'API FPL fournit expected_goals et expected_assists). Des copies GitHub contiennent
  du 2026-27 (oladeeayo/pl-catalogue, tirs au 21/12 ; fpl-intelligence, au 27/10), mais leur
  régularité n'est pas vérifiée.

## Saisons cachées 2016-17 à 2019-20
Rien collecté, rien ouvert. Existence : `E0.csv` présent chez football-data pour les quatre
saisons ; chez vaastav, seul 2019-20 a un dossier Understat (équipes, pas de fiches joueur).
