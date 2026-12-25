# Simulateur FPL

Rejoue des saisons entières pour savoir combien de **points** rapporte une
méthode, avant de la mettre dans le conseiller.

```bash
pip install -r simulateur/requirements.txt
python3 -m simulateur                                   # classement complet, ~1 min
python3 -m simulateur --saisons 2023-24 --methodes moteur popularite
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
- Une méthode entre dans le conseiller si elle bat le moteur **et** la
  popularité, avec un intervalle à 90 % au-dessus de zéro.
- `2025-26` est l'examen final, à passer une seule fois. Le programme la refuse
  sans `--examen-final`.

## Résultats du 25/12/2026

| Méthode | 2020-21 | 2021-22 | 2022-23 | 2023-24 | 2024-25 | Moyenne | Écart par journée contre la popularité (IC 90 %) |
|---|---|---|---|---|---|---|---|
| devin (triche : connaît l'avenir) | 4621 | 4773 | 4569 | 4657 | 4580 | 4640 | +62,6 (+59,6 ; +65,6) |
| **moteur actuel** | 2306 | 2228 | 2100 | 2337 | 2464 | **2287** | +0,3 (−1,7 ; +2,3) |
| **popularité** | 2193 | 2215 | 2337 | 2369 | 2263 | **2275** | référence |
| moteur avant A14 | 2242 | 2242 | 2062 | 2325 | 2471 | 2268 | −0,2 (−2,2 ; +1,8) |
| moyenne de la saison | 2149 | 2147 | 2161 | 2167 | 2294 | 2184 | −2,4 (−4,6 ; −0,3) |
| forme (5 journées) | 1976 | 1929 | 2087 | 1938 | 1946 | 1975 | −7,9 (−10,3 ; −5,4) |
| prix | 1469 | 1764 | 1673 | 1489 | 1821 | 1643 | −16,7 (−19,0 ; −14,5) |
| hasard | 1548 | 1224 | 1282 | 1372 | 1233 | 1332 | −25,0 (−27,5 ; −22,5) |

Repères humains, moyenne des mêmes saisons, estimés sur les historiques publics
de 200 à 400 managers par saison : top 10 000 ≈ 2578 points, top 100 000 ≈ 2484,
top 1 million ≈ 2285.

**À lire avec prudence.** Les archives ne disent pas qui était blessé. La
popularité le sait indirectement, puisque les managers vendent les blessés ; le
moteur, non. En vrai, le conseiller lit les blessures : il vaut sans doute un
peu mieux que cette note. La correction A14 rapporte +0,5 point par journée
(−0,8 ; +1,8), ce qui n'est pas prouvé.
