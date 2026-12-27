# Bilan final (27/12/2026)

Tout est en points par saison, système en service pour comparaison. « Caché » : les journées doubles
n'apparaissent qu'à leur annonce, comme dans les vrais mails.

| Mesure | Version finale | En service | Écart | Par journée (IC 90 %) |
|---|---|---|---|---|
| Juge, 2020-26, normal | 2416 | 2347 | +69 | +1,82 (+0,86 ; +2,83) |
| Juge, 2020-26, caché | 2387 | 2307 | +80 | |
| Parties neuves, normal | 2406 | 2358 | +48 | +1,26 (+0,31 ; +2,25) |
| Parties neuves, caché | 2392 | 2319 | +73 | +1,93 (+0,97 ; +2,92) |
| **Examen, 2016-20** | **2218** | **2182** | **+36** | **+0,94 (−0,33 ; +2,20), 2/4 : échoué** |

- **Version finale** : essai 28 (`recherche/champion.py`) ; pour l'examen, essai 39, le même adapté aux données absentes.
- **Essais** : 39 numéros au lieu de 50, dont 2 gardés (12 et 28), 3 coupés à 600 s, et un (39) qui ne fait que figer le candidat.
- **2600** : pas atteint, et hors d'atteinte avec les données actuelles.
- **Examen** : il ne pouvait pas voir le gain venu du xG, des tireurs et des blessés frais, absents en 2016-20.

## À savoir
- Le gain est irrégulier : sans 2024-25, il tombe sur les parties neuves à +15 en normal et +48 en caché.
- Poids et tailles des modèles ont été choisis sur les six saisons 2020-26, celles du juge.
- L'essai 12 contenait une petite fuite (force des clubs calculée avec la saison jouée) ; corrigée dans l'essai 28.
- La limite de 10 minutes couvre les parties ; avec les vérifications, un essai a pris jusqu'à 23 minutes.
- Deux pages RotoWire lues par un script avant ses conditions : rien gardé. Une recherche a affiché des classements de
  managers de 2016-20 : non utilisés. Understat était hors service. Les conditions de premierleague.com interdisent de bâtir
  une base de données sans accord : cela concerne aussi les données que le projet utilisait déjà.
- Bogue à corriger dans `fpl_advisor/systeme.py` : « Expected back 29 Feb » le fait planter (prochain risque : février 2028).

## Décisions qui reviennent à l'utilisateur
1. Suivre la version finale à côté des mails jusqu'en mai, sans changer les conseils.
2. Compter les points défensifs dans les mails : +38 à +45 en 2025-26, mais −17 sur les 16 premières journées de 2026-27.
3. Demander à Solio le droit d'utiliser ses prévisions (gain estimé +25, non prouvé).
4. Cotes par joueur, 59 $ une fois : gain inconnu.
