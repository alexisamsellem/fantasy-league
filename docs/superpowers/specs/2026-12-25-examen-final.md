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
**Réussi, passé une seule fois le 25/12/2026.** Moyenne de 6 parties.

| Méthode | 2025-26 | Six saisons, moyenne | Avance du candidat par journée, six saisons (IC 90 %) |
|---|---|---|---|
| **candidat (mélange, simple)** | **2275** | **2346** | |
| popularité | 2097 | 2238 | +2,8 (+1,3 ; +4,4) |
| mails actuels (`moteur/mails`) | 1978 | 2149 | +5,2 (+3,7 ; +6,7) |

1. 2275 > 1978 : oui. 2. 2275 > 2097 : oui. 3. Les deux intervalles sont
au-dessus de zéro : oui.

Le candidat perd une saison sur six contre chacun (2024-25). La saison 2025-26
a maintenant été vue : elle ne peut plus servir d'examen.

**Réserve ajoutée le 01/01/2027.** Le calendrier final était connu dès août pour
toutes les méthodes. Journées doubles annoncées 4 journées avant, l'avance sur
les anciens mails passe de +5,2 à +3,9 par journée (+2,5 ; +5,5) : toujours
réussi, mais moins large. Détail : `simulateur/README.md`.
