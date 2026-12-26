Scripts de tri hors jeu de la vague 2 (prévisions). Bruts, à lancer depuis la racine, dans l'ordre :
`python3 -m recherche.labo_vague2 preparer`, puis `tt.py` (signaux de titulaire), `compv.py` (modèles de la base, un par un).
Ensuite `lot1` à `lot5` et `hist` apprennent les variantes, `ev1` à `ev4` et `large` les mesurent.
`BRUIT_JUGE=1` : bruit de 5 % comme au juge, à préférer. Sans lui, le bruit de 12 % trompe (voir le rapport).
`rejuge.py nom…` mesure de nouveau une prévision déjà gardée. `verif.py` compare un essai au labo.
