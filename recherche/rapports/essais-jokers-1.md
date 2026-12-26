# Jokers, première vague : sept essais

Écrit le 26/12/2026. 12 parties par saison, six saisons, contre le système en service réel, resté
champion toute la vague. « Caché » : les journées doubles n'apparaissent qu'à leur annonce, comme
dans les mails. Un écart « prouvé » a son intervalle à 90 % au-dessus de zéro.

## En bref

- **Sept essais, aucun gardé.** Tous gagnent en calendrier normal, aucun assez pour le juge.
- **En calendrier caché, choisir les dates par le gain prévu rapporte +31 à +53 points par saison.**
  Quatre essais sur cinq de cette sorte (2, 3, 5, 7, mais pas 8) ont leur intervalle au-dessus de zéro.
  Ils se ressemblent : ce ne sont pas des preuves indépendantes.
- **Version à mettre dans l'essai de réunion : l'essai 2.** Mon attente honnête est +25 à +40 en
  caché et +15 à +25 en normal. Son +53 est le meilleur de la série, donc sans doute un peu chanceux.
- **Je m'arrête à sept essais.** Le paysage est plat : les autres variantes de dates donneraient le
  même gain, et plus de chances de gagnant par hasard.

## Tous les essais

| N° | Essai | Normal : par saison | Normal : par journée | Saisons | Caché : par saison | Caché : par journée | Saisons | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1 | Effectif préparé pour les jokers prévus | +22 | +0,59 (−0,03 ; +1,22) | 4/6 | +25 | +0,67 (+0,21 ; +1,15) | 5/6 | rejeté |
| 2 | Dates des jokers par valeur prévue | +27 | +0,71 (−0,28 ; +1,70) | 3/6 | +53 | +1,41 (+0,64 ; +2,22) | 5/6 | rejeté |
| 3 | Jokers joués comme des options | +11 | +0,30 (−0,70 ; +1,32) | 2/6 | +34 | +0,89 (+0,07 ; +1,74) | 5/6 | rejeté |
| 5 | Options, wildcard vu sur huit semaines | +14 | +0,38 (−0,58 ; +1,39) | 2/6 | +38 | +1,01 (+0,13 ; +1,94) | 5/6 | rejeté |
| 6 | Free hit au plus grand écart | +10 | +0,26 (−0,33 ; +0,88) | 4/6 | +18 | +0,48 (−0,09 ; +1,08) | 3/6 | rejeté |
| 7 | Options, free hit compté à sa vraie valeur | +21 | +0,56 (−0,36 ; +1,54) | 3/6 | +38 | +1,01 (+0,13 ; +1,93) | 4/6 | rejeté |
| 8 | Options, un onze par semaine à venir | +27 | +0,71 (−0,24 ; +1,67) | 4/6 | +31 | +0,81 (−0,17 ; +1,84) | 5/6 | rejeté |

L'essai 4 du journal vient de la famille prévisions. L'essai 6 part de l'essai 1 ; les essais 3, 5, 7
et 8 s'empilent sur l'essai 2 (3 → 5 → 7 → 8). Ils ne sont donc pas « un seul changement »
contre le champion : ils le sont contre l'essai précédent.

## Ce qui marche, et pourquoi

1. **Préparer l'effectif** (essai 1). Wildcard et transferts savent quels jokers viennent dans les cinq
   semaines. Le banc renforcé passe de 12 à 15 points dans la 1re moitié et de 15 à 20 dans la 2de
   (points réels, calendrier normal).
2. **Dater par le gain prévu** (essai 2). Pour chaque journée restante : prévision du meilleur
   capitaine, banc d'une équipe idéale, écart entre l'équipe idéale et la nôtre. Les quatre jokers
   sont ensuite placés ensemble. En caché, le système actuel gâchait le banc renforcé et le triple
   capitaine sur de petites doubles (J20 à J26).
