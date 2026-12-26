# Décisions, première vague : le plan qui voit les jokers

Écrit le 26/12/2026. 12 parties par saison, six saisons. Le champion a changé au début de la vague :
tout est comparé au **champion 12** (2375 points en calendrier normal, 2356 en caché).
« Caché » : les journées doubles n'apparaissent qu'à leur annonce, comme dans les mails.

## En bref

- **Aucun essai gardé, mais un vrai quasi-gagnant : l'essai 21**, 2397 points, soit +22 par saison en normal
  et +6 en caché. L'intervalle descend à −0,12 par journée : rejeté pour cela seul.
- **Rejoué hors juge sur 12 autres parties par saison** : +30 en normal, +28 en caché. Les 24 parties
  réunies : **+26 (+3 ; +49) en normal, +17 (−5 ; +38) en caché**.
- **C'est le seul gain trouvé dans les décisions.** Tous les autres réglages sont plats ou perdent.
- Trois essais différents seulement, au lieu de huit à dix : les autres pistes ont été écartées par des mesures.
  Les jouer au juge n'aurait ajouté que des occasions de gagner par chance.

## Les essais du journal

| N° | Essai | Normal | Contre le champion, par saison | Par journée | Saisons | Caché : par saison | Par journée | Verdict |
|---|---|---|---|---|---|---|---|---|
| 14 | Plan avec transferts futurs | — | — | — | — | — | — | trop long (600 s, machine chargée) |
| 16 | Le même, calcul rapide | 2377 | +2 | +0,06 (−0,60 ; +0,73) | 2/6 | +3 | +0,09 (−0,46 ; +0,63) | rejeté |
| **21** | **Plan qui voit les jokers prévus** | **2397** | **+22** | **+0,57 (−0,12 ; +1,25)** | 4/6 | **+6** | +0,15 (−0,46 ; +0,74) | rejeté |

Contre le service réel, l'essai 21 fait +50 par saison (+1,32 par journée ; +0,43 à +2,19).

L'essai 21 change deux choses contre le champion : le plan, et sa connaissance des jokers. Contre l'essai 16, une seule.

**Ce que fait l'essai 21.** Aujourd'hui, le calcul choisit un effectif pour cinq semaines, avec un seul onze et un
seul capitaine pour toutes les semaines à venir. Le plan choisit un onze, un capitaine et des transferts pour chacune des
cinq semaines. Il sait aussi quand tombent les jokers déjà prévus : tout change au wildcard, le banc
compte plein au banc renforcé, la semaine du free hit compte zéro. Seule la semaine en cours est jouée ; on refait tout la
semaine suivante. Les semaines futures sont calculées en fractions de joueur : 0,15 seconde par décision au lieu de 0,3.

## Une mesure beaucoup moins bruitée

Le hasard des matchs cache les petits gains : 60 points d'écart-type par partie. J'ai donc compté aussi les **points
attendus** : ce que valait l'équipe selon les prévisions, à la deadline. Écart-type : 14 points.

Vérifiée sur les changements de décision dont on connaît l'effet, avec les mêmes prévisions des deux côtés :

| Changement (normal) | Points attendus | Points réels |
|---|---|---|
| Horizon 1 au lieu de 5 (labo) | −73 | −72 |
| Sans transfert payant (labo) | −30 | −44 |
| Essai 1, effectif préparé | +25 | +22 |
| Essai 2, dates des jokers | +26 | +27 |
| Essai 21, plan et jokers | +32 | +22 |

Limite : elle ne sert **pas** à comparer deux modèles de prévision, chacun se note trop bien lui-même. Elle peut aussi flatter
un peu une méthode qui suit de plus près les prévisions.

## Mesuré hors journal

Parties 100 et plus, jamais vues par le juge ; les parties 12 à 35, gardées pour l'examen, n'ont pas été touchées.
Deux parties par saison, sauf mention. Écarts en **points attendus** par saison contre le champion 12 (± une erreur-type).

| Réglage | Normal | Caché |
|---|---|---|
| Plan seul (12 parties) ; en points réels : +17 et −1 | +18 (±6) | +13 (±5) |
| **Plan + jokers prévus** (12 parties) | **+34 (±4), 6/6** | **+22 (±4), 6/6** |
| … horizon 7 | +36 | +22 |
| … horizon 7, poids lointains à 0,90 | +44 | +20 |
| … poids lointains à 0,95 ; à 0,75 | +38 ; +28 | +22 ; +14 |
| … transfert gardé au bout du plan : 2 points au lieu de 1 | +41 | +21 |
| … seuils ramenés à zéro sur les six dernières journées | +41 | +22 |
| … transferts futurs sans seuil | +31 | +14 |
| … 1,5 point de plus exigé pour un payant | +25 | +9 |
| … quatre payants permis au lieu de deux | +38 | +20 |
| … équipe de départ et wildcard vus sur huit semaines | +36 | +19 |
| … banc à 4 % ; à 12 % | +36 ; +39 | +20 ; +21 |
| … calcul presque exact, deux fois plus long | +32 | +16 |
| … dates de jokers par gain prévu, comme l'essai 18 (6 parties) | +41 | +20 |
| Plan seul, seuil 1,6 ; seuil 0,4 | +22 ; +13 | +14 ; +5 |
| Plan seul, un poids par place de banc | +19 | +8 |
| Méthode actuelle, horizon 7 ; horizon 8 à 0,90 | +1 ; −5 | −11 ; −14 |
| Méthode actuelle, seuils doublés | +2 | 0 |

