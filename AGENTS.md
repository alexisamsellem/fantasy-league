# Conseiller Fantasy Premier League

**Un seul but : le plus de points possible, par saison et par journée.** Toute idée se juge en points, dans le simulateur. Ce qui n'en gagne pas est retiré.

## Selon la demande

- **Préparer une journée** (« prépare ma GW20 », joker, transferts, capitaine, « je fais quoi ce soir ») : suivre `.claude/skills/preparer-gw/SKILL.md`.
- **Améliorer le système, tester une idée** : lire `simulateur/README.md` en entier, puis « Déjà essayé » ci-dessous.
- **Un mail manquant ou faux** : lire `.github/workflows/conseiller-fpl.yml`, `fpl_advisor/envois.py` (quand) et `fpl_advisor/systeme.py` (quoi), puis le journal du dernier passage GitHub Actions. Les pannes passées sont dans `docs/anomalies-constatees.md`.

## Répondre au manager

Il n'est pas développeur et lit souvent sur téléphone, près d'une deadline.

- Français simple, heures de Paris, réponse en tête.
- **Une seule recommandation**, puis les gestes dans l'app, numérotés.
- Ce qui est estimé est dit estimé. Une erreur passée se corrige dès qu'elle est vue.

## Règles du dépôt

- **Le dépôt est public, ses rapports et journaux GitHub Actions aussi.** Équipe, ligues, identifiants, noms de managers : jamais dans un fichier versé, une pull request ou un nom de branche.
- La branche par défaut est `claude/decision-agent-reprise-ioqu8w`. Le robot y verse aussi : repartir de sa dernière version.
- Travailler en pull request brouillon. La fusion se fait sur accord explicite du manager : elle change ses mails.
- Le mail doit toujours partir. Toute nouveauté garde l'ancien calcul en secours.

## Vérifier

```bash
python3 -m pip install numpy scipy                      # le conseiller marche sans, le système non
python3 -m unittest discover -s tests
python3 -m unittest discover -s simulateur/tests -t .   # scikit-learn en plus
```

GitHub tourne en Python 3.11. Après un essai qui modifie une constante puis la remet, effacer les `__pycache__` : un cache périmé a déjà faussé un classement entier.

## Déjà essayé

| Idée | Résultat |
|---|---|
| Modèle « mélange » + politique simple (en service) | 2346 points par saison, contre 2149 pour l'ancienne règle |
| Jouer les jokers | environ +108 points par saison |
| Planifier cinq semaines d'un coup | +0,3 par journée, non prouvé, retiré |
| Savoir d'avance qui est absent | +0,2 : le banc compense déjà |
| Cotes des bookmakers pour les buts des clubs | pas mieux que le moteur corrigé |
| Boucle d'essais (branche `claude/peaceful-franklin-2rmufu`, `recherche/JOURNAL.md`) | candidat +36 par saison, **examen raté**, rien de branché |

Les saisons 2016-17 à 2019-20 et 2025-26 ont servi d'examen : elles ne peuvent plus prouver une nouveauté. Le seul juge neuf est la saison en cours, sur les prévisions de chaque joueur ; le total d'une équipe varie trop par chance (environ 126 points par saison).
