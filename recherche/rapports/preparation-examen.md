# Préparation de l'examen final

L'examen n'a pas été passé. Aucun point, score ou résultat de 2016-17 à 2019-20 n'a été
calculé ni affiché : seulement des colonnes, des dates et des comptes.

## À retenir

- **Le lanceur est prêt** et la répétition générale va au bout, avec le champion et avec le
  système en service. Le candidat est l'essai 39 (section 6) ; il reste à le verser dans Git.
- **Le champion doit être adapté** (section 6). Sans adaptation, son avance de 69 points par saison tombe à
  15 ou 20 points quand on lui retire ce qui manque en 2016-20, et le bas de l'intervalle passe
  sous zéro. Adapté, il en garde environ 35, et j'estime sa chance de réussir à une sur trois.
- Une partie de cette perte est un défaut réparable : le champion remplace un chiffre absent par la
  moyenne, ce qui rabaisse les bons joueurs. Le correctif essayé rend 24 points par saison (+11 ; +36)
  dans la situation de 2016-18, 10 points (−3 ; +22) dans celle de 2018-20.
- **Un vrai plantage a été évité** : la nouvelle « Expected back 29 Feb » de 2020 arrêtait la règle
  des mails, donc les deux systèmes, en 2019-20.
- Les cotes d'avant-match existent pour les 1 520 matchs.

## 1. Le lanceur

```bash
python3 -m recherche.examen --candidat X.py --repetition        # répétition, sans limite
python3 -m recherche.examen --candidat X.py                     # vérifie, ne joue rien, donne la phrase
python3 -m recherche.examen --candidat X.py --passer-l-examen "PHRASE"      # le vrai, une fois
```

| Fichier | Rôle |
|---|---|
| `recherche/examen.py` | les contrôles, le déroulé, le verdict |
| `recherche/salle_examen.py` | un processus par saison ; reprend `bac.lancer` et le guichet, inchangés |
| `recherche/donnees_examen.py` | cotes et blessés datés des quatre saisons, avec empreintes |
| `recherche/robustesse.py` | l'épreuve de la section 3 |
| `tests/test_examen.py` | 27 tests ; ceux qui demandent les données sont sautés si elles manquent |

**Ce qui se passe, dans l'ordre**

1. Contrôles. Un seul « non » et rien n'est joué : jamais passé, candidat égal à l'octet près au
   fichier du dernier commit, candidat au journal, code et règle versés, juge gelé, données conformes
   à leurs empreintes, pas de colonne xP.
2. Douze parties par saison pour le candidat et pour le système en service. L'écran ne montre que
   « joué en N s ».
3. Test anti-fuite du candidat : une coupure par saison, comme chez le juge.
4. Seulement alors, les points sont comptés, tous ensemble.
5. Le résultat est écrit dans `recherche/examen_resultat.json`, **puis** affiché.

**Les sécurités**

- Pas par accident : il faut une phrase exacte qui contient l'empreinte du candidat. Une option
  abrégée, une autre phrase ou un fichier modifié sont refusés.
- Pas deux fois : refus si le résultat existe, si `recherche/examen_tentatives.jsonl` dit « fini », ou si
  un résultat apparaît n'importe où dans l'historique Git. Effacer le fichier ne suffit donc pas.
- Les saisons cachées ne se chargent qu'à une ligne du dépôt, et seulement pendant une tentative
  ouverte avec le bon candidat. Un test vérifie qu'il n'y en a pas d'autre.
- Un plantage affiche le type d'erreur et les lignes de code, avec tous les chiffres des messages
  masqués. La tentative est notée. Pour relancer, il faut dire ce qui a été corrigé
  (`--apres-plantage "…"`) et le noter aussi dans la règle.
- L'entraînement ne peut toucher que 2020-21 à 2025-26 : le guichet refuse le reste.
- L'examen prend la file d'attente du juge : aucun essai jugé ne calcule en même temps.

**Durée prévue : 10 à 15 minutes** avec 4 cœurs libres, environ 30 minutes avec un seul (estimé à
partir de la répétition : 130 à 160 s par saison du candidat, 75 à 160 s pour le système en service selon
la charge). Mémoire : 1,5 Go par processus. **À lancer machine calme** : le calcul de l'équipe est coupé
au bout de 20 secondes par journée, donc une machine surchargée peut changer une décision.

