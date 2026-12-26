# Ce qu'on savait vraiment avant chaque deadline (2020-21 à 2025-26)

## En bref

- L'état des joueurs (blessés, suspendus, doutes, tireurs) est retrouvé avant **chaque**
  deadline des six saisons. Il date de quelques heures au plus, sauf pour les six
  premières journées de 2020-21.
- Le calendrier tel qu'affiché est retrouvé aussi, à un jour près environ. Il ne diffère
  du calendrier final que pour 11 journées : des matchs reportés **après** la deadline.
- Un joueur annoncé à 0 % joue 0 minute dans 99,6 % des cas. C'est un signal quasi sûr
  que l'archive du simulateur ne donne pas.
- Les journées doubles sont en général affichées 1 à 4 semaines avant, presque jamais 8.
  Le calendrier final donné dès août est donc bien une fuite.
- Les blessures reconstruites après coup sont biaisées : **à ne pas utiliser**. Il n'y en
  a presque plus besoin.

Rien ici ne mesure un gain en points : ce sont des données, pas un essai.

## Sources

| Source | Ce qu'on y prend | Période | Fréquence |
|---|---|---|---|
| Randdalf/fplcache | réponse brute de l'API : joueurs, deadlines officielles | depuis le 18/04/2021 | 4 fois par jour |
| sertalpbilal/fpl_optimized, branche `webpage` | joueurs et calendrier de l'API | depuis le 29/10/2020 | plusieurs fois par jour |
| vaastav/Fantasy-Premier-League | versions de `players_raw.csv` et `fixtures.csv` | toute la période | environ une fois par semaine |

Le calendrier vient de fpl_optimized et vaastav : la réponse gardée par fplcache ne le
contient pas.

Écartés : FPL-Core-Insights (son calendrier 2025-26 garde des matchs dans leur ancienne
journée, et il y manque les journées 28 à 38 début décembre 2025, à ma lecture) ; l'archive fpl_optimized_data_archive
(dossiers datés dès le 11/09/2020, mais versés en 2023 : date impossible à prouver).
Rien de 2016-17 à 2019-20 n'a été ouvert.

## Pourquoi les dates sont sûres

- Instant retenu : la plus tardive de la date d'auteur, de la date de commit et du nom de
  fichier. Une donnée ne peut pas être plus récente que ça.
- fplcache : 0 à 62 secondes entre le nom du fichier et son commit, sur tout l'historique.
- Dans les 196 instantanés fplcache retenus, l'API désigne toujours la bonne journée
  comme « prochaine ».
- Aucune nouvelle de joueur (`news_added`) n'est postérieure à son instantané, toutes
  sources confondues.
- 186 calendriers vaastav comparés aux calendriers fpl_optimized qui les encadrent : 185
  identiques à l'un des deux, 1 intermédiaire (27/03/2023, annonces en cours).
- Une collecte refaite depuis des clones neufs donne des fichiers identiques à l'octet.

**Deadlines** : premier match moins 90 minutes tombe juste partout, sauf 2024-25 J15 (le
premier match, Everton-Liverpool, a été reporté après la deadline). La deadline officielle
est donc utilisée. 2022-23 J7 a une deadline mais aucun match joué.

Marge : l'instantané le plus serré précède la deadline de 3 minutes (2021-22 J22). C'est
permis, mais un mail envoyé plusieurs heures avant en saurait un peu moins.

## Couverture

Part des journées dont l'instantané a moins de 3 et 7 jours.

| Saison | Joueurs < 3 j | < 7 j | Âge médian | Max | Calendrier < 3 j | < 7 j | Max |
|---|---|---|---|---|---|---|---|
| 2020-21 | 86,8 % (33/38) | 97,4 % (37/38) | 0,10 j | 11,7 j | 86,8 % | 97,4 % | 11,7 j |
| 2021-22 | 100 % | 100 % | 0,15 j | 0,3 j | 100 % | 100 % | 1,2 j |
| 2022-23 | 100 % | 100 % | 0,15 j | 0,3 j | 100 % | 100 % | 1,0 j |
| 2023-24 | 100 % | 100 % | 0,19 j | 0,3 j | 100 % | 100 % | 1,0 j |
| 2024-25 | 100 % | 100 % | 0,19 j | 0,2 j | 100 % | 100 % | 1,0 j |
| 2025-26 | 100 % | 100 % | 0,18 j | 0,2 j | 97,4 % (37/38) | 97,4 % | 14,4 j |

Trous restants : 2020-21 J1 à J6 (âges 1,5 ; 4,1 ; 4,1 ; 4,2 ; **11,7** ; 3,3 jours) et le
calendrier de 2025-26 J1 (14,4 jours).

