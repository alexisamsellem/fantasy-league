# Simulateur FPL

Rejoue des saisons entières pour savoir combien de **points** rapporte une
méthode, avant de la mettre dans le conseiller.

```bash
pip install -r simulateur/requirements.txt
python3 -m simulateur                                   # classement complet, plusieurs minutes
python3 -m simulateur --parties 1                       # plus rapide, plus bruité
python3 -m simulateur --saisons 2023-24 --methodes moteur popularite
python3 -m simulateur --doubles-cachees 4               # calendrier réaliste, voir plus bas
python3 -m unittest discover -s simulateur/tests -t .   # tests, hors ligne
```

Les archives (données FPL publiques) se téléchargent toutes seules dans
`data/`, jamais versé au dépôt. Conception et limites :
`docs/superpowers/specs/2026-12-25-simulateur-design.md`.

## Ajouter une méthode
Une fonction `(vue, gws) -> {joueur: [points prévus par journée]}` dans
`strategies.py`, plus une ligne dans `STRATEGIES`. Le test anti-fuite s'y
applique tout seul : si changer l'avenir change une décision passée, il échoue.

## Règle du jeu
- Une méthode entre dans le conseiller si elle bat le système **en service**
  (`melange`, politique `simple`), avec un intervalle à 90 % au-dessus de zéro,
  et avec `--doubles-cachees 4`.
- `2025-26` a servi d'examen final le 25/12/2026 : elle ne prouve plus rien. Le
  programme demande toujours `--examen-final` pour la charger.

## Le calendrier connu trop tôt (01/01/2027)
Les archives montrent dès août les journées doubles et blanches de mai. Les
jokers étaient donc placés avec un calendrier que personne n'avait.
`--doubles-cachees N` n'affiche un match déplacé que N journées avant, et refait
le plan des jokers chaque semaine, comme les mails. Six saisons, 6 parties :

| | Calendrier final | Annoncé 4 journées avant |
|---|---|---|
| **En service** (mélange, simple) | 2346 | **2314** |
| Anciens mails (`moteur/mails`) | 2149 | 2165 |
| Avance par journée (IC 90 %) | +5,2 (+3,7 ; +6,7) | **+3,9 (+2,5 ; +5,5)** |

Avec 2 journées d'avance, le système en service tombe à 2279. La branche
`claude/peaceful-franklin-2rmufu`, avec les vraies dates d'annonce, trouve 2307.
**Tous les tableaux qui suivent sont au calendrier final**, donc un peu flatteurs.

## En service

Les mails l'utilisent à partir de la GW18, avec le modèle exact de l'examen
final (`modele-fige.npz`, refait par `python3 -m simulateur.export`). Il n'a
besoin que de numpy et scipy. Examen final :
`docs/superpowers/specs/2026-12-25-examen-final.md`.

## Étape 3 : décider (25/12/2026)

**Retenu : modèle « mélange », politique simple, jokers au calendrier.**

