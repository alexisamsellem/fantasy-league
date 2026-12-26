# Ce qu'on savait vraiment avant chaque deadline (2020-21 à 2025-26)

## En bref

- Le mail principal peut partir **16 h avant** la deadline. Par défaut, `dates.py` ne rend
  donc que ce qui était affiché 16 h avant (`AVANCE_MAIL`), jamais plus récent.
- À cette heure-là, l'état des joueurs (blessés, suspendus, doutes, tireurs) est retrouvé
  pour **chaque** journée. Il a un jour au plus, sauf pour 2020-21 J1 à J6.
- Le calendrier tel qu'affiché est retrouvé aussi. Il ne diffère du calendrier final que
  pour 12 journées, à cause de reports annoncés plus tard.
- Un joueur annoncé à 0 % joue 0 minute dans 99,4 % des cas. C'est un signal quasi sûr
  que l'archive du simulateur ne donne pas.
- Attendre la deadline apporterait peu : 1,3 joueur populaire change d'état par journée,
  0,4 tombe à 0 %.
- Les journées doubles sont en général affichées 1 à 4 semaines avant, presque jamais 8.
  Le calendrier final donné dès août est donc bien une fuite.
- Les blessures reconstruites après coup sont biaisées vers l'avenir : la fonction a été
  **supprimée**.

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
- Dans tous les instantanés fplcache retenus (deadline et 16 h avant), l'API désigne toujours la bonne journée
  comme « prochaine ».
- Aucune nouvelle de joueur (`news_added`) n'est postérieure à son instantané, toutes
  sources confondues.
- 186 calendriers vaastav comparés aux calendriers fpl_optimized qui les encadrent : 185
  identiques à l'un des deux, 1 intermédiaire (27/03/2023, annonces en cours).
- Une collecte refaite depuis des clones neufs donne des fichiers identiques à l'octet.

**Deadlines** : premier match moins 90 minutes tombe juste partout, sauf 2024-25 J15 (le
premier match, Everton-Liverpool, a été reporté après la deadline). La deadline officielle
est donc utilisée. 2022-23 J7 a une deadline mais aucun match joué.

Coupe : un instantané ne sert que s'il est strictement antérieur à la deadline moins 16 h.
Sinon, on prend le précédent. Une avance négative est refusée. Un test vérifie que ces 16 h
sont bien celles de `fpl_advisor/envois.py`. Le vrai mail part au premier passage après
l'ouverture, donc souvent plus tard : la mesure est prudente.

## Couverture

Avec la coupe à 16 h. L'âge se compte jusqu'à la deadline, ces 16 h comprises.

| Saison | Joueurs < 3 j | < 7 j | Âge médian | Max | Calendrier < 3 j | < 7 j | Max |
|---|---|---|---|---|---|---|---|
| 2020-21 | 86,8 % (33/38) | 97,4 % (37/38) | 0,79 j | 11,7 j | 86,8 % | 97,4 % | 11,7 j |
| 2021-22 | 100 % | 100 % | 0,72 j | 1,0 j | 97,4 % | 100 % | 4,0 j |
| 2022-23 | 100 % | 100 % | 0,88 j | 1,0 j | 100 % | 100 % | 1,5 j |
| 2023-24 | 100 % | 100 % | 0,70 j | 0,9 j | 97,4 % | 97,4 % | 11,2 j |
| 2024-25 | 100 % | 100 % | 0,79 j | 1,0 j | 100 % | 100 % | 1,3 j |
| 2025-26 | 100 % | 100 % | 0,88 j | 1,0 j | 97,4 % | 97,4 % | 14,4 j |

Trous restants : 2020-21 J1 à J6 (âges 1,5 ; 4,1 ; 4,1 ; 4,2 ; **11,7** ; 3,3 jours), et
trois calendriers anciens, un en 2021-22, un en 2023-24 et un en 2025-26.

## Ce que vaut l'annonce

Une ligne = un joueur, une journée où son club joue. Six saisons.

| Chance annoncée | 0 minute, vu 16 h avant | 0 minute, vu à la deadline | 60 min par match, vu 16 h avant |
|---|---|---|---|
| 0 % | 99,4 % (41 679/41 929) | 99,6 % (42 195/42 368) | 0,2 % |
| 25 % | 92,4 % (1 596/1 728) | 92,8 % (1 679/1 809) | 2,4 % |
| 50 % | 72,9 % (1 139/1 562) | 74,2 % (1 022/1 378) | 10,2 % |
| 75 % | 53,5 % (1 988/3 716) | 50,7 % (1 772/3 493) | 27,0 % |
| 100 % (nouvelle levée) | 27,1 % (13 082/48 252) | 27,0 % (13 049/48 411) | 51,5 % |
| vide (jamais de nouvelle) | 54,2 % (31 404/57 974) | 54,0 % (31 198/57 740) | 32,5 % |

Les pourcentages officiels sont optimistes : « 75 % » veut dire une chance sur deux de
jouer. Attention, ces groupes contiennent beaucoup de remplaçants, qui joueraient peu même
en forme ; pour un titulaire, il faut croiser avec ses minutes récentes.

| Statut, vu 16 h avant | 0 minute |
|---|---|
| i (blessé) | 98,3 % (12 117/12 332) |
| s (suspendu) | 98,1 % (742/756) |
| n (non disponible) | 99,3 % (1 313/1 322) |
| u (parti) | 100,0 % (27 507/27 519) |
| d (incertain) | 67,4 % (4 723/7 006) |
| a (disponible) | 41,9 % (44 486/106 226) |

