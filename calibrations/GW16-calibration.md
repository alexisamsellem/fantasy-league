# Calibration GW16 — probabilités annoncées contre réalité

Généré le 2026-12-22 19:27 UTC. Projections figées le 2026-12-18T20:39:12.129931+00:00 (modèle forecasting/0.4.0, contrat v1.0), issues de `data/snapshots/20261218T203709Z`. 310/686 joueurs ont joué au moins une minute.

**Le point-in-time est la seule chose qui rend ce document valide** : les projections ont été figées AVANT la deadline, les résultats lus APRÈS les matchs. Rejouer le moteur aujourd'hui sur les données d'aujourd'hui ne mesurerait rien.

## Verdict

Score de compétence +0.555 sur cette journée : le moteur bat le taux de base. UNE journée ne démontre pas la calibration — il faut la répétition, et le tableau de fiabilité pour savoir où il se trompe encore.

## P(60+ minutes)

La mesure décisive : elle porte les points de présence, les clean sheets et l'essentiel du risque de capitaine.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 577 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 35 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 36 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.1017 | plus bas est meilleur |
| Brier de référence | 0.2286 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.555** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 282 | 5 % | 5 % | +0% |
| 20 % – 40 % | 55 | 30 % | 25 % | -4% |
| 40 % – 60 % | 51 | 51 % | 39 % | -11% |
| 60 % – 80 % | 80 | 70 % | 74 % | +3% |
| 80 % – 100 % | 109 | 90 % | 90 % | -0% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## P(jouer au moins une minute)

Plus facile à prévoir, donc moins discriminante.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 577 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 54 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 52 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.0913 | plus bas est meilleur |
| Brier de référence | 0.2486 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.633** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 207 | 6 % | 3 % | -2% |
| 20 % – 40 % | 41 | 28 % | 44 % | +16% |
| 40 % – 60 % | 36 | 50 % | 67 % | +17% |
| 60 % – 80 % | 58 | 71 % | 72 % | +1% |
| 80 % – 100 % | 235 | 94 % | 93 % | -1% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## Ce que ce document ne dit pas

Une seule journée ne démontre aucune calibration : elle peut seulement révéler un défaut grossier. La preuve demande la répétition sur plusieurs GW. Aucun paramètre du moteur ne doit être ajusté sur ce seul résultat — corriger un défaut exige de le démontrer sur les données ET de le figer par un test de régression.
