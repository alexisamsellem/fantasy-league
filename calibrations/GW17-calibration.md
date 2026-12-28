# Calibration GW17 — probabilités annoncées contre réalité

Généré le 2026-12-28 20:54 UTC. Projections figées le 2026-12-26T10:18:24.890849+00:00 (modèle forecasting/0.5.0, contrat v1.0), issues de `data/snapshots/20261226T101754Z`. 306/691 joueurs ont joué au moins une minute.

**Le point-in-time est la seule chose qui rend ce document valide** : les projections ont été figées AVANT la deadline, les résultats lus APRÈS les matchs. Rejouer le moteur aujourd'hui sur les données d'aujourd'hui ne mesurerait rien.

## Verdict

Score de compétence +0.557 sur cette journée : le moteur bat le taux de base. UNE journée ne démontre pas la calibration — il faut la répétition, et le tableau de fiabilité pour savoir où il se trompe encore.

## P(60+ minutes)

La mesure décisive : elle porte les points de présence, les clean sheets et l'essentiel du risque de capitaine.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 580 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 36 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 36 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.1018 | plus bas est meilleur |
| Brier de référence | 0.2300 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.557** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 287 | 4 % | 5 % | +0% |
| 20 % – 40 % | 60 | 29 % | 30 % | +1% |
| 40 % – 60 % | 49 | 50 % | 45 % | -5% |
| 60 % – 80 % | 75 | 72 % | 75 % | +3% |
| 80 % – 100 % | 109 | 90 % | 91 % | +1% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## P(jouer au moins une minute)

Plus facile à prévoir, donc moins discriminante.

| Mesure | Valeur | Lecture |
|---|---|---|
| Joueurs évalués | 580 | 0 exclus (0 sans match cette GW, 0 absents des données observées) |
| Taux de base observé | 53 % | la fréquence réelle dans cette population |
| Probabilité moyenne annoncée | 52 % | un écart avec le taux de base est un biais global |
| Score de Brier | 0.0942 | plus bas est meilleur |
| Brier de référence | 0.2492 | annoncer le taux de base à tout le monde |
| **Score de compétence** | **+0.622** | **négatif = pire que ne rien savoir** |

| Tranche annoncée | Joueurs | Annoncé | Observé | Écart |
|---|---|---|---|---|
| 0 % – 20 % | 219 | 6 % | 5 % | -1% |
| 20 % – 40 % | 33 | 29 % | 42 % | +13% |
| 40 % – 60 % | 45 | 51 % | 64 % | +14% |
| 60 % – 80 % | 38 | 70 % | 63 % | -7% |
| 80 % – 100 % | 245 | 93 % | 93 % | -0% |

Écart positif : le moteur a été trop prudent sur cette tranche. Écart négatif : trop confiant. Une tranche à faible effectif ne dit rien — regarder la colonne « Joueurs » avant de conclure.

## Ce que ce document ne dit pas

Une seule journée ne démontre aucune calibration : elle peut seulement révéler un défaut grossier. La preuve demande la répétition sur plusieurs GW. Aucun paramètre du moteur ne doit être ajusté sur ce seul résultat — corriger un défaut exige de le démontrer sur les données ET de le figer par un test de régression.