## 2. La répétition générale

Le même code que l'examen, sur 2020-21 et 2021-22, modèles appris sans ces deux saisons.

| | Joue le rôle de | Retiré |
|---|---|---|
| 2020-21 | 2016-17 et 2017-18 | xP, tireurs, tout relevé de blessés, calendrier d'époque |
| 2021-22 | 2018-19 et 2019-20 | xP, tireurs ; blessés réduits aux relevés de l'archive, un par semaine environ |

Ces deux saisons n'ont ni xG ni titularisations au départ, comme les saisons cachées. Leurs fichiers
ont exactement les colonnes utiles des quatre saisons cachées (vérifié par un test).

| Candidat | Au bout ? | Points par saison | Service | Écart par journée | Durée, un cœur |
|---|---|---|---|---|---|
| champion (essai 28) | oui, anti-fuite réussi | 2365 | 2343 | +0,59 (−1,36 ; +2,49), 1 saison sur 2 | 11 à 13 min |
| système en service | oui, anti-fuite réussi | 2343 | 2343 | 0 (0 ; 0) : contre lui-même, c'est attendu | 7 min |

La répétition du champion, refaite après les dernières corrections du lanceur, donne exactement les
mêmes points. Deux saisons ne prouvent rien sur la valeur du champion ; la section 3 le fait mieux.

Autre contrôle : le modèle que les mails utilisent aujourd'hui (`simulateur/modele-fige.npz`) et le système de référence
de l'examen donnent les mêmes prévisions, à un millionième de point près, sur six journées de 2025-26.

## 3. L'épreuve de robustesse

Champion contre système en service, privés des mêmes données. Six saisons, 12 parties, la
saison jouée toujours hors de l'apprentissage. Les cinq autres gardent toutes leurs données, comme à
l'examen. Points, intervalle à 90 % entre parenthèses.

| Ce que voient les deux systèmes | Champion | Service | Par saison | Par journée | Saisons |
|---|---|---|---|---|---|
| (a) tout | 2416 | 2347 | **+69** (+32 ; +107) | +1,82 (+0,86 ; +2,84) | 4/6 |
| (b) ni xG, xA, titularisations, tireurs, ni blessés (2016-18) | 2365 | 2350 | **+15** (−20 ; +50) | +0,39 (−0,53 ; +1,32) | 3/6 |
| (c) comme (b), sans cotes | 2354 | 2350 | **+4** (−30 ; +39) | +0,10 (−0,80 ; +1,03) | 2/6 |
| (d) comme (b), avec les relevés hebdomadaires (2018-20) | 2367 | 2346 | **+21** (−14 ; +57) | +0,55 (−0,36 ; +1,50) | 3/6 |

La ligne (d) n'était pas demandée ; c'est la situation de deux des quatre saisons de l'examen.

| Écart par saison | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 |
|---|---|---|---|---|---|---|
| (a) | +76 | +19 | −60 | +131 | +249 | −1 |
| (b) | +10 | −73 | −23 | +76 | +163 | −64 |
| (c) | −3 | −66 | −36 | +48 | +130 | −50 |
| (d) | +20 | −28 | −3 | +81 | +127 | −71 |

- Le champion perd 51 points par saison (−70 ; −32) de (a) à (b). Le système en service n'en perd
  aucun : +3 (−16 ; +22). Il ne se sert presque pas de ces données.
- Les cotes valent environ 11 points (−3 ; +24) au champion quand le reste manque : non prouvé.
- Le bas de l'intervalle de (b), (c) et (d) est sous zéro sur six saisons. L'examen n'en a que
  quatre : l'intervalle y sera plus large.

### Ce qui se passe dans le champion

Rien ne plante. Aucun zéro n'est lu comme un vrai chiffre : le xG absent reste vide. Un joueur
sans annonce n'est pas pris pour un absent. J'ai regardé les prévisions de 2021-22 et 2024-25, avec les
mêmes modèles et des données retirées une à une :