## Ce que vaut l'annonce

Une ligne = un joueur, une journée où son club joue. Six saisons.

| Chance annoncée | Joue 0 minute | Joue 60 minutes par match |
|---|---|---|
| 0 % | 99,6 % (42 195/42 368) | 0,1 % |
| 25 % | 92,8 % (1 679/1 809) | 2,3 % |
| 50 % | 74,2 % (1 022/1 378) | 10,0 % |
| 75 % | 50,7 % (1 772/3 493) | 27,9 % |
| 100 % (nouvelle levée) | 27,0 % (13 049/48 411) | 51,5 % |
| vide (jamais de nouvelle) | 54,0 % (31 198/57 740) | 32,6 % |

Les pourcentages officiels sont optimistes : « 75 % » veut dire une chance sur deux de
jouer. Attention, ces groupes contiennent beaucoup de remplaçants, qui joueraient peu même
en forme ; pour un titulaire, il faut croiser avec ses minutes récentes.

| Statut | 0 minute |
|---|---|
| i (blessé) | 98,9 % (12 554/12 698) |
| s (suspendu) | 98,3 % (747/760) |
| n (non disponible) | 99,5 % (1 314/1 320) |
| u (parti) | 100,0 % (27 580/27 590) |
| d (incertain) | 67,0 % (4 473/6 680) |
| a (disponible) | 41,7 % (44 247/106 151) |

Blessés, suspendus, partis ou à 0 %, par saison : 99,0 % ; 99,6 % ; 99,8 % ; 99,6 % ;
99,6 % ; 99,7 % à 0 minute. Chances 25/50/75, par saison :

| Saison | 25 % : 0 minute | 50 % | 75 % |
|---|---|---|---|
| 2020-21 | 93,2 % | 73,3 % | 57,9 % |
| 2021-22 | 90,8 % | 75,0 % | 50,5 % |
| 2022-23 | 92,9 % | 72,8 % | 49,9 % |
| 2023-24 | 89,5 % | 73,6 % | 46,9 % |
| 2024-25 | 95,0 % | 75,6 % | 47,0 % |
| 2025-26 | 96,0 % | 75,0 % | 51,2 % |

102 à 175 lignes par saison n'ont pas de fiche : le joueur n'était pas encore dans
l'instantané. Il faut les traiter comme inconnus.

## Ce que la foule garde quand même

Joueurs annoncés absents et possédés par au moins 5 % des équipes.

| Saison | Par journée, en moyenne | Maximum | Places mortes par équipe moyenne |
|---|---|---|---|
| 2020-21 | 5,1 | 11 | 0,46 |
| 2021-22 | 3,8 | 13 | 0,41 |
| 2022-23 | 4,9 | 11 | 0,58 |
| 2023-24 | 5,7 | 11 | 0,63 |
| 2024-25 | 3,5 | 8 | 0,35 |
| 2025-26 | 4,9 | 9 | 0,47 |

Une équipe moyenne traîne donc environ une demi-place morte, rien qu'avec ces joueurs. La
possession compte aussi les équipes abandonnées : elle ne dit pas ce que font les bons
managers, et la foule n'est pas un détecteur fiable de blessés.

## Journées doubles et blanches : depuis quand le savait-on ?

Unité : un club et une journée. Délai depuis lequel la double (ou la blanche) était
affichée sans interruption jusqu'à la deadline.

| Saison | Type | Nombre | Médiane (semaines) | ≥ 1 sem. | ≥ 2 sem. | ≥ 4 sem. | ≥ 8 sem. | Moins d'un jour |
|---|---|---|---|---|---|---|---|---|
| 2020-21 | doubles | 43 | 1,0 | 95 % | 35 % | 19 % | 0 % | 0 |
| 2020-21 | blanches | 44 | 0,4 | 45 % | 45 % | 9 % | 0 % | 8 |
| 2021-22 | doubles | 61 | 2,3 | 87 % | 77 % | 36 % | 0 % | 4 |
| 2021-22 | blanches | 61 | 0,1 | 38 % | 38 % | 11 % | 10 % | 18 |
| 2022-23 | doubles | 42 | 4,0 | 95 % | 90 % | 67 % | 5 % | 0 |
| 2022-23 | blanches | 22 | 2,3 | 82 % | 73 % | 9 % | 0 % | 0 |
| 2023-24 | doubles | 23 | 3,9 | 100 % | 91 % | 43 % | 0 % | 0 |
| 2023-24 | blanches | 23 | 2,3 | 91 % | 91 % | 30 % | 9 % | 2 |
| 2024-25 | doubles | 10 | 2,1 | 100 % | 80 % | 20 % | 20 % | 0 |
| 2024-25 | blanches | 10 | 3,7 | 80 % | 80 % | 40 % | 0 % | 2 |
| 2025-26 | doubles | 10 | 1,4 | 80 % | 0 % | 0 % | 0 % | 0 |
| 2025-26 | blanches | 10 | 2,6 | 100 % | 100 % | 40 % | 0 % | 0 |