Sur deux parties, l'écart « plan + jokers » était de +40 et +21 : **rien dans ce tableau ne s'en détache**.
J'ai donc gardé les réglages de départ, sans en choisir un après coup.

## Pistes écartées, et pourquoi

| Piste | Mesure | Conclusion |
|---|---|---|
| **1. Horizon de sept ou huit journées** | 0 avec le plan, négatif sans lui | Le gain s'arrête bien à cinq |
| **2. Transfert gardé, argent en banque** | Seuils et valeurs : tableau plat. 2 M offerts = +10 (diagnostic) | Rien à gagner |
| **2 bis. Attendre l'information** | Un plan qui connaîtrait déjà les prévisions des semaines suivantes gagnerait 76 points attendus : c'est le plafond | Ces changements de prévision ne s'annoncent pas (ligne 5) |
| **4. Foule de J1 à J5** | Ajoutée à nos prévisions, elle pèse 0,01 à 0,15. Avec 30 % de foule, les 20 préférés pour les quatre semaines suivantes ne marquent pas plus : 4,37 contre 4,38 en J2, 4,62 contre 4,60 en J3, 4,48 contre 4,50 en J4-J5. Mesuré avec les prévisions du service | Le modèle lit déjà la foule |
| **5. Se méfier du mieux noté** | 40 589 cas, prévisions du champion 12. Un point prévu en plus que le prix ne le laisse attendre en rapporte 1,03 (±0,05). Une prévision qui vient de monter : 0,01 (±0,03) | Aucune surestimation à corriger. Ramener vers la moyenne coûterait |
| **5 bis. Désaccord des modèles, prévision lissée** | Poids du désaccord : −0,03 à +0,08 selon l'horizon. Prévision de la semaine d'avant : utile seulement à trois ou quatre semaines, sans effet sur les 20 préférés | Rien |
| **6. Seuils de transfert** | Voir le tableau | Exiger plus d'un payant coûte 12 à 15 |
| **7. Poids du banc** | Part qui compte vraiment : 1er remplaçant 26 %, 2e 9 %, 3e 4 %, gardien 1 %. Le total vaut 34 points par saison. S'en servir ne donne rien | Rien |

## À mettre dans l'essai de réunion

**Le plan de l'essai 21, sur les meilleures prévisions du moment.** Une commande le greffe :

```bash
python3 recherche/greffe_plan.py recherche/essais/017-....py data/recherche/reunion-3.py
```

- Depuis le champion 12, elle redonne l'essai 21 au nom d'une fonction près. Elle s'applique aussi sans
  erreur aux essais 10, 15, 17, 18 et 20 ; je n'ai rejoué que la version du champion et celle de l'essai 18.
- À la main : copier `utiles`, `plan_transferts`, `resoudre`, les cinq réglages `SEUIL` à `VOISINS`, et trois lignes de `decider`.
- **Ne pas y ajouter les jokers des essais 2 ou 18.** Le plan prépare déjà l'effectif. Avec les dates par gain prévu en
  plus : +1 point réel en normal et −18 en caché, non prouvé (6 parties).
- Le plan ajoute au plus une seconde de calcul par partie. Mais un essai aux prévisions lourdes peut dépasser 600 s
  sur une machine chargée, avec ou sans lui.

## Pour la suite

1. **Greffer le plan sur les prévisions de l'essai 17**, une fois, sans rien régler. C'est le meilleur pari que je voie.
2. **Trier les idées de décision sur les points attendus** avant le juge : réponse nette avec 2 parties par saison au lieu de 12.
3. **Ne plus chercher dans les transferts, le banc, l'horizon ou les seuils.** Le paysage est plat, le reste est dans les prévisions.
4. **Calendrier caché** : le plan y gagne moins, faute de voir les journées doubles. Une prévision des matchs reportés aiderait,
   mais la famille jokers a déjà mesuré qu'on en devine trop peu.
5. **Rejouer le champion final sur les parties 12 à 35** : 12 parties du juge ne montrent pas un gain de 25 points.

## Limites

- Les parties du labo sont neuves, pas les saisons : le +26 porte sur les mêmes six saisons que le juge.
- Une saison pèse lourd : 2024-25 gagne +117. Sans elle, la moyenne tombe de +26 à +8 par saison (24 parties, normal).
  En points attendus, les six saisons gagnent.
- J'ai essayé une vingtaine de réglages en labo. Celui de l'essai 21 était fixé avant, mais les deux idées, plan et jokers,
  ont été retenues parce qu'elles gagnaient en points attendus.
- « Planifier cinq semaines » avait déjà été essayé (+0,3 par journée, non prouvé). Je retrouve la même taille de gain.
- La méthode en deux temps peut manquer le meilleur plan : 2 à 5 décisions sur 37 changent, pour 0,03 à 0,06 point prévu en moyenne.
- Les prévisions au-delà de cinq semaines sont calculées comme pour la cinquième, faute de modèle fait pour cela.

## Refaire

```bash
python3 -m recherche.labo_decisions preparer      # prévisions du champion figé, 30 minutes, machine chargée
python3 -m recherche.labo_decisions jouer recherche/labo_decisions_outils/plan_options.py "JOKERS_PREVUS=True;HORIZON=7"
```

`PARTIES=12` devant la commande pour 12 parties. Le labo lit une copie du champion 12 dans
`data/recherche/labo-decisions/ch12.py`. Les mesures écartées sont dans `recherche/labo_decisions_outils/`
(lancer avec `PYTHONPATH=.`) ; la plupart écrivent dans `data/recherche/labo-decisions/`.
