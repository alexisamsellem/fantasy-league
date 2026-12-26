# Nouvelles sources : lesquelles valent la peine ?

Écrit le 26/12/2026. Étude hors jeu : le juge n'a pas été lancé, aucun fichier existant n'a été modifié.
Les intervalles entre parenthèses sont à 90 %.

## 1. Décision

| Source | Décision | Pourquoi | Coût | Jugeable sur |
|---|---|---|---|---|
| **1. Choix des bons managers** | **À laisser** | Vus avec une journée de retard, ils ne font pas mieux que la foule. Apport au modèle : 0,01 % | 0 € | 2021-22 à 2024-25, et 2026-27 |
| **2. Compositions probables** | **À laisser** pour l'instant | Pas d'archive datée utilisable trouvée ; les deux grands sites interdisent la lecture automatique | 298 € par mois hors taxe pour la seule offre par API chiffrée | nulle part directement |
| **3. Cotes par joueur** | **À payer seulement si la 4 est refusée** | Archives dès mai 2023, à l'heure voulue. Gain non mesuré | 59 $ une fois | 2023-24 à 2025-26 au mieux |
| **4. Prévisions Solio** | **À prendre, si l'auteur l'autorise** | Seule source qui ajoute quelque chose : 0,8 % d'erreur en moins sur cinq journées | 0 € pour l'archive ; accès direct à négocier | 2025-26 et 2026-27 |

**Aucune de ces sources ne mène à 2600.** Il faut environ 8 % d'erreur en moins (rapport `diagnostic.md`).
La meilleure en donne 0,8 %. Avec la règle « 1 % vaut environ 30 points », cela ferait **environ 25 points
par saison (14 à 36)**. C'est une conversion, pas un essai joué.

## 2. Les choix des bons managers

### Ce qui existe

- **L'API du FPL répond d'ici.** Elle donne l'équipe de chaque compte après la deadline, pour la saison en
  cours seulement. On ne connaît donc jamais que l'équipe de la journée précédente.
- **Trouver les bons managers sans parcourir le jeu** : la page publique « Elite » de LiveFPL liste
  1000 comptes avec leurs rangs passés. Une seule page à lire.
- **Une archive datée existe déjà**, et c'est la trouvaille principale : le dépôt public
  `sertalpbilal/fpl_optimized` garde, journée par journée, l'équipe d'environ 1000 managers « Prime »,
  choisis d'après leur passé. On peut donc juger l'idée sur quatre saisons, pas seulement sur 18 journées.

| Groupe | Comment il est choisi | Période | Équipes par journée |
|---|---|---|---|
| Prime | Résultats passés | 2021-22 (dès J12) à 2024-25 | 718 à 1000 |
| Notre liste | Rangs de 2020-21 à 2025-26 seulement | 2026-27, J1 à J16 | 200 |
| Tête du classement | Classement du moment, top 10 000 | 2020-21 (dès J17) à 2026-27 | environ 728 |

Dates vérifiées par l'historique Git. Listes Prime publiées le 14/11/2021, le 06/08/2022, le 13/08/2023 et
le 16/08/2024. Celle de 2021-22 n'est utilisée qu'après sa parution. Celle de 2022-23 est parue quelques
heures après la première deadline. En 2023-24 et 2024-25, je ne garde que les comptes présents dans la liste d'août.

**Notre liste 2026-27** : règle écrite avant toute mesure. Parmi les 1000 comptes, les 200 meilleurs selon la moyenne du
logarithme du rang, au moins cinq saisons sur six. Les 200 comptes ont été confirmés par l'API. Environ
3400 requêtes, une par seconde, aucun refus.

### Le résultat

Points réels, par joueur et par journée, des 21 joueurs préférés (2 gardiens, 7 défenseurs, 8 milieux,
4 attaquants), parmi ceux qui ont un match.

