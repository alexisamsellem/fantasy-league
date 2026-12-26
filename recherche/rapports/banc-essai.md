# Le banc d'essai

## En bref

- `essai.py` refait **exactement** le système en service : mêmes points, journée par
  journée, sur les 36 parties (six saisons, 6 parties), soit **2346 par saison**.
- Une commande joue, compare, vérifie l'absence de fuite, écrit au journal et nomme le
  nouveau champion : `python3 -m recherche.juge`.
- **12 parties par saison**, environ 2 minutes de jeu et 35 secondes d'anti-fuite ; 2 minutes de plus si l'essai gagne.
- Le plus petit gain qu'on peut espérer voir : environ **+0,5 à +0,6 point par journée**
  (20 points par saison) pour un changement de décision, **+0,9 à +1,5** (35 à 55 points)
  pour un changement de modèle.
- **À savoir : un essai qui ne vaut rien est gardé par chance environ 6 fois sur 100.**
  Sur 50 essais inutiles, il faut s'attendre à 3 faux gagnants.

## Le système en service, en quatre chiffres

12 parties par saison.

| | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | 2025-26 | Moyenne |
|---|---|---|---|---|---|---|---|
| **Calendrier du simulateur** | | | | | | | |
| en service, simulateur (sans blessés) | 2352 | 2406 | 2401 | 2418 | 2244 | 2278 | **2350** |
| en service, réel (× présence annoncée) | 2353 | 2409 | 2409 | 2379 | 2241 | 2291 | **2347** |
| **Calendrier caché** | | | | | | | |
| en service, simulateur | 2230 | 2405 | 2290 | 2346 | 2324 | 2223 | **2303** |
| en service, réel | 2224 | 2389 | 2288 | 2373 | 2325 | 2241 | **2307** |

- 2350 et non 2346 : c'est le même système avec 12 parties au lieu de 6. Les six premières
  parties redonnent 2346.
- **Tenir compte des blessés ne rapporte presque rien : −0,1 point par journée (−0,4 ;
  +0,2), 4 saisons sur 6.** La foule, que le modèle lit, vend déjà les blessés.
- **Voir les journées doubles dès août valait environ 40 points par saison.** Le vrai
  niveau du système est donc plutôt 2307 que 2347.

Le champion de départ est « en service, réel ». Le journal donne toujours l'écart avec les
deux systèmes en service.

## Mode d'emploi pour faire un essai

**1. Copier le champion**, jamais un ancien essai :
`cp recherche/champion.py data/recherche/mon-essai.py`

**2. Changer une seule chose.** Tout le fichier est modifiable : réglages en haut, puis
prévisions, puis décisions. Trois obligations :
- garder `Politique(variation=v)`, `commencer(saison)`, `decider(vue, etat) -> Decision` ;
- garder la variation de ±5 % dans `points_attendus` : sans elle, les 12 parties sont la même ;
- tout tient dans ce fichier. Aucun autre module à soi, aucun fichier de résultats.

**3. Aperçu, si besoin** (1 minute, sans verdict, mais compté au journal) :
`python3 -m recherche.juge --essai data/recherche/mon-essai.py --brouillon`

**4. Juger** (3 à 5 minutes, plus l'attente si un autre essai calcule) :

```bash
python3 -m recherche.juge --essai data/recherche/mon-essai.py \
  --nom "Banc à 15 %" --hypothese "Le banc joue plus souvent que 8 % du temps"
```

Lancer la commande en arrière-plan : elle peut dépasser 10 minutes s'il y a la queue.

**5. Lire.** Le verdict et la raison s'affichent et vont dans `recherche/JOURNAL.md`.

| Verdict | Sens |
|---|---|
| gardé | bat le champion partout ; il est devenu le champion, repartir de lui |
| rejeté | joué normalement, mais une règle manque : la raison dit laquelle |
| fuite | a voulu lire l'avenir ou une donnée interdite : à corriger, le score ne compte pas |
| planté | erreur Python ou décision illégale ; la trace complète s'affiche |
| trop long | plus de 10 minutes pour les six saisons |

Les décisions de chaque partie restent dans `data/recherche/juge/resultats/` : utile pour
comprendre un résultat sans rejouer.

### Les données permises

| Quoi | Comment |
|---|---|
| Ce que sait le simulateur avant la deadline | `vue` |
| Une autre saison entière, pour s'entraîner | `guichet.charger("2022-23")` ; 2025-26 est permise |
| Un calcul long par saison d'entraînement | `guichet.par_saison(fonction, saisons)` : gardé sur disque, partagé entre processus |
| Blessés, tireurs, calendrier d'époque | `dates.presence`, `etat_joueurs`, `calendrier_connu`, `matchs_sans_date`, `age_calendrier`, `deadline` |
| Cotes d'avant-match | `marche.buts_attendus`, `marche.proba_sans_but_encaisse` |

Pour la saison jouée, ces fonctions s'arrêtent à la journée en cours. `avance_h` ne descend
pas sous 16 heures. Tout le reste est refusé : fichiers ouverts directement, Understat,
colonne xP, réseau, programmes extérieurs, saisons 2016-17 à 2019-20.

**Pièges.** En float32, une régression change avec l'ordre des colonnes en mémoire (jusqu'à
0,5 sur un coefficient avec plusieurs fils) : préférer float64 pour tout nouveau modèle
linéaire. Fixer chaque graine : un essai au hasard non fixé est compté comme une fuite.

## Ce que fait le juge

