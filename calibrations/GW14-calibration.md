# Calibration GW14 — probabilités annoncées contre réalité

Généré le 2026-12-07 15:41 UTC. Projections figées le 2026-12-04T22:36:50.988682+00:00 (modèle forecasting/0.4.0, contrat v1.0), issues de `data/snapshots/20261204T223628Z`. 309/679 joueurs ont joué au moins une minute.

**Le point-in-time est la seule chose qui rend ce document valide** : les projections ont été figées AVANT la deadline, les résultats lus APRÈS les matchs. Rejouer le moteur aujourd'hui sur les données d'aujourd'hui ne mesurerait rien.

## Verdict

Score de compétence +0.542 sur cette journée : le moteur bat le taux de base. UNE journée ne démontre pas la calibration — il faut la répétition, et le tableau de fiabilité pour savoir où il se trompe encore.

## P(60+ minutes)

La mesure décisive : elle porte les points de présence, les clean sheets et l'essentiel du risque de capitaine.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 571 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 36 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 37 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.1052 | plus bas est meilleur |
| Brier de référence | 0.2296 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.542** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 269 | 4 % | 3 % | -2% |
| 20 % – 40 % | 59 | 30 % | 34 % | +4% |
| 40 % – 60 % | 54 | 50 % | 50 % | +0% |
| 60 % – 80 % | 74 | 70 % | 64 % | -7% |
| 80 % – 100 % | 115 | 90 % | 90 % | -0% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## P(jouer au moins une minute)

Plus facile à prévoir, donc moins discriminante.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 571 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 54 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 54 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.0855 | plus bas est meilleur |
| Brier de référence | 0.2483 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.655** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 203 | 6 % | 3 % | -3% |
| 20 % – 40 % | 35 | 28 % | 37 % | +9% |
| 40 % – 60 % | 29 | 48 % | 55 % | +7% |
| 60 % – 80 % | 48 | 70 % | 73 % | +3% |
| 80 % – 100 % | 256 | 93 % | 93 % | -0% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## Ce que ce document ne dit pas

Une seule journée ne démontre aucune calibration : elle peut seulement révéler un défaut grossier. La preuve demande la répétition sur plusieurs GW. Aucun paramètre du moteur ne doit être ajusté sur ce seul résultat — corriger un défaut exige de le démontrer sur les données ET de le figer par un test de régression.