1. **L'absence devient la moyenne.** Les réseaux et la régression, qui pèsent le plus, remplacent
   chaque case vide par la moyenne de la colonne. Un bon attaquant sans xG reçoit donc celui d'un joueur
   quelconque. En 2024-25, les attaquants à 8,0 M ou plus sont prévus à 4,93 points avec tout, 4,49 en (b) ;
   ils en ont fait 4,87. En 2021-22 : 4,34, puis 4,07, pour 4,51 réels.
2. **Les blessés ne sont plus vus.** Un joueur annoncé à 0 % était prévu à 0,02 point ; sans relevé, 1,2 à
   1,3. C'est normal, et irréparable en 2016-18. Avec les relevés hebdomadaires : 0,24 à 0,27.
3. **« Personne n'est classé » est lu comme « personne ne tire les penalties ».** Quand les relevés existent sans
   l'ordre des tireurs, en 2018-20, la colonne `penalty` vaut 9 pour tout le monde. Seul vrai cas de valeur
   inventée. Remplacer 9 par un vide change peu de chose aux prévisions.

### Le correctif essayé

Apprendre comme on va jouer : quand la saison jouée n'a pas ces données, les cacher aussi pendant
l'apprentissage. Quelques lignes dans `exemples` et `variables`. Trois variantes, dans
`data/recherche/examen/variantes/` (hors dépôt). **Ni jugées, ni au journal.**

| Variante | Situation | Contre le champion, par saison | Contre le service, par saison |
|---|---|---|---|
| A. apprend sans blessés | (b) | +3 (−10 ; +17) | +18 (−18 ; +54), 3/6 |
| B. apprend sans blessés ni xG | (b) | **+24 (+11 ; +36)**, 5/6 | **+39 (+4 ; +72)**, 4/6 |
| C. apprend sans xG ni tireurs, garde les relevés | (d) | +10 (−3 ; +22) | +31 (−6 ; +67), 4/6 |

Trois variantes regardées sur les mêmes saisons : B est la meilleure des trois, il faut s'attendre à un peu
moins. Le principe est simple et ne règle aucun nombre, ce qui limite le risque.

*(Suite et décision : section 6. Le candidat retenu est le champion avec les variantes B et C réunies.)*

**Ma recommandation : ne pas passer l'examen avec l'essai 28 tel quel.** Faire un essai officiel qui garde le
champion à l'identique quand les données existent, et apprend sans elles (B ou C) quand elles manquent. Il aura
les mêmes points que le champion chez le juge, donc le verdict « rejeté, mêmes points » : décider d'avance, par
écrit, que c'est lui le candidat. Même corrigé, le succès n'est pas acquis.

Refaire (une heure environ, un cœur) : `python3 -m recherche.robustesse --candidat recherche/champion.py`. Une
commande coupée reprend où elle en était.

## 4. Les cotes de 2016-17 à 2019-20

Source : football-data.co.uk, fichiers `E0.csv`, retéléchargés et identiques à ceux déjà présents.
Même calcul que pour 2020-26 ; refait sur 2020-21, il redonne exactement les cotes déjà collectées.

| Saison | Matchs reliés | Avec cote | Connue 16 h avant | Connue à la deadline |
|---|---|---|---|---|
| 2016-17 | 380 | 380 | 67,9 % | 91,3 % |
| 2017-18 | 380 | 380 | 65,0 % | 88,7 % |
| 2018-19 | 380 | 380 | 60,8 % | 90,0 % |
| 2019-20 | 380 | 380 | 57,1 % | 85,0 % |

- En 2020-26, la couverture à 16 h allait de 38 à 65 % : les saisons cachées ne sont pas moins bien loties.
- Jusqu'en 2018-19, la moyenne du marché s'appelle « Betbrain average » (`BbAv…`), puis `Avg…`. Le site les dit
  toutes deux d'avant clôture. Les cotes de clôture ne sont ni lues ni gardées.
- Les fichiers produits ne contiennent aucun score. `buts_dom` et `buts_ext` sont les buts **attendus** par le marché.

### Les blessés datés

Ils n'avaient pas été collectés, seulement repérés. Je les ai pris dans l'historique Git de l'archive : statut,
chance et nouvelles, sans les colonnes de points.

