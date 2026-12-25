# Examen final sur 2025-26 — règle écrite AVANT de regarder

**Candidat** : modèle « mélange » entraîné sur 2020-21 à 2024-25, politique
« simple », jokers au calendrier. Aucun réglage ne changera après l'examen.

**Adversaires** : `moteur/mails` (la règle actuelle des mails) et `popularite`.
L'ancien moteur reçoit les données de contribution défensive de la saison ; le
candidat, lui, ne les connaît pas.

**Commande** : `python3 -m simulateur --saisons 2025-26 --examen-final
--methodes melange moteur popularite --politiques simple mails --parties 6
--reference moteur/mails`

**Réussi si, à la fois :**
1. le candidat fait plus de points que `moteur/mails` sur la saison ;
2. il fait plus de points que `popularite` ;
3. sur les six saisons réunies, l'intervalle à 90 % de son avance reste
   au-dessus de zéro contre les deux.

**Sinon** : rien n'est branché sur les mails.

Une saison seule reste soumise à la chance : c'est pourquoi le point 3 compte
les six. L'examen ne se passe qu'une fois. Vu avant : seulement les noms de
colonnes, le nombre de lignes et les doublons de l'archive.

## Résultat
À remplir après l'examen, quel qu'il soit.