| Prévisions | Décisions | Points par saison | Contre les mails actuels, par journée (IC 90 %) |
|---|---|---|---|
| **mélange** | **simple** | **2356** | **+4,4 (+2,7 ; +6,2)** |
| mélange | celles des mails | 2346 (hasard : rien à voir avec les 2346 de l'examen) | +4,1 (+2,5 ; +5,8) |
| moteur | simple | 2277 | +2,3 (+1,4 ; +3,3) |
| moteur | celles des mails | 2190 | référence |

« Celles des mails » : un échange au plus par semaine, seuil de +2 points sur
trois journées, jamais de transfert payant (`--politiques mails`). Les jokers
sont joués pareil dans les quatre cas. La politique simple peut faire plusieurs
transferts, et jusqu'à deux payants quand le calcul le justifie.

**Essayé et abandonné : planifier cinq semaines d'un coup**, jokers compris.
Gain de +0,3 point par journée contre la politique simple (−0,7 ; +1,2), avec
six réglages essayés. Trop peu pour 170 lignes de plus. Le code est au commit
`d616d94`.

**Où sont les points ?** Chaque ligne change une seule chose (3 parties par
saison) :

| Changement | Écart par journée (IC 90 %) |
|---|---|
| Ne jouer aucun joker | −2,9 (−4,1 ; −1,7), soit −108 points par saison |
| Sans wildcard | −1,5 (−2,5 ; −0,7) |
| Sans banc renforcé | −0,7 (−1,1 ; −0,4) |
| Sans triple capitaine | −0,6 (−1,0 ; −0,2) |
| Sans free hit | −0,3 (−1,0 ; +0,4) |
| Jokers à des dates au hasard | −1,1 (−2,4 ; +0,2) |
| Savoir d'avance qui ne jouera pas du tout | +0,2 (−0,5 ; +0,9) |
| Savoir d'avance qui jouera 60 minutes | +2,1 (+1,2 ; +2,9), le plafond d'une veille des compositions |

Savoir qui est absent rapporte peu, parce que le banc remplace déjà les absents.

## Étape 2 : le modèle entraîné (25/12/2026)

`modele.py` apprend sur les saisons passées à prévoir les points par match. Il
lit les minutes, les tirs et les passes récentes, l'adversaire, la saison
d'avant, et la foule : part des managers, achats et ventes avant la deadline.
Chaque saison est prévue par un modèle qui **ne l'a jamais vue**.

Moyenne de 6 parties par saison, pour lisser la chance :

| Méthode | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | Moyenne | Contre la foule (IC 90 %) | Contre le moteur (IC 90 %) |
|---|---|---|---|---|---|---|---|---|
| linéaire | 2332 | 2372 | 2463 | 2352 | 2303 | 2365 | +2,6 (+1,1 ; +4,0) | +2,5 (+0,7 ; +4,3) |
| **mélange (retenu)** | 2366 | 2385 | 2396 | 2434 | 2218 | **2360** | +2,4 (+0,7 ; +4,1) | +2,3 (+0,8 ; +3,9) |
| arbres | 2312 | 2362 | 2338 | 2222 | 2197 | 2286 | +0,5 (−1,6 ; +2,6) | +0,4 (−1,1 ; +2,0) |
| moteur actuel | 2286 | 2225 | 2091 | 2324 | 2428 | 2271 | +0,1 (−1,7 ; +1,8) | référence |
| popularité | 2207 | 2195 | 2359 | 2344 | 2236 | 2268 | référence | −0,1 (−1,8 ; +1,7) |

Sans la foule, les arbres tombent à 2215 (une seule partie par saison).

**Saison en cours**, GW2 à GW16 sauf GW13, face aux projections publiées par le
robot, qui connaissait les blessures :

| | Erreur² | Corrélation | Points des 20 préférés | Meilleur onze + capitaine |
|---|---|---|---|---|
| robot | 12,94 | 0,54 | 4,74 | 60,7 |
| linéaire | 12,93 | 0,57 | 4,99 | 61,1 |
| **mélange** | **12,61** | **0,58** | **5,20** | **65,6** |

Le mélange est retenu parce qu'il est aussi bon que le linéaire sur cinq
saisons et meilleur sur la saison en cours.

**Épreuve la plus dure : s'entraîner seulement sur le passé.** L'avantage reste,
mais plus petit et moins sûr, faute de saisons : linéaire +2,1 contre le moteur
(+0,1 ; +4,0) sur quatre saisons, mélange +1,4 (−0,8 ; +3,7) sur trois.

**Limites.** Quatre variantes ont été comparées sur les mêmes saisons : le gain
réel est sans doute un peu plus petit. Les points de contribution défensive
n'existent pas dans l'entraînement ; le modèle sous-estime donc les défenseurs
d'environ 0,4 point par match cette saison. Mais il sous-estime aussi les autres
postes, de 0,3 à 0,45 : entre postes, l'écart n'est que d'environ 0,1 point.

## Étape 1 : premier classement (25/12/2026)

Une seule partie par saison.

| Méthode | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | Moyenne | Écart par journée contre la popularité (IC 90 %) |
|---|---|---|---|---|---|---|---|
| devin (triche : connaît l'avenir) | 4621 | 4773 | 4569 | 4657 | 4580 | 4640 | +62,4 (+59,4 ; +65,5) |
| **moteur actuel** | 2306 | 2228 | 2100 | 2337 | 2464 | **2287** | +0,2 (−1,9 ; +2,1) |
| **popularité** | 2193 | 2215 | 2370 | 2365 | 2263 | **2281** | référence |
| moteur avant A14 | 2242 | 2242 | 2062 | 2325 | 2471 | 2268 | −0,3 (−2,4 ; +1,6) |
| moyenne de la saison | 2149 | 2147 | 2161 | 2167 | 2294 | 2184 | −2,6 (−4,7 ; −0,5) |
| forme (5 journées) | 1976 | 1929 | 2087 | 1938 | 1946 | 1975 | −8,1 (−10,5 ; −5,5) |
| prix | 1387 | 1786 | 1707 | 1536 | 1870 | 1657 | −16,5 (−18,9 ; −14,1) |
| hasard | 1548 | 1224 | 1282 | 1372 | 1233 | 1332 | −25,1 (−27,7 ; −22,6) |

Repères humains, moyenne des mêmes saisons, estimés sur les historiques publics
de 200 à 400 managers par saison : top 10 000 ≈ 2578 points, top 100 000 ≈ 2484,
top 1 million ≈ 2285.

**À lire avec prudence.** Les archives ne disent pas qui était blessé. La
popularité le sait indirectement, puisque les managers vendent les blessés ; le
moteur, non. En vrai, le conseiller lit les blessures : il vaut sans doute un
peu mieux que cette note. La correction A14 rapporte +0,5 point par journée
(−0,8 ; +1,8), ce qui n'est pas prouvé.
