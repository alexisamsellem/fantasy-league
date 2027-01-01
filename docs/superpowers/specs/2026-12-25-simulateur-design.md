# Simulateur FPL — conception (étape 1 du plan « le plus de points possible »)

**But.** Donner une note en points à chaque idée, sur des saisons entières,
avant de la mettre dans le conseiller. Une seule saison ne suffit pas : sur 14
journées, l'écart entre le moteur et « prendre les joueurs populaires » est de
1 point, avec une erreur type de 5.

## Approches comparées
- **Réparer le moteur au fil de l'eau** : rapide, mais rien ne dit si ça aide.
- **Simulateur d'abord (choisi le 25/12/2026)** : chaque idée est notée.
- **Gros modèle tout de suite** : ses erreurs seraient invisibles.

## Ce qu'il fait
Une partie = une saison. À chaque journée, une stratégie reçoit une **vue** du
passé, rend une décision, et le simulateur applique les règles puis compte les
points réels.

| Brique | Rôle |
|---|---|
| `donnees.py` | télécharge et lit les archives publiques |
| `regles.py` | remplacements, capitaine, jokers, revente, transferts |
| `partie.py` | déroule une saison, refuse toute décision illégale |
| `politique.py` | transforme des prévisions en équipe, la même pour tous |
| `strategies.py` | les méthodes à comparer |
| `moteur_actuel.py` | branche le moteur du conseiller |

Toutes les méthodes partagent la même politique : l'écart de points vient donc
de la qualité des prévisions, pas de la façon de décider.

## Règles choisies
- Les saisons passées sont jouées avec les **règles de transferts et de jokers
  de 2026/27** : 5 transferts cumulables, deux jeux de jokers. Le but est de
  gagner demain, pas de refaire hier. Les points, eux, sont ceux de l'époque.
- **2025/26 est l'examen final.** Le programme refuse de la charger sans
  l'option `--examen-final`.
- Rien de personnel dans le dépôt. Les équipes réelles qui valident les règles
  sont anonymes.

## Condition de passage
Le simulateur retrouve les points officiels d'équipes réelles, et une méthode
qui connaît l'avenir écrase toutes les autres.

## Limites acceptées
- Les archives ne disent pas qui était blessé avant chaque journée. Toutes les
  méthodes jouent donc avec un handicap que le vrai conseiller n'a pas.
- Le calendrier est le calendrier final : un match reporté est connu trop tôt.
  Effet mesuré le 01/01/2027 : environ −30 points par saison (`--doubles-cachees`).
- La popularité est celle de la deadline, connue quelques heures trop tôt.
- Pas de xG avant 2022/23, pas de points de contribution défensive avant
  2025/26.

## Hors périmètre
Plan sur plusieurs semaines (étape 3). Le modèle de l’étape 2 est décrit dans
`simulateur/README.md`.