« Moins d'un jour » comprend les reports décidés après la deadline, donc invisibles.
La règle de repli « visible 4 semaines avant » serait trop généreuse : la plupart des
doubles n'étaient pas encore affichées. Utiliser `calendrier_connu`. Les annonces de
presse et les pronostics des spécialistes précédaient parfois l'API ; ce n'est pas mesuré.

Toutes les doubles étaient affichées à la deadline. Les seuls écarts sont des matchs
prévus puis reportés : 2020-21 J16, J17, J34 ; 2021-22 J13, J17, J18, J20, J21, J22 ;
2023-24 J17 ; 2024-25 J15.

## Blessures reconstruites : le biais, et ma recommandation

L'idée : lire un instantané **postérieur** et garder les nouvelles dont `news_added` est
antérieur à la deadline. Chaque ligne rendue était bien affichée à la deadline. Mais une
blessure guérie, ou dont le texte a changé entre-temps, a disparu : être dans la liste
révèle que l'absence a duré. J'ai refait l'exercice avec vaastav seul sur 2021-22 à
2025-26, où la vérité est connue :

| Chance | Groupe | 0 minute cette journée | 0 minute la suivante |
|---|---|---|---|
| 0 % | vérité | 99,4 % (2 040/2 052) | 87,8 % |
| 0 % | reconstruites | 100 % (1 417/1 417) | 95,2 % |
| 0 % | effacées | 98,1 % (623/635) | 71,8 % |
| 50 % | vérité | 72,8 % (177/243) | 51,5 % |
| 50 % | reconstruites | **100 %** (116/116) | 72,6 % |
| 75 % | vérité | 47,5 % (466/981) | 34,0 % |
| 75 % | reconstruites | **90,1 %** (246/273) | 63,5 % |

Un « 75 % » reconstruit prédit 90 % d'absences au lieu de 47 % : c'est lire l'avenir. Même
à 0 %, la liste dit qui sera encore absent la semaine d'après.

**Recommandation : ne pas s'en servir**, ni dans les essais ni dans l'examen.
`blessures_reconstruites` existe séparément et ne rend par défaut que les joueurs à 0 %.
Elle ne servirait qu'à 2020-21 J1 à J6. Mieux vaut y garder l'instantané ancien, avec son
âge, et compter le trou.

Pour savoir depuis quand une blessure est connue, le `news_added` de `etat_joueurs` suffit
et ne fuit pas. Il donne la date de la **dernière** nouvelle, pas toujours celle de la
blessure.

## Utilisation

```python
from recherche.dates import deadline, etat_joueurs, calendrier_connu, matchs_sans_date
e = etat_joueurs("2023-24", 20)      # {"age_jours", "instant", "source", "perime", "joueurs"}
e["joueurs"][355]["chance_of_playing_next_round"]     # None, 0, 25, 50, 75 ou 100
calendrier_connu("2023-24", 20)      # {20: [(domicile, extérieur), ...], 21: ...}
matchs_sans_date("2023-24", 20)      # matchs reportés, sans journée : futures doubles
```

- Numéros de joueurs et de clubs : ceux de `simulateur.donnees`.
- `perime` vaut vrai si l'instantané précède la deadline précédente : la chance annoncée
  parle alors d'une autre journée. Aucun cas aujourd'hui.
- `penalties_order`, `corners_and_indirect_freekicks_order`, `direct_freekicks_order` :
  1 = premier tireur, None = inconnu.
- 2022-23 : avant le report général, le calendrier montre 10 matchs en J7, journée qui
  n'existe pas dans le simulateur. Ils finissent dans `matchs_sans_date`.

Refaire les données (moins d'une minute, 90 Mo de clones), les tests et les chiffres :

    python -m recherche.collecte_dates
    python -m unittest recherche.tests.test_dates
    python -m recherche.mesures_dates

## Limites

- Les groupes « 0 minute » mêlent titulaires et remplaçants.
- Le dépôt fpl_optimized pourrait disparaître ou être réécrit : garder une copie de
  `data/recherche/dates/` (10 Mo).
- fplcache et fpl_optimized ne commencent qu'en 2020-21. Pour les quatre saisons cachées,
  resterait l'historique de vaastav, non examiné ici : un essai qui repose sur ces données
  peut donc ne pas être transposable à l'examen.