| Groupe | Journées | Contre la foule, même retard | Contre la foule du jour | Contre notre modèle |
|---|---|---|---|---|
| **Prime** | 137 | **+0,03 (−0,10 ; +0,16)** | −0,18 (−0,31 ; −0,06) | **−1,03 (−1,21 ; −0,85)** |
| **Notre liste, 2026-27** | 15 | +0,23 (−0,10 ; +0,57) | −0,09 (−0,42 ; +0,24) | −0,33 (−0,60 ; −0,04) |
| Tête du classement | 215 | +0,12 (+0,04 ; +0,20) | −0,09 (−0,17 ; −0,01) | −0,89 (−1,02 ; −0,76) |

En 2026-27, en points par joueur : notre liste 4,46 ; foule du jour 4,55 ; foule de la veille 4,24 ; notre modèle 4,80.

Une partie de l'écart avec le modèle vient des journées doubles, que le modèle voit venir. Sans elles,
Prime reste à −0,65 (−0,79 ; −0,50).

**Et si on les ajoute à notre modèle ?** C'est la vraie question. Régression apprise sur les autres saisons,
joueurs achetables, erreur en moins par rapport au modèle et à la foule réunis :

| Signal ajouté | Journée en cours | Cinq journées |
|---|---|---|
| Prime | +0,01 % (−0,05 ; +0,06) | −0,01 % (−0,02 ; +0,01) |
| Achats nets de Prime | +0,01 % (−0,06 ; +0,07) | 0,00 % (−0,01 ; 0,00) |
| Tête du classement | −0,01 % (−0,04 ; +0,01) | +0,01 % (−0,01 ; +0,02) |
| Prime puis notre liste, cinq saisons | +0,02 % (−0,03 ; +0,08) | 0,00 % (−0,02 ; +0,02) |
| Notre liste seule, 2026-27 | −0,13 % (−0,40 ; +0,16) | +0,30 % (+0,16 ; +0,47) |

La dernière case est positive, mais elle vient d'une demi-saison, apprise et jugée sur ses deux moitiés.
Quatre saisons complètes disent zéro : je ne la retiens pas.

### L'échantillon suffit-il ?

- **2026-27 seule : non.** L'écart varie de 0,8 point d'une journée à l'autre. Il faudrait environ
  100 journées pour voir un écart de 0,2 point.
- **Avec l'archive : oui, pour écarter un gain utile sous cette forme.** La borne haute, 0,06 %, vaut environ 2 points par saison.

**Pourquoi rien ?** Notre explication, non mesurée : la foule copie vite les bons choix, et le modèle lit déjà la foule.
Les meilleurs se distinguent peut-être par le capitaine, les jokers et le moment des transferts, pas par
la liste des joueurs. Leurs jokers et leurs capitaines n'ont pas été étudiés ici.

### Conditions d'usage

Les conditions de premierleague.com limitent l'usage au privé et personnel, et interdisent de constituer
une base de données sans accord. Je n'ai pas trouvé de conditions propres à l'API. Ce point concerne aussi
les données FPL que le projet utilise déjà. Pour LiveFPL, pas trouvé de conditions.

## 3. Les compositions probables

| Site | Testé d'ici | Archive datée | Conditions |
|---|---|---|---|
| Fantasy Football Scout | répond | pas trouvée | extraction automatique ou en masse **interdite** |
| RotoWire | répond | une rubrique d'environ 27 articles datés : presque tout en 2023-24, un en 2024-25, un en 2025-26 | lecture automatique **interdite** sans accord écrit |
| Fantasy Football Pundit | **refus (403)** | non vérifiable | non lues |
| FPLedits, Match XI | répondent | pas trouvée | rien trouvé sur l'automatisation |
| Sportmonks (API) | page de prix lue | archives des compositions *probables* : pas trouvé | payant, prévu pour un usage automatique |
| Archives du web (archive.org) | **connexion coupée** | non vérifiable d'ici | |