3. **Ces valeurs se prévoient bien, à calendrier connu.** Corrélation entre la valeur vue neuf semaines
   avant et le jour même : 0,92 pour le capitaine, 0,95 pour le banc idéal, 0,61 pour l'écart de free hit.
   L'incertitude vient surtout des doubles pas encore annoncées.

## Ce qui ne marche pas

| Idée | Mesure | Conclusion |
|---|---|---|
| Joker = option, avec doubles probables tirées des autres saisons (essai 3) | −16 contre l'essai 2 en normal, −20 en caché, non prouvé | N'apporte rien de visible |
| Équipe libre vue sur huit semaines (essai 5) | Points prévus : 0 en normal, +5 en caché | Nul |
| Free hit au plus grand écart (essai 6) | −12 contre l'essai 1 en normal, −7 en caché, non prouvé | Le free hit est surestimé en journée double |
| Un onze par semaine à venir (essai 8) | Contre l'essai 7 : +5 en normal, −8 en caché. Points prévus : +3 et −4 | Nul |
| Date du premier wildcard | Imposé en J3, 4, 6, 8, 10, 13, 16 ou 18 : 1329 à 1344 points prévus jusqu'à J24 | La date ne compte presque pas |
| Compter les matchs reportés sans date | Points prévus : 0 en caché | Chaque match a 5 à 8 % de chances par semaine de tomber dans l'horizon : trop peu |
| Première équipe plus proche de la foule | N'améliore pas l'erreur de prévision de J1, ni de J3 à J12 ; J2 : 4 saisons sur 6 | Pas d'essai lancé |
| Doubles mal prévues par le modèle | Réel / prévu : 1,07 en double, 1,11 en simple | Pas de correction utile |

**Free hit : prévu contre réel**, par semaine, sur les parties du champion :

| Semaine | Nombre | Gain prévu | Gain réel (± erreur type) |
|---|---|---|---|
| Normale | 148 | 3,7 | 3,8 (± 0,9) |
| 1 ou 2 clubs doublés | 21 | 8,5 | 9,7 (± 2,5) |
| 3 clubs doublés ou plus | 22 | 12,6 | 7,2 (± 2,1) |
| 4 clubs absents ou plus, sans double | 19 | 8,0 | 12,0 (± 2,5) |

Une blanche laisse des trous sûrs dans notre équipe ; une double gonfle les erreurs de prévision.
L'essai 7 corrige cela : +7 contre l'essai 5 en normal, 0 en caché. Rien de prouvé.

**Le pari « refaire toute la stratégie des jokers » (+50 à +80) me paraît fermé.** J'ai imposé 33 plans
au hasard par saison pour J20 à J38, en calendrier normal. En points prévus, le meilleur va de
−5 à +25 points contre le plan actuel selon la saison, et ce maximum est gonflé par la chance. Un plan au
hasard fait en moyenne 13 points de moins que le plan actuel, dont 42 en 2025-26.

## La version à réunir : l'essai 2

Fichier : `recherche/essais/002-dates-des-jokers-par-valeur-prevue.py`.

**Pourquoi lui.** Il fait au moins aussi bien que les autres dans les deux calendriers. L'écart avec
l'essai 7, le plus élaboré, n'est pas prouvé : +6 en normal, +15 en caché. À égalité, je prends le plus simple :
80 lignes de moins et aucun scénario de doubles à deviner.

**Greffe automatique**, qui s'arrête sans rien écrire si un morceau manque :

    python3 recherche/greffe_jokers.py recherche/essais/004-….py data/recherche/reunion.py

Vérifié : sur le champion de départ, elle redonne l'essai 2 à l'octet près. Sur l'essai 4, une partie entière
passe (2024-25, calendrier caché, décisions légales). Je n'ai ni noté cette réunion ni passé son test anti-fuite.

**À la main**, copier depuis l'essai 2 :

