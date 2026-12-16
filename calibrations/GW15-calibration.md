# Calibration GW15 — probabilités annoncées contre réalité

Généré le 2026-12-16 00:31 UTC. Projections figées le 2026-12-12T08:51:03.197479+00:00 (modèle forecasting/0.4.0, contrat v1.0), issues de `data/snapshots/20261212T085024Z`. 303/683 joueurs ont joué au moins une minute.

**Le point-in-time est la seule chose qui rend ce document valide** : les projections ont été figées AVANT la deadline, les résultats lus APRÈS les matchs. Rejouer le moteur aujourd'hui sur les données d'aujourd'hui ne mesurerait rien.

## Verdict

Score de compétence +0.546 sur cette journée : le moteur bat le taux de base. UNE journée ne démontre pas la calibration — il faut la répétition, et le tableau de fiabilité pour savoir où il se trompe encore.

## P(60+ minutes)

La mesure décisive : elle porte les points de présence, les clean sheets et l'essentiel du risque de capitaine.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 573 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 36 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 37 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.1046 | plus bas est meilleur |
| Brier de référence | 0.2303 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.546** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 273 | 4 % | 4 % | -0% |
| 20 % – 40 % | 57 | 29 % | 25 % | -4% |
| 40 % – 60 % | 54 | 50 % | 52 % | +2% |
| 60 % – 80 % | 78 | 71 % | 71 % | -0% |
| 80 % – 100 % | 111 | 90 % | 89 % | -1% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## P(jouer au moins une minute)

Plus facile à prévoir, donc moins discriminante.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 573 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 53 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 53 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.1001 | plus bas est meilleur |
| Brier de référence | 0.2492 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.598** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 207 | 6 % | 5 % | -1% |
| 20 % – 40 % | 40 | 29 % | 35 % | +6% |
| 40 % – 60 % | 26 | 50 % | 73 % | +23% |
| 60 % – 80 % | 49 | 68 % | 61 % | -7% |
| 80 % – 100 % | 251 | 94 % | 91 % | -2% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## Ce que ce document ne dit pas

Une seule journée ne démontre aucune calibration : elle peut seulement révéler un défaut grossier. La preuve demande la répétition sur plusieurs GW. Aucun paramètre du moteur ne doit être ajusté sur ce seul résultat — corriger un défaut exige de le démontrer sur les données ET de le figer par un test de régression.