- **Journées couvertes sur 2020-26 : aucune saison complète trouvée.** Pas de dépôt GitHub daté trouvé non plus.
- **Sportmonks** : forfait Growth à 99 € par mois, plus l'option à 199 € par mois, hors taxe. Soit 298 € par mois.
- **Dans un mail automatique** : pas avec Scout ni RotoWire. Avec Sportmonks oui, mais sans rien pouvoir
  juger d'avance.
- **Ce qu'on peut mesurer à la place** : les minutes prévues par Solio, archivées avant chaque deadline.
  Elles retirent 0,51 % d'erreur sur cinq journées (+0,25 ; +0,77), et 0,13 % (−0,18 ; +0,44) sur la
  journée en cours. On est loin du plafond de +237 points, qui suppose de tout savoir.

## 4. Les cotes par joueur

| Fournisseur | Couverture anglaise | Heure des cotes | Prix |
|---|---|---|---|
| **The Odds API** | Buteur et passeur, annoncés depuis le 03/05/2023 ; bookmakers américains seulement | Toutes les 5 minutes : on peut demander « 16 h avant » | 59 $ pour un mois |
| **StrikerAPI** | 2024-25 et 2025-26 complètes, 2026-27 en cours ; 12 % de 2023-24 | API : une seule capture, juste avant le match | 49 $ pour un mois, ou 199 $ les fichiers |
| Betfair, données historiques | **refus (403) d'ici** | non vérifiable | non vérifié |
| football-data.co.uk (déjà utilisé) | cotes de match, pas de joueur | | gratuit |

- **Archive gratuite de cotes par joueur : pas trouvée.**
- **Piège de StrikerAPI** : une cote prise juste avant le match arrive *après* la deadline FPL pour presque tous
  les matchs. Elle connaît déjà les compositions. S'en servir pour juger serait tricher.
- **Calcul des 59 $** : environ 1300 matchs, 2 marchés, 10 crédits chacun, soit 26 000 crédits. Le forfait à
  30 $ en donne 20 000 : assez pour les buteurs seuls. Celui à 59 $ en donne 100 000.
- **En direct** : StrikerAPI offre 500 crédits gratuits par mois et compte 408 crédits pour toutes les journées
  d'un mois. The Odds API offre aussi 500 crédits. Les deux demandent un compte, que je n'ai pas créé.
- **Conditions** : les deux autorisent le stockage et l'analyse, et interdisent de revendre les données brutes.
- **Jugement** : trois saisons au plus. La règle « 4 saisons sur 6 » ne peut pas s'appliquer.
- **À espérer** : je n'ai pas de mesure. Les cotes de match n'apportent que 0,2 %. Solio, qui dit s'appuyer sur
  les marchés, apporte 0,8 % : c'est mon meilleur repère, pas une preuve.
- La couverture réelle, match par match, n'a pas été vérifiée : il faut une clé. Une vérification gratuite est
  annoncée. La faire avant de payer.

## 5. Les prévisions publiques

### Ce qui existe

Le même dépôt `fpl_optimized` garde les prévisions de points et de minutes de **Solio Analytics**.

| Saison | État dans le dépôt | Utilisé ici |
|---|---|---|
| 2020-21 | en clair, mais c'est « Massive Data » | non, source à éviter |
| 2021-22 à 2024-25 | **chiffrées** | non, je ne contourne rien |
| 2025-26 | en clair, 37 journées versées 16 h avant la deadline, âge médian 1,1 jour | oui |
| 2026-27 | en clair, 16 journées, âge médian 0,8 jour | oui |

Pas trouvé d'autre archive datée couvrant 2020-26. Plusieurs petits projets GitHub publient des prévisions
depuis 2026 ; je ne les ai pas évalués.

### Le résultat

| Mesure | Journée en cours | Cinq journées |
|---|---|---|
| Points Solio ajoutés au modèle | −0,13 % (−0,59 ; +0,33) | **+0,83 % (+0,47 ; +1,19)** |
| dont 2025-26 | −0,66 % | +0,65 % |
| dont 2026-27 | +1,21 % | +1,32 % |