| | 2018-19 | 2019-20 |
|---|---|---|
| Relevés utiles | 40 | 53 |
| Âge médian à la deadline, avance de 16 h comprise | 4,2 jours | 4,3 jours |
| Âge maximal | 35,6 jours (J1) | 36,6 jours (J31, après l'arrêt) |
| Journées dont le relevé précède la deadline d'avant | 11, 12, 15, 19, 20, 36 | 15, 16, 20, 31, 34, 35, 37 |

Aucune nouvelle n'est plus récente que son relevé, et chaque joueur a le bon numéro. L'ordre des tireurs
n'existe pas.

## 5. Ce que la règle ne tranche pas

**Décidé par l'orchestrateur le 26/12/2026** : tous les choix par défaut sont acceptés. Les deux premières lignes
sont réglées en section 6 : le candidat apprend de 2025-26, et c'est le champion final greffé.

| Question | Ce que fait le lanceur | Ma recommandation |
|---|---|---|
| **Apprendre de 2025-26 ?** La règle le permet « si un essai du journal a montré que cela rapporte ». Aucun essai ne l'a isolé ; les essais 12 et 28, gardés, s'en servent. | laisse faire le candidat | décider avant : juger une fois le candidat sans 2025-26, ou écrire que les essais gardés suffisent |
| **Quel candidat ?** | tout fichier du journal ; signale si ce n'est pas le champion | le correctif de la section 3 |
| Relevé de blessés trop vieux (13 journées) | le garde, comme le code des mails | garder : en 2021-26, un « 0 % » périmé donne encore 94 % d'absents |
| Le seul relevé de 2017-18 (J20) | ne s'en sert pas : la règle nomme 2018-19 et 2019-20 | ne pas s'en servir |
| Heure de la deadline (une heure avant le match à l'époque, 90 minutes aujourd'hui) | 90 minutes, plus prudent | garder |
| Journées doubles visibles dès août | oui : « déroulé du simulateur inchangé » | garder, et dire que cela aide surtout le système en service |
| Test anti-fuite pendant l'examen | oui ; une fuite arrête tout sans score | garder |
| Égalité de points sur une saison | n'est pas une saison gagnée, comme chez le juge | garder |

## 6. Adapter le candidat aux données absentes

### Annoncé avant de jouer (26/12/2026, 23 h 45 UTC)

- **Essai « xG estimés »** (chez le juge, avec calendrier caché) : le champion, où xG, xA et titularisations sont
  estimés là où FPL ne les donnait pas (2020-21, 2021-22, 2022-23 J1 à J16), à l'entraînement et en jeu.
  Hypothèse : de meilleurs exemples et des vedettes mieux reconnues en 2020-23.
- **Essai « sans 2025-26 »** : le champion n'apprend pas de 2025-26. Le candidat final n'en apprend que si cet
  essai fait moins de points que le champion **en normal et en caché**.
- **Adaptation**, quatre versions, de la plus simple à la moins simple : rien ; cacher (apprendre comme on va jouer) ;
  estimer ; les deux. Choix : la plus simple parmi celles dont la moyenne des situations (b) et (d) est à moins de
  5 points par saison de la meilleure. Aucune version ajoutée après avoir vu le tableau.

### Les deux essais officiels

Contre le champion (essai 28), par journée :

| Essai | Points par saison | Normal | Calendrier caché | Verdict |
|---|---|---|---|---|
| 36, xG, xA et titularisations estimés | 2402 | −0,37 (−0,73 ; +0,01), 2/6 | −0,16 (−0,61 ; +0,29), 2/6 | rejeté |
| 37, sans 2025-26 à l'entraînement | 2404 | −0,32 (−0,74 ; +0,09), 1/6 | −0,40 (−0,78 ; −0,07), 1/6 | rejeté |

- **Le candidat continue d'apprendre de 2025-26** : l'essai 37 fait moins de points dans les deux calendriers.
  La condition écrite dans la règle d'examen est donc remplie.
- **Estimer ne rapporte rien au champion**, alors que l'estimation elle-même est bonne. `threat`, `creativity` et
  `influence` existent dans les quatre saisons cachées, sans une case vide. Par match, sur une saison jamais vue,
  elle explique 48 à 68 % des variations du xG et 34 à 53 % de celles du xA, avec les mêmes coefficients chaque année.
  La titularisation (45 minutes environ) est juste 97 fois sur 100. Explication probable, non vérifiée :
  le modèle lisait déjà `threat` et `creativity`, l'estimation ne lui apprend rien de neuf.

### Le choix de l'adaptation

Points par saison, saison jouée privée de ses données, six saisons. Service : 2350 en (b), 2346 en (d).

| Version | (b), comme 2016-18 | (d), comme 2018-20 | Moyenne | Contre le service (b) | Contre le service (d) |
|---|---|---|---|---|---|
| rien (champion) | 2365 | 2367 | 2366 | +15 (−20 ; +50), 3/6 | +21 (−14 ; +57), 3/6 |
| **cacher** | **2389** | **2377** | **2383** | +39 (+4 ; +72), 4/6 | +31 (−6 ; +67), 4/6 |
| estimer | 2372 | 2368 | 2370 | +22 (−15 ; +58), 3/6 | +22 (−15 ; +60), 4/6 |
| les deux | 2381 | 2373 | 2377 | +31 (−4 ; +66), 3/6 | +27 (−11 ; +65), 3/6 |

**Choisie, selon la règle : « cacher ».** C'est la meilleure, et « rien », la seule plus simple, est à 17 points.
Réserve : « cacher » réunit les variantes B et C, dont je connaissais déjà les scores quand la règle a été posée.
Les écarts entre versions sont petits devant le hasard.

### La greffe

`python3 recherche/greffe_absences.py SOURCE SORTIE` : quatorze petits remplacements, aucun nombre à régler.
Elle ne s'active que pour une saison antérieure à 2020-21. Alors, pendant l'apprentissage, xG, xA,
titularisations et tireurs sont cachés partout ; les blessés aussi, si la saison jouée n'a aucun relevé.

- **2020-21 et 2021-22 : la greffe ne fait rien.** Le xG y manque déjà, mais ces saisons ont des blessés datés et des
  tireurs, et le champion a été choisi tel quel sur elles. Y activer la greffe changerait le champion jugé.
- Si le futur champion a changé de forme, la greffe dit quel morceau manque et n'écrit rien.
- **Identique au champion quand les données existent** : sur les six saisons, 12 parties, le champion greffé prend
  exactement les décisions enregistrées par le juge pour l'essai 28. Un test plus court le revérifie.
- **Répétition générale avec la greffe forcée active** : au bout, anti-fuite réussi, 2388 points contre 2343, +1,19 par
  journée (−0,87 ; +3,09), 1 saison sur 2.
- La ligne « cacher » du tableau est celle du fichier livré : rejoué sur les six saisons dans les deux situations, il
  prend exactement les mêmes décisions que B et C. Les versions « estimer » viennent de `recherche/greffe_xg_estime.py`.

**Pour l'examen** : greffer le champion final, le faire passer chez le juge (il doit faire exactement les points du
champion, donc « rejeté, mêmes points »), puis le verser. Le lanceur exige que le candidat soit au journal.

