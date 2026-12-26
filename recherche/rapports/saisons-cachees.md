# Saisons cachées 2016-17 à 2019-20 : prêtes pour l'examen

Travail fait à l'aveugle : aucun point, but, classement ou score de méthode n'a été
affiché, et aucune partie n'a été jouée sur ces saisons. Ce rapport ne contient que
des comptes et des oui/non.

## Utiliser

- Refaire les fichiers : `python3 -m recherche.saisons_cachees` (15 secondes), dans
  `data/recherche/cachees/`.
- Charger, le jour de l'examen seulement : `recherche.saisons_cachees.charger("2016-17",
  examen=True)`. Sans `examen=True`, refus.
- Contrôler : `python3 -m unittest recherche.tests.test_saisons_cachees` (17 tests, réussis).
- `recherche/saisons_cachees_empreintes.json` contient les empreintes des fichiers
  contrôlés. S'ils changent, le chargement s'arrête.

Les fichiers reconstruits passent par le `charger` du simulateur, inchangé.
`simulateur/` n'a pas été touché.

## Contrôles

| Contrôle | 2016-17 | 2017-18 | 2018-19 | 2019-20 |
|---|---|---|---|---|
| Matchs / clubs / journées | 380 / 20 / 38 | 380 / 20 / 38 | 380 / 20 / 38 | 380 / 20 / 38 |
| 19 matchs à domicile par club | oui | oui | oui | oui |
| Rencontres, dates et scores égaux à football-data.co.uk | 380/380 | 380/380 | 380/380 | 380/380 |
| Calendrier égal au `fixtures.csv` de l'archive | pas de fichier | pas de fichier | oui | oui |
| Score = buts des joueurs + contre son camp | 760/760 | 760/760 | 760/760 | 760/760 |
| Minutes par équipe entre 900 et 995 (hors expulsions) | oui | oui | oui | oui |
| Joueurs, tous avec poste, prix et club | 683 | 647 | 624 | 666 |
| Joueurs vus sous plusieurs clubs | 32 | 27 | 4 | 7 |
| Joueurs dont lignes et total de fin de saison diffèrent | 0 | 0 | 1 (minutes seulement) | 0 |
| Joueurs avec une saison précédente | 451 | 435 | 421 | 430 |

**Preuve sur une saison connue.** 2020-21 a été refaite sans calendrier, noms de clubs,
postes ni club par ligne. Le résultat est exactement celui de
`simulateur.donnees.charger("2020-21")`, champ par champ.

**Limite des minutes.** La consigne disait 990 au plus. Le jeu arrondit chaque
remplacement : 87 équipes sont entre 991 et 993 minutes en 2016-17, et on voit
la même chose en 2020-22. Le test accepte donc jusqu'à 995.

## Choix faits

- **Club à chaque match** : le club à domicile est l'adversaire des visiteurs, et
  inversement. Le club de fin de saison n'est pas utilisé.
- **Noms des clubs** : `master_team_list.csv`, confirmés par les codes de club et par
  football-data.co.uk.
- **2019-20** : les journées 39 à 47 deviennent 30 à 38. Les trois autres saisons sont déjà
  numérotées de 1 à 38.
- **Match reporté en 2019-20** : un match prévu en journée 29 a été joué après l'arrêt.
  L'archive garde 59 lignes vides à l'ancienne date. Elles sont retirées ; sinon le
  simulateur garderait la ligne vide et perdrait la vraie. Ces 59 joueurs ont tous
  une autre ligne en journée 29.
- **2015-16 n'est pas laissée vide**, car deux sources fiables existent :
  - joueurs : l'historique officiel du jeu, archivé dans `players/<nom>/history.csv`.
    Même méthode testée sur 2016-17 : 434 joueurs retrouvés sur 435, 0 écart sur les
    minutes, points, bonus, buts et passes. Les 232 joueurs sans ligne 2015-16
    restent sans passé ;
  - clubs : les 380 scores de football-data.co.uk.
- **Passé vide** : testé quand même sur une saison factice, sans passé puis avec un passé
  partiel. Le « mélange » et la politique « simple » vont au bout.
- **Actions défensives** : 2016-17 à 2018-19 les ont, mais le jeu ne les payait pas. Elles
  sont retirées des fichiers reconstruits, sinon le simulateur croirait qu'elles
  rapportaient. Elles restent dans `brut/`.

## Colonnes absentes : le candidat doit s'en passer

Par match, dans les quatre saisons :
- **xG, xA, xG concédés et titularisations** (`expected_*`, `starts`). Comme pour 2020-22,
  le simulateur met les buts, les passes et « 60 minutes ou plus » à la place ;
- `defensive_contribution` ;
- `xP`, la prévision officielle du jeu, présente dans chaque saison 2020-26 ;
- `position` et `team` : refaits.

Par joueur : l'ordre des tireurs de penalties, corners et coups francs. `news_added` manque
aussi en 2016-17.

En plus de 2020-26, pour 2016-17 à 2018-19 seulement : passes clés, grosses occasions
créées et ratées, passes tentées, dribbles. Un modèle entraîné sur 2020-26 ne peut pas
les apprendre.

## Blessés et calendriers datés (historique Git de l'archive)

« Journées couvertes » : au moins un instantané entre la deadline précédente et celle de la
journée (deadline estimée à une heure avant le premier match). Seules les dates ont été
lues, pas le contenu.

| Saison | `players_raw.csv` (statut, nouvelles) | `fixtures.csv` |
|---|---|---|
| 2016-17 | aucun pendant la saison | aucun |
| 2017-18 | 1 utile, le 25/12/2017 (journée 20) | aucun |
| 2018-19 | 41 versions, 37 journées sur 38 (manque la 20) ; 13 à moins de 48 h | 1, après la saison |
| 2019-20 | 54 versions, 36 journées sur 38 (manquent 35 et 37) ; 14 à moins de 48 h | 45 versions, mêmes 36 journées |

Un candidat qui dépend des blessés datés n'aurait donc presque rien sur 2016-17 et 2017-18.

## Trous restants et points à régler avant l'examen

1. **Entraînement.** La règle de l'examen dit « entraîné sur 2020-21 à 2025-26 ». Le code en
   service s'entraîne sur `donnees.SAISONS`, qui s'arrête à 2024-25. À trancher pour que
   le candidat et l'adversaire soient à égalité.
2. **Lancement.** `simulateur.course` charge ses saisons avec `donnees.charger`. L'examen
   doit utiliser `recherche.saisons_cachees.charger`.
3. **Covid.** Le jeu réel a donné des transferts illimités avant la reprise de 2020. Le
   simulateur ne le fait pas, pour aucun des deux adversaires.
4. **Calendrier final.** Comme pour 2020-26, la vue montre dès le début les reports connus
   plus tard, y compris la reprise après le Covid.
5. **Un joueur de 2018-19** a un total de minutes différent de la somme de ses lignes. Non
   corrigé.
