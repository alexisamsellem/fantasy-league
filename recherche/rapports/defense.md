# La contribution défensive

Écrit le 26/12/2026. Intervalles à 90 % entre parenthèses.

## En bref

- **Le défaut est réel.** Le modèle en service ne voit que 15 à 20 % des points de contribution défensive.
  Un défenseur achetable en gagne 0,41 par match en 2025-26 et 0,48 en 2026-27, un milieu 0,25 et 0,20.
- **La prévision ajoutée est bonne**, sur les deux saisons : l'erreur du modèle baisse nettement, et ses erreurs
  deviennent presque égales d'un poste à l'autre.
- **Le gain en points n'est pas prouvé.** Au juge, 2025-26 : **+33 points (−35 ; +96)**, et +70 (0 ; +140)
  en calendrier caché. Sur 2026-27, saison jamais regardée : **−17 points en 16 journées (−45 ; +15)**.
- **Avis** : à brancher comme correction d'un oubli de barème, pas comme un gain acquis. J'attends +10 à +35 points
  par saison, moins que les +20 à +50 du diagnostic. Un effet nul reste possible.

## 1. Ce que disent les données

| Source | Contenu | État |
|---|---|---|
| Archive 2025-26 du simulateur | dégagements + interceptions + blocages, tacles, récupérations, par match | complet, déjà lu dans `l["defense"]` |
| API publique du FPL, 2026-27 | les mêmes colonnes et le total `defensive_contribution`, joueur par joueur | **accessible** : 16 journées finies, 686 joueurs, 21 secondes |
| API, total de la saison passée | `defensive_contribution` par joueur | 392 joueurs sur 540 qui ont un passé |
| 2020-21 à 2024-25 | rien : la règle n'existait pas | |

- Règle vérifiée en 2026-27 : 590 matchs récompensés, 1180 points, aucun désaccord avec les seuils (10 actions
  pour un défenseur, 12 pour un milieu ou un attaquant, gardien exclu).
- 2025-26, matchs d'au moins 60 minutes : seuil atteint 27 % du temps par les défenseurs, 18 % par les milieux,
  1 % par les attaquants. Presque jamais en moins de 60 minutes (0,5 % et 0,1 %).
- Collecte : `python3 -m recherche.collecte_defense`, rangée dans `data/recherche/defense/2026-27/`.

### Ce qui manque au modèle

Joueurs achetables, prévision du jour même, à partir de J2. « Erreur » : points réels moins points prévus.

| | Points de contribution réels | Prévus | Déjà vus par la forme | Erreur avant | Erreur après |
|---|---|---|---|---|---|
| Défenseurs 2025-26 | 0,41 | 0,37 | 0,07 | +0,57 | +0,26 |
| Milieux 2025-26 | 0,25 | 0,23 | 0,04 | +0,33 | +0,15 |
| Attaquants 2025-26 | 0,02 | 0,01 | 0,00 | +0,19 | +0,18 |
| Gardiens 2025-26 | 0 | 0 | 0 | +0,25 | +0,25 |
| Défenseurs 2026-27 | 0,48 | 0,41 | 0,09 | +0,45 | +0,13 |
| Milieux 2026-27 | 0,20 | 0,24 | 0,04 | +0,28 | +0,08 |

- La part déjà vue monte peu : pour les défenseurs, 0,05 en J2-6 puis 0,07 en J20-38. Attendre ne corrige donc rien.
- L'erreur qui reste après la greffe, de +0,1 à +0,3, est le biais habituel du modèle, présent à tous les postes.

## 2. La recette, fixée sur 2025-26

1. **Pas de double compte.** On retire ces points de la forme récente avant d'interroger le modèle, qui a appris
   sans eux. Puis on ajoute la contribution attendue, en entier.
2. **Niveau du joueur.** Moyenne de ses actions par match de 60 minutes, avec deux matchs « moyens pour son poste »
   en plus. Une loi binomiale négative en tire la chance d'atteindre le seuil. Le nombre d'actions prévoit mieux que
   la fréquence passée du seuil (erreur logarithmique 0,529 contre 0,536 pour les défenseurs, 0,410 contre 0,421 pour les milieux).
3. **Adversaire, défenseurs seulement.** Certains clubs font davantage défendre, et un défenseur en fait un peu plus à
   l'extérieur (seuil atteint 30 % contre 24 %). Pour les milieux, l'effet n'apparaît pas : il n'est pas utilisé.
4. **Chance de jouer 60 minutes**, de J+0 à J+4, d'après les matchs passés. Apprise sur 2020-21 à 2024-25.
5. **Saison passée**, si on l'a : un match compte pour 0,3, dix au plus. **Ce nombre est choisi, pas mesuré** : il
   faudrait deux saisons avec la règle. Il ne joue pas dans l'essai jugé, seulement en 2026-27 et dans les mails.

Une saison sans la règle n'a pas ces actions : rien n'y change.

## 3. Hors juge

Écart avec le champion, sur les joueurs achetables. « Équipe tenue » : points par journée d'une équipe à 100 M gardée cinq
journées, la mesure la plus proche du jeu.

| | 2025-26 (sert à choisir) | 2026-27 (vérification) |
|---|---|---|
| Erreur du jour, points² | −0,175 (−0,206 ; −0,142) | **−0,097 (−0,130 ; −0,067)** |
| Erreur sur cinq journées | −0,088 (−0,114 ; −0,060) | **−0,047 (−0,069 ; −0,029)** |
| Classement par poste, cinq journées | +0,007 (+0,005 ; +0,009) | +0,005 (−0,001 ; +0,010) |
| 20 préférés par poste, jour même | +0,031 (−0,001 ; +0,065) | +0,038 (−0,016 ; +0,085) |
| 21 préférés du jour | 0,00 (−0,08 ; +0,07) | +0,11 (−0,04 ; +0,29) |
| Trois premiers capitaines | +0,13 (−0,03 ; +0,30) | −0,36 (−0,78 ; +0,07) |
| Équipe refaite chaque journée | +0,4 (−0,9 ; +1,6) | −0,8 (−2,5 ; +0,9) |
| Équipe tenue cinq journées | +1,5 (+0,8 ; +2,1) | +0,3 (−0,4 ; +1,0) |