### Le candidat de l'examen (27/12/2026)

`recherche/essais/039-candidat-de-l-examen-champion-28-adapte-aux-donnee.py`, empreinte `a4dc6ac9…` : l'essai 28
greffé par `greffe_absences.py`, rien d'autre.

**Chez le juge, essai 39 : identique à l'essai 28.** Mêmes points et mêmes décisions, partie par partie, dans les deux
calendriers : 2416 en normal, 2387 en caché. Verdict « rejeté, mêmes points que le champion », comme annoncé.
Test anti-fuite réussi.

**Sur les parties neuves** (12 à 35, jouées une seule fois, contre le système en service réel, points par saison) :

| Calendrier normal | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Moyenne |
|---|---|---|---|---|---|---|---|
| candidat | 2441 | 2402 | 2357 | 2496 | 2467 | 2271 | **2406** |
| écart avec le service | +94 | −39 | −30 | +68 | +212 | −19 | **+48** |

| Calendrier caché | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Moyenne |
|---|---|---|---|---|---|---|---|
| candidat | 2361 | 2418 | 2335 | 2456 | 2524 | 2255 | **2392** |
| écart avec le service | +126 | −5 | +26 | +94 | +198 | −1 | **+73** |

- Normal : +1,26 par journée (+0,31 ; +2,25), 3 saisons sur 6. Caché : +1,93 (+0,97 ; +2,92), 4 saisons sur 6.
- **La condition posée avant l'examen est remplie** : l'avance moyenne en calendrier caché est positive.
- En normal, l'avance passe de 69 points sur les parties du juge à 48 sur les neuves : une partie venait bien de la
  chance. En caché, elle tient : 80 avant, 73 maintenant.