Blessés, suspendus, partis ou à 0 %, par saison : 98,8 % ; 99,3 % ; 99,5 % ; 99,4 % ;
99,5 % ; 99,6 % à 0 minute. Chances 25/50/75, par saison, 16 h avant :

| Saison | 25 % : 0 minute | 50 % | 75 % |
|---|---|---|---|
| 2020-21 | 93,1 % | 69,8 % | 61,8 % |
| 2021-22 | 91,2 % | 73,7 % | 52,4 % |
| 2022-23 | 92,9 % | 73,4 % | 54,5 % |
| 2023-24 | 88,2 % | 69,7 % | 51,1 % |
| 2024-25 | 94,6 % | 76,7 % | 48,7 % |
| 2025-26 | 95,1 % | 74,8 % | 51,4 % |

104 à 182 lignes par saison n'ont pas de fiche : le joueur n'était pas encore dans
l'instantané. Il faut les traiter comme inconnus.

## Un mail plus tardif vaudrait-il quelque chose ?

Joueurs possédés par au moins 5 % des équipes dont la présence annoncée change entre 16 h
avant et la deadline. 221 journées comparées (2020-21 J1 à J6 n'ont qu'un instantané).

| Saison | Changements par journée | Maximum | Baisses | Hausses | Tombés à 0 % | Journées touchées |
|---|---|---|---|---|---|---|
| 2020-21 | 1,41 | 6 | 1,06 | 0,34 | 0,38 | 56 % |
| 2021-22 | 1,87 | 7 | 0,95 | 0,92 | 0,45 | 61 % |
| 2022-23 | 1,19 | 7 | 0,81 | 0,38 | 0,38 | 46 % |
| 2023-24 | 1,32 | 8 | 0,76 | 0,55 | 0,34 | 39 % |
| 2024-25 | 1,08 | 6 | 0,71 | 0,37 | 0,32 | 42 % |
| 2025-26 | 0,76 | 4 | 0,58 | 0,18 | 0,34 | 42 % |
| **Total** | **1,27** | **8** | | | **0,37** | **48 % (105/221)** |

Ces changements sont justes : les 80 joueurs tombés à 0 % ont tous joué 0 minute, et sur
55 passés de 75 à 100 %, 6 seulement n'ont pas joué. Mais ils sont rares. Pour une équipe
moyenne, 0,16 place change d'état par journée et 0,04 tombe à 0 %, soit environ 1,5 fois
par saison (0,04 × 38). À 4 points le titulaire (hypothèse de ma part), cela ferait au plus
6 points par saison, moins ce que les remplaçants récupèrent. C'est un ordre de grandeur,
pas un essai. Le rappel envoyé 2 h 30 avant en capte déjà une partie.

## Ce que la foule garde quand même

Joueurs annoncés absents 16 h avant et possédés par au moins 5 % des équipes.

| Saison | Par journée, en moyenne | Maximum | Places mortes par équipe moyenne |
|---|---|---|---|
| 2020-21 | 5,0 | 10 | 0,47 |
| 2021-22 | 3,8 | 10 | 0,42 |
| 2022-23 | 4,8 | 12 | 0,57 |
| 2023-24 | 5,7 | 12 | 0,65 |
| 2024-25 | 3,3 | 8 | 0,33 |
| 2025-26 | 4,8 | 9 | 0,47 |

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

Écarts avec le calendrier final, 16 h avant :

- matchs prévus puis reportés : 2020-21 J16, J17, J34 ; 2021-22 J13, J17, J18, J20, J21,
  J22 ; 2023-24 J17 ; 2024-25 J15 ;
- une double pas encore affichée : 2021-22 J23, un match (club 5 contre club 18).

À la deadline même, cette double était affichée.

## Blessures reconstruites : le biais, et pourquoi la fonction n'existe plus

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

**La fonction `blessures_reconstruites` a donc été supprimée**, pour que personne ne s'en
serve par erreur. Elle n'aurait servi qu'à 2020-21 J1 à J6 : on y garde l'instantané
ancien, avec son âge. Les chiffres ci-dessus viennent de la version supprimée et ne sont
plus recalculés par `mesures_dates.py`.

Pour savoir depuis quand une blessure est connue, le `news_added` de `etat_joueurs` suffit
et ne fuit pas. Il donne la date de la **dernière** nouvelle, pas toujours celle de la
blessure.

## Utilisation

```python
from recherche.dates import deadline, etat_joueurs, calendrier_connu, matchs_sans_date, presence
e = etat_joueurs("2023-24", 20)      # {"age_jours", "instant", "source", "perime", "joueurs"}
e["joueurs"][355]["chance_of_playing_next_round"]     # None, 0, 25, 50, 75 ou 100
calendrier_connu("2023-24", 20)      # {20: [(domicile, extérieur), ...], 21: ...}
matchs_sans_date("2023-24", 20)      # matchs reportés, sans journée : futures doubles
presence("2023-24", 20, range(20, 25))    # {joueur: [probabilité par journée]}
```

- Tout est vu 16 h avant la deadline. `avance_h=0` donne la deadline même : pour mesurer
  seulement, pas pour un essai, car le mail serait déjà parti.
- `presence` appelle la règle des mails (`fpl_advisor/systeme.py`) sans la recopier. Un
  joueur sans fiche vaut 1. Les dates des journées suivantes sont celles affichées à
  l'époque ; en 2020-21 jusqu'à J32, la source ne les donne pas et ce sont les définitives.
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