- **Seul, Solio choisit moins bien que nous** : ses 21 préférés font −0,23 point par joueur
  (−0,41 ; −0,05). Il bat la foule de +0,35 (+0,12 ; +0,58).
- **Mélangé, il aide sur les semaines suivantes**, là où le diagnostic plaçait la valeur : au moment d'acheter.
- La contribution défensive est déjà comptée dans la base. Ce gain n'est donc pas celui de l'essai en cours sur ce sujet.
- **Fragile** : une saison et demie. La règle « 4 saisons sur 6 » ne peut pas s'appliquer. L'intervalle ne tient
  pas compte du chevauchement des fenêtres de cinq journées : il est un peu trop étroit.

### Conditions d'usage : le vrai obstacle

- Le code du dépôt est sous licence libre (EPL 2.0). Rien ne dit que les prévisions le sont.
- Les conditions de Solio limitent l'usage au personnel et non commercial. Elles **interdisent les robots
  et les travaux dérivés** sans accord écrit.
- Leur adresse publique pour agents répond d'ici, sans compte, et autorise la lecture automatique. Mais elle ne
  donne que des listes de meilleurs joueurs, pas toute la ligue.
- Pour les mails, il faut donc écrire à Solio. Le message est à envoyer par l'utilisateur.

## 6. Effort pour brancher

| Source | Effort | Remarque |
|---|---|---|
| Bons managers | petit, collecte déjà écrite | inutile vu le résultat |
| Compositions | grand | rien à juger |
| Cotes par joueur | moyen à grand | relier les noms aux joueurs FPL, retirer la marge, convertir en points |
| Solio | petit | mêmes numéros de joueurs que le FPL ; données déjà extraites |

## 7. Ce qui demande une décision

1. **Solio** : écrire pour demander l'autorisation ? Sans elle, ne rien mettre en service.
2. **The Odds API** : 59 $ une fois ? Mon avis : attendre la réponse de Solio.
3. **Règle de jugement** : accepter une source jugée sur une saison et demie, ou collecter jusqu'en mai 2027 d'abord ?
   Je conseille de collecter dès maintenant, sans rien changer aux mails.

## 8. Limites et incidents

- Les mesures sont hors jeu. « 21 préférés » et erreur annoncent les points sans les prouver.
- L'apport est mesuré par une formule simple, linéaire. Un modèle plus riche pourrait trouver un peu plus.
- Modèle comparé : la référence gelée `service_reel.py`, avec les absences annoncées. Pour 2026-27, je l'ai
  appliquée au calendrier actuel, pas à celui affiché à chaque date.
- L'échantillon « tout-venant » du même dépôt retrouve bien la foule officielle (corrélation 0,97 à 0,99) : les
  numéros de joueurs sont bons.
- **Saisons cachées** : un résultat de recherche web a affiché, sans que je le demande, les rangs de quelques
  managers en 2016-20. Aucun point de joueur. Rien n'a été gardé ni utilisé. La liste LiveFPL s'appuie aussi sur ces saisons
  pour choisir ses 1000 comptes ; mon tri des 200, non.
- **RotoWire** : j'ai ouvert quelques pages par script avant de lire ses conditions, qui l'interdisent. J'ai
  arrêté ensuite ; aucune donnée gardée.
- **Vie privée** : les fichiers gardés ne contiennent que des comptes par joueur et par journée. Les copies
  brutes, qui contenaient des noms, ont été effacées.

## 9. Refaire

```bash
python3 -m recherche.collecte_sources elite          # environ une heure, 2026-27
python3 -m recherche.collecte_sources archives       # environ dix minutes
python3 -m recherche.collecte_sources projections
python3 -m recherche.collecte_sources mesurer        # deux minutes, demande recherche.diagnostic prep
```

`archives` clone un dépôt public qui contient des noms de managers. Effacer le dossier
`data/recherche/sources/clone-optimized` après usage. Résultats dans `data/recherche/sources/`.