1. **Gel.** 36 fichiers (simulateur, juge, sources datées, références) sont comparés à
   `gel.json`, et les archives à leurs empreintes. Un octet change : rien n'est noté.
2. **File d'attente.** Un seul essai calcule à la fois, sinon les 10 minutes ne voudraient
   rien dire. Le verrou est gardé jusqu'au sacre : on bat toujours le champion **actuel**.
3. **Jeu.** Un processus par saison. L'essai ne rend que ses décisions ; les points sont
   recomptés ailleurs, avec les vraies règles. Changer les prix ou les règles ne paie pas.
4. **Anti-fuite, deux filets.** D'abord, les portes fermées : `commencer` reçoit la saison
   sans ses résultats, et chaque fichier ouvert est contrôlé. Ensuite, le test : quatre
   saisons, une journée tirée dans chaque quart. À partir de la deadline, points, minutes,
   prix, sélections, résultats, relevés de blessés et cotes sont faussés. Les décisions
   prises jusque-là doivent rester identiques. Chaque monde a un cache vide, et on rejoue
   la dernière partie seule, pour attraper aussi une mémoire gardée d'une partie à l'autre.
5. **Règle.** Moyenne au-dessus de zéro, 4 saisons sur 6, bas de l'intervalle au-dessus de
   zéro, contre le champion.
6. **Calendrier caché**, seulement si l'essai a gagné (ou avec `--calendrier-cache`) : le
   gain moyen contre le champion doit rester positif. Le plan de jokers est refait chaque
   semaine, comme dans les vrais mails. Les 228 calendriers viennent des relevés datés,
   aucun n'est deviné.
7. **Journal.** Une ligne par essai, plantages compris, fichier archivé dans `essais/`.

## Pourquoi 12 parties

Cinq variantes du système, 24 parties chacune, comparées au système en service.
Demi-largeur de l'intervalle à 90 %, en points par journée :

| Ce qui change | 6 parties | **12 parties** | 24 parties |
|---|---|---|---|
| valeur d'un transfert | 0,43 | **0,33** | 0,27 |
| poids du banc | 0,42 | **0,34** | 0,29 |
| valeur des journées lointaines | 0,51 | **0,40** | 0,34 |
| une saison d'entraînement en plus | 0,68 | **0,60** | 0,55 |
| modèle linéaire seul | 1,05 | **0,97** | 0,94 |
| Durée des six saisons, machine libre | non mesurée | **119 à 134 s** | 180 à 237 s |

Je n'ai mesuré que la largeur : le score de ces variantes n'a pas été regardé, et elles ne
sont pas au journal.

Passer de 12 à 24 ne gagne que 0,03 à 0,07 point par journée et dépasse 3 minutes. C'est
aussi le nombre de parties de l'examen final. Constante : `PARTIES`, dans `juge.py`.

**D'où vient le bruit.** Une même méthode, sur une même saison, varie de 46 à 67 points
d'une partie à l'autre (écart-type). L'écart entre deux méthodes varie de 65 à 76 points par
partie. Moyenné sur 12 parties et six saisons, ce hasard de parcours pèse encore 0,20 à 0,24
point par journée. S'y ajoute la vraie différence d'une saison à l'autre : 4 à 18 points
pour un réglage, 54 pour un autre modèle, que plus de parties n'efface pas.

**Plus petit gain visible.** Il faut un vrai gain d'environ 1,5 fois la demi-largeur pour
être vu 8 fois sur 10 : c'est l'origine des chiffres du début. Ce calcul ne compte pas la
règle des 4 saisons sur 6, qui en écarte encore quelques-uns.

**L'intervalle est un peu trop optimiste.** J'ai comparé le système à lui-même, 12 parties
contre 12 autres, 900 tirages dans six variantes : l'essai nul est « gardé » 5,8 % du temps
(8,1 % avec 6 parties). La formule du simulateur est gelée, je ne l'ai pas changée.
Conseil : avant l'examen, rejouer le champion final contre le système en service réel sur
des parties jamais vues (variations 12 à 35).

## Limites

- Un essai peut apprendre, sur les saisons **suivantes**, qu'un joueur précis est bon : le
  test ne le voit pas. Le journal ajoute « à relire » si le fichier manipule les codes ou
  les noms des joueurs. Même chose pour ce qui ressemble à un contournement du guichet.
- Le système en service s'entraîne déjà sur des saisons postérieures à celle qu'il joue.
- Les portes arrêtent les maladresses, pas un adversaire décidé : une bibliothèque en C
  peut lire un fichier sans être vue.
- Le mode normal montre toujours les journées doubles dès août. Un gain réservé à ce mode
  est écarté à l'étape 6, mais un gain qui n'existe **que** calendrier caché n'est pas vu.
- La limite de 10 minutes se compte à la montre : une machine chargée par d'autres calculs
  peut couper un essai lourd. La raison affiche alors la charge.

## Bogue trouvé dans le simulateur, non corrigé

`simulateur.donnees.telecharger` réécrit `empreintes.json` à chaque chargement. À plusieurs
processus, l'un d'eux le lit parfois vide et plante (vu deux fois). Le banc l'évite ;
`python3 -m simulateur` reste exposé : relancer suffit.

## Refaire

```bash
python3 -m unittest recherche.tests.test_juge            # 2 minutes
python3 -m recherche.juge --references                   # les quatre chiffres, 9 minutes sans cache
```

`--geler` accepte l'état actuel du juge comme référence : réservé à l'orchestrateur.
