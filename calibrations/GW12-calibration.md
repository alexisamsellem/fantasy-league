# Calibration GW12 — probabilités annoncées contre réalité

Généré le 2026-11-30 15:42 UTC. Projections figées le 2026-11-27T15:16:38.143350+00:00 (modèle forecasting/0.4.0, contrat v1.0), issues de `data/snapshots/20261127T151533Z`. 310/675 joueurs ont joué au moins une minute.

**Le point-in-time est la seule chose qui rend ce document valide** : les projections ont été figées AVANT la deadline, les résultats lus APRÈS les matchs. Rejouer le moteur aujourd'hui sur les données d'aujourd'hui ne mesurerait rien.

## Verdict

Score de compétence +0.523 sur cette journée : le moteur bat le taux de base. UNE journée ne démontre pas la calibration — il faut la répétition, et le tableau de fiabilité pour savoir où il se trompe encore.

## P(60+ minutes)

La mesure décisive : elle porte les points de présence, les clean sheets et l'essentiel du risque de capitaine.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 568 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 36 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 37 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.1093 | plus bas est meilleur |
| Brier de référence | 0.2292 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.523** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 269 | 5 % | 4 % | -0% |
| 20 % – 40 % | 57 | 29 % | 26 % | -3% |
| 40 % – 60 % | 51 | 50 % | 45 % | -5% |
| 60 % – 80 % | 81 | 71 % | 67 % | -4% |
| 80 % – 100 % | 110 | 90 % | 89 % | -1% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## P(jouer au moins une minute)

Plus facile à prévoir, donc moins discriminante.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 568 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 55 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 54 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.0838 | plus bas est meilleur |
| Brier de référence | 0.2479 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.662** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 193 | 6 % | 4 % | -2% |
| 20 % – 40 % | 37 | 28 % | 24 % | -4% |
| 40 % – 60 % | 39 | 50 % | 56 % | +7% |
| 60 % – 80 % | 55 | 71 % | 82 % | +11% |
| 80 % – 100 % | 244 | 93 % | 93 % | -1% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## Ce que ce document ne dit pas

Une seule journée ne démontre aucune calibration : elle peut seulement révéler un défaut grossier. La preuve demande la répétition sur plusieurs GW. Aucun paramètre du moteur ne doit être ajusté sur ce seul résultat — corriger un défaut exige de le démontrer sur les données ET de le figer par un test de régression.