| Où | Quoi |
|---|---|
| Import | `linear_sum_assignment` |
| Avant `Previsions` | `equipe_ideale` |
| Dans `Previsions` | `__call__`, `longues`, `ideales`, et `self.reves = {}` dans `__init__` |
| Dans `_calculer` (ou `variables`) | variable « horizon » bloquée à `HORIZON - 1` |
| Avant `meilleur_onze` | `FONTE`, `ECART_MOYEN`, `VRAI_ECART`, `PART_WILDCARD`, `FIXE_WILDCARD`, `PREPARE`, `plan_par_valeur` |
| Dans `Politique` | `planifier`, et les lignes `plan`, `joker`, `self.a_venir` de `decider` |
| Dans `choisir` | `futur`, `joues`, `e1`, `semaine`, `e_bb`, `e_3c`, et leur place dans `c[S]`, `c[Y]`, `c[D]` |

**Si le worker transferts change `choisir`**, garder trois règles : une semaine de free hit ou
d'après-wildcard vaut zéro pour l'effectif actuel ; le banc compte plein la semaine du banc renforcé ;
le capitaine compte une fois de plus la semaine du triple capitaine.

## À savoir avant de s'en servir

- **Un défaut connu de l'essai 2** : il donne une valeur au wildcard après J38. Corrigé dans les essais
  5, 7 et 8. Dans les essais à scénarios, la correction ne change pas les points prévus. Je ne l'ai pas
  corrigé dans l'essai 2, pour ne pas désigner une version jamais jugée.
- **Des nombres réglés sur les six saisons.** `VRAI_ECART` = 0,7 vient des points réels du free hit, saison jouée
  comprise. Les autres (`FONTE`, `PART_WILDCARD`…) viennent de prévisions, jamais de points. Un seul nombre arrondi : l'effet
  est sans doute petit, mais il n'est pas nul. L'examen sur 2016-20 n'a pas ce défaut.
- **« Points prévus »** : somme de ce que le modèle attend, semaine par semaine, sur 2 parties par saison, hors juge.
  C'est moins bruité que les points réels, mais cela flatte ce que le modèle aime. J'ai comparé ainsi huit
  versions au champion, et toutes font mieux que lui : +19 à +31 en normal, +11 à +35 en caché.
- **Temps de calcul** : 173 à 192 s de jeu pour l'essai 2 sur machine chargée, loin des 10 minutes.
- **Mesure ratée** : wildcard très tôt avec équipe de départ à court terme. Le script a planté, je ne l'ai
  pas relancé : le départ est passé à un autre worker.

## Les 5 suivants

1. **Réunir l'essai 2 et l'essai 4 (prévisions).** Deux sources de points différentes. C'est le seul de cette
   liste que je lancerais tout de suite. À juger dans les deux calendriers.
2. **Rejouer l'essai 2 sur des parties neuves** (variations 12 à 35), en caché, avant l'examen : son +53
   est le meilleur de sept versions.
3. **Free hit réservé aux blanches et aux petites doubles**, greffé sur l'essai 2, seulement si la réunion passe.
4. **Doubles annoncées par la presse avant l'API** : les spécialistes les donnent plus tôt. Demande une archive datée ;
   il ne reste que 17 à 25 points prévus d'écart entre caché et normal.
5. **Prix d'un transfert payant la semaine d'un joker** (plus de deux payants avant un banc renforcé), avec le
   worker transferts.

## Refaire

    OMP_NUM_THREADS=1 python3 -m recherche.labo_jokers              # prévisions gardées, 4 minutes
    OMP_NUM_THREADS=1 python3 -m recherche.labo_jokers_mesures      # valeur de chaque joker chaque semaine
    OMP_NUM_THREADS=1 python3 -m recherche.labo_jokers_prevus recherche/essais/002-….py n=2

Petits scripts d'analyse dans `recherche/labo_jokers_outils/` (à lancer depuis la racine avec `PYTHONPATH=.`).
Ils lisent `data/recherche/labo-jokers/`, et `joker-1.py` à `joker-12.py` dans `data/recherche/`, non versés.