- Les saisons, elles, ne sont pas neuves : le candidat a été choisi sur elles. 2024-25 pèse lourd ; sans elle, l'avance
  moyenne est de +15 en normal et de +48 en caché.
- Dans ces parties, les données existent : la greffe dort. Elles ne disent rien de l'examen lui-même, dont la chance de
  réussite reste estimée à une sur trois.

### Quelle chance de réussir ?

Simulation (`recherche/chance_examen.py`) : quatre saisons tirées des mesures, deux en (b) et deux en (d), règle
entière. L'avantage moyen est lui-même incertain et retiré à chaque tirage.

| Part de l'avantage mesuré qui est vraie | Réussi | Plus de points | 3 saisons sur 4 | Bas de l'intervalle > 0 |
|---|---|---|---|---|
| 100 % (+35 par saison) | **42 %** | 77 % | 60 % | 45 % |
| 75 % | 35 % | 71 % | 55 % | 38 % |
| 50 % | 28 % | 64 % | 47 % | 30 % |
| candidat sans aucun avantage | 13 % | 51 % | 32 % | 14 % |

**Mon estimation : environ une chance sur trois.** Le candidat a été choisi sur ces mêmes saisons, donc une
partie de son avance est de la chance. La condition la plus dure est l'intervalle. Selon la saison, l'écart du
champion greffé va de −62 à +153 points : quatre saisons ne suffisent pas à trancher.

**Ce que l'examen peut voir** : si les prévisions de base, la force des clubs par les cotes et le plan de transferts
battent le système en service sur des saisons jamais touchées. Un grand avantage passerait : à 70 points par saison,
70 % de réussite ; à 100, environ 90 %.

**Ce qu'il ne peut pas voir** : la moitié du gain mesuré (+35 au lieu de +69), qui vient des blessés frais, des tireurs et du
xG, absents en 2016-20 mais présents dans les vrais mails ; la contribution défensive, née en 2025-26 ; les vrais calendriers
d'époque. **Un échec ne prouverait donc pas que le champion est inutile aujourd'hui**, et une réussite peut encore venir
de la chance. La règle ne change pas : en cas d'échec, rien n'est branché.

## 7. Incidents et limites

- **« Expected back 29 Feb »** : `fpl_advisor/systeme.py` essaie aussi l'année d'avant et d'après, où cette date
  n'existe pas, et s'arrête. Contourné dans la salle d'examen seulement, avec le même résultat ailleurs. Le bogue reste
  dans les mails et peut revenir en février 2028 : à corriger par qui a le droit d'y toucher.
- **Trou dans mon propre test anti-fuite**, trouvé par un test : la vraie saison restait en mémoire à côté de la
  fausse. Corrigé ; la répétition a été refaite après.
- Dossier `data/` non versé : sur une autre machine, lancer d'abord `python3 -m recherche.saisons_cachees`, puis
  `python3 -m recherche.donnees_examen` (qui clone 30 Mo de GitHub). Les empreintes disent si quelque chose a changé.
- Le mode examen n'a été exercé qu'avec une fausse épreuve. Les données cachées de chaque journée (cotes, blessés, deadlines)
  ont été lues une par une sans erreur, mais aucun système n'a joué ces saisons : un plantage reste possible. La règle
  permet alors de corriger et de relancer.
- **File du juge bloquée 16 minutes** (27/12, de 1 h 43 à 1 h 59 UTC) par un script de lancement à moi, mal écrit, qui la gardait
  sans rien calculer. Arrêté ; aucun essai n'attendait. Le lanceur de l'examen n'a pas ce défaut.
- **Redémarrage de la machine** (27/12) : rien de perdu. Juge, archives, saisons cachées, cotes et blessés datés sont conformes à
  leurs empreintes, et les parties du champion et du système en service, gardées par le juge, sont toujours valables.