**Lecture.** Les prévisions sont meilleures, c'est confirmé. Le classement va dans le bon sens sans être prouvé.
Les mesures d'équipe ne confirment pas 2025-26.

La contribution prévue tient bien sur la saison neuve : corrélation avec les points de contribution réels de 0,42
pour les défenseurs et 0,38 pour les milieux (0,44 et 0,41 en 2025-26). Le quart le mieux noté est un peu sous-estimé chez les défenseurs.

**Parties complètes en 2026-27** (J1 à J16, 12 parties, même recette) : champion 999 points, greffe 982.
Soit −1,07 par journée (−2,83 ; +0,93). Le onze gagne bien plus de contribution défensive, +0,39 par journée
(+0,15 ; +0,64), mais il perd davantage ailleurs, sans qu'on puisse distinguer cette perte du hasard.

## 4. Au juge : essai 11

| | Champion | Essai | Écart sur la saison | Parties gagnées |
|---|---|---|---|---|
| 2025-26, calendrier normal | 2291 | 2324 | **+33 (−35 ; +96)** | 7 sur 12 |
| 2025-26, calendrier caché | 2241 | 2311 | **+70 (0 ; +140)** | 10 sur 12 |
| Les cinq autres saisons, les deux calendriers | | | 0, points identiques journée par journée | |

- Verdict officiel : rejeté (1 saison sur 6), comme prévu. Sur six saisons : +0,15 par journée (−0,15 ; +0,42).
  Aucune fuite. Un seul essai lancé, aucun brouillon.
- Les intervalles du tableau suivent la formule du juge. En tirant aussi les parties au sort : (−46 ; +106) et (−11 ; +145).
- En 2025-26, le onze passe de 105 à 176 points de contribution défensive par saison, et perd 38 points ailleurs.
  Il aligne 3,5 défenseurs au lieu de 3,1.

**Les deux saisons ensemble**, 54 journées, calcul approché, ramené à 38 journées : **+11 (−39 ; +62)** en
calendrier normal, **+37 (−17 ; +91)** en prenant 2025-26 en calendrier caché.

## 5. Brancher dans les mails

**Aucune nouvelle collecte.** La tâche hebdomadaire lance déjà `fpl_advisor collect --with-history` : les fiches
`element-summary` contiennent les actions de chaque match. Il manque seulement leur lecture.

1. `simulateur/direct.py`, `charger`, dans la boucle des matchs d'un joueur :
   ```python
   a = l.setdefault("defense", [0, 0, 0])
   for k, c in enumerate(("clearances_blocks_interceptions", "tackles", "recoveries")):
       a[k] += int(h.get(c) or 0)
   ```
   et dans `s.precedente[i]` : `"defense": float(p.get("defensive_contribution") or 0)`.
2. Copier dans un module les constantes et fonctions du texte `BLOC` de `recherche/greffe_defense.py` : `actions`,
   `points_contribution`, `regle_defense`, `chance_seuil`, `sans_defense`, `defense_attendue`. Seulement numpy et scipy.
3. `fpl_advisor/systeme.py`, `_calculer`, à la place de `brut = export.charger()(vue, gws)` :
   ```python
   net, plus = export.charger()(sans_defense(vue), gws), defense_attendue(vue, gws)
   brut = {i: net[i] + plus[i] for i in vue.joueurs}
   ```
   La présence annoncée multiplie ensuite le tout, comme aujourd'hui.

J'ai exécuté ce calcul sur les données du jour, pour J18, hors du code des mails : il marche, en moins d'une seconde.
Le modèle figé n'a pas besoin d'être réentraîné. Rien n'est branché : ces fichiers m'étaient interdits.

**Sur un autre essai** : `python3 recherche/greffe_defense.py <essai> <sortie>`. La greffe s'applique aux essais 1 à 10, et
avec `greffe_jokers.py` dans les deux ordres ; les fichiers obtenus se compilent, je n'ai pas joué ces réunions.
Si l'essai s'entraîne sur 2025-26, comme l'essai 4, il faut aussi retirer ces points de sa cible. L'essai 10 le fait déjà.

## 6. Limites

- Une saison et 16 journées : il faudrait plusieurs saisons pour prouver un gain de 20 points.
- Les nombres de la recette ont vu 2025-26. Le +33 est donc un peu flatté ; 2026-27 est la mesure propre.
- 2026-27 a maintenant servi. Une recette seule y a été testée, avec plusieurs mesures. La regarder pour en changer une
  autre ne serait plus une vérification.
- 2026-27 est jouée sans les blessés, pour les deux systèmes : leurs relevés datés ne sont pas dans nos données.
- Journée double en 2025-26 : l'archive ne donne que la somme, je suppose les deux matchs semblables. Dans les mails, le détail existe.
- `systeme.py` et `direct.py` ne lisent pas encore les actions : sans l'étape 1, la greffe ne fait rien.

## 7. Refaire

```bash
python3 -m recherche.collecte_defense                   # --rafraichir pour les journées suivantes
python3 -m recherche.labo_defense prevoir 2025-26       # puis : manque, variantes
python3 -m recherche.labo_defense prevoir 2026-27       # puis : verifier, manque, jouer
```
