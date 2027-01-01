# fantasy-league — conseiller FPL Classic (V0)

Agent de décision Fantasy Premier League en mode **conseiller** : lecture seule,
données publiques gratuites, validation humaine de toute décision. Objectif :
le plus de points possible, par saison et par journée.
Le cadrage complet est dans `dossier-conception-agent-fpl.md`.

## Le rituel avant chaque deadline (5 minutes)

```bash
# 0. Une seule fois : configuration locale (jamais commitée)
cp config.example.json config.local.json
$EDITOR config.local.json    # REMPLACER les deux 0 par tes vrais identifiants
pip install duckdb           # seule dépendance optionnelle

# 1. Avant chaque deadline (idéalement après les conférences de presse) :
python3 -m unittest discover -s tests && python3 -m fpl_advisor run
```

Le `cp` copie un gabarit rempli de zéros : il faut l'**éditer**. Laissé tel
quel, il est refusé avec un message explicite plutôt que de lancer une collecte
de 404. Où trouver `team_id` et les identifiants de ligue :
`docs/guide-j0.md`, sections 2 et 3 — les deux se lisent dans les URLs de
`fantasy.premierleague.com`. Prérequis : Python 3.9+, aucune dépendance
obligatoire.

**Plusieurs mini-ligues peuvent compter à la fois** : `league_ids` accepte une
liste. Elles ne sont jamais moyennées — chacune garde son classement, sa
lecture de position et son exposition, et le rapport nomme les joueurs sur
lesquels les ligues ne disent pas la même chose. La forme ancienne
`"league_id": 123` reste acceptée.

```json
{ "team_id": 1234567, "league_ids": [1111111, 2222222] }
```

`run` collecte les données publiques FPL (snapshot immuable horodaté sous
`data/snapshots/`), met à jour `data/fpl.duckdb`, puis écrit la recommandation
dans `data/reports/GW<n>-recommandation-<horodatage>.md` : contrôle qualité,
XI, banc ordonné, capitaine + vice (règle FPL exacte), stabilité des décisions
entre scénarios, transférer vs conserver, projections, incertitude,
hypothèses, déclencheurs de révision, exposition des rivaux (picks publics de
la dernière GW close uniquement).

**Le rapport commence par un verdict en trois états.** Si un contrôle bloque —
deadline dépassée, collecte de plus de 72 heures, joueur de l'effectif absent
du contrat, capitaine implausible, décision qui change selon le jeu de priors —
les décisions restent calculées pour le diagnostic mais le rapport les appelle
**décision technique**, jamais recommandation. La liste complète des contrôles
est dans `docs/architecture.md`.

**Lancer le conseiller avant de transférer dans l'app.** L'API publique ne rend
l'effectif que pour la dernière GW close : un transfert déjà effectué pour la GW
visée rend le rapport caduc. Le contrôle `effectif_a_jour` ne peut bloquer
que les mouvements déjà visibles. Si tu as déjà transféré, ignore le conseil.
Après un Free Hit, l'ancien calcul reste bloqué tant que les derniers picks
publics correspondent à l’effectif temporaire ; le nouveau système, lui, repart
de l'équipe d'avant.

Le scan hebdomadaire compare tous les échanges un pour un sur le meilleur
XI des trois prochaines journées. Il exclut le bonus du brassard et les
remplacements automatiques du gain de transfert. Le brassard est optimisé
sur le XI retenu. Tous les capitaines sont éligibles. L'ordre du banc utilise
les points conditionnels à une apparition sous hypothèse d'indépendance.
L'exposition locale se fonde sur les multiplicateurs publics de la dernière
journée. Les seuils de ligue restent des hypothèses, sans effet sur le calcul
du XI ni sur les transferts.

Avant la 3ᵉ journée jouée, ajouter `--with-history` une fois : sans les saisons
passées, rien ne distingue deux joueurs d'un même poste et le contrôle
`couverture_donnees` bloque. Compter un GET public par joueur en plus —
~36 s pour 600 joueurs depuis une connexion domestique, mesuré le 22/08/2026,
mais le coût dépend entièrement du réseau. Détail : `docs/contrat-de-donnees.md`.

Un flag de blessure tombe après la collecte ? Relancer la même commande :
chaque exécution repart des données fraîches sans écraser les snapshots
précédents. C'est aussi ce que mesure le contrôle `fraicheur_snapshot` : la
date de connaissance des données vient du manifeste du snapshot, pas de
l'heure à laquelle le rapport est produit.

Autres commandes : `collect` (collecte seule), `advise` (décision de la semaine
depuis le dernier snapshot), `demo` (bout-en-bout sur données 100 %
synthétiques, aucun réseau requis), `initial-squad` (effectif initial, section
suivante), `audit-effectif` et `freeze` (sections ci-dessous).
`--freeze-projections FICHIER` fonctionne aussi sur `advise` et `run` : il
écrit la trace auditable des projections utilisées, sans aucune donnée
personnelle.

## Préparer une journée avec un agent

« Prépare ma GW20 » suffit : `AGENTS.md` donne les règles et
`.claude/skills/preparer-gw/SKILL.md` la marche à suivre. Le calcul est fait par
`scripts/preparer_gw.py --manager <numéro>`, qui lit l'équipe dans l'API publique
et compare jokers et transferts en une page.

## Mesurer une idée avant de l'adopter

`simulateur/` rejoue six saisons passées et note chaque méthode en points :
`python3 -m simulateur`. Il demande `numpy` et `scipy`, le conseiller non.
Résultats et mode d'emploi : `simulateur/README.md`.

## Le faire tourner tout seul (GitHub Actions)

`.github/workflows/conseiller-fpl.yml` remplace la machine du manager. Il
passe toutes les heures, mais un portier (`scripts/envois.py`, une seule
requête) l'arrête aussitôt tant qu'aucun mail n'est dû. Trois mails par
journée, au plus :

1. **le mail de décision**, au premier passage qui tombe dans sa fenêtre :
   elle s'ouvre 16 h avant la deadline (vendredi 3 h 30 pour une deadline du
   vendredi 19 h 30), ou la veille à 20 h pour une deadline du samedi (midi ou
   14 h 30), selon ce qui est le plus tôt. C'est l'ouverture d'une fenêtre, pas
   une heure fixe : GitHub ne lance en réalité que 3 à 4 passages par jour (voir
   plus bas) ;
2. **le rappel**, 2 h 30 avant — vendredi 17 h. Le moteur recalcule, et le
   mail ne part QUE si un joueur conseillé s'est blessé entre-temps. Il s'ouvre
   alors sur « ça a changé depuis le premier mail ». **Ne pas compter dessus :**
   GitHub n'est passé à temps que pour 6 des 16 journées GW3 à GW18 ;
3. **le bilan**, une fois la journée jouée et les points validés par FPL : le
   score face à la moyenne, le brassard face au meilleur choix possible, le
   transfert, le banc, le prévu face au réel, les classements, et la note du
   moteur (calibration, versée sous `calibrations/`).

Pourquoi une fenêtre de 16 h plutôt qu'un cron à heure fixe : le planificateur
de GitHub est réglé ici sur un passage par heure et en lance 3 à 4 par jour, espacés
de 5 h en médiane et jusqu'à 21 h (366 passages mesurés, 28/08 au 01/12/2026). C'est
l'heure réelle du passage, comparée à la deadline, qui décide ; un journal des
envois (dans le cache d'Actions, jamais dans Git) empêche qu'un mail reparte.
Mesuré sur cet historique, pour les deadlines du soir à 19 h 30 : l'ancien horaire
(mail dû à 12 h) en ratait 3 sur 93, la fenêtre de 16 h aucune, et le mail arrive
avec un préavis médian de 9 h au lieu de 5 h. Les deadlines du samedi ne changent
pas. Pour un envoi à heure exacte, il faudrait un déclencheur externe (voir
`docs/anomalies-constatees.md`, A13).

**À partir de la GW18, le mail suit le nouveau système** (`fpl_advisor/systeme.py`) :
un modèle entraîné sur cinq saisons, qui décide les transferts, le capitaine et
le joker de la semaine. Il a réussi son examen sur une saison jamais vue (2275
points contre 1978 pour l'ancienne règle, voir `simulateur/README.md`). Le mail
part avant tout enregistrement dans le dépôt : une panne de GitHub à cette étape
ne le bloque pas.
L'ancien calcul reste affiché dessous jusqu'à la GW20, et part en pièce jointe.
Si le nouveau système échoue, le mail de l'ancien calcul part à sa place. Le
rappel ne change le conseil que si un joueur conseillé s'est blessé entre-temps.
Après un Free Hit, il repart de l'équipe d'avant au lieu de se bloquer.

Le mail de l'ancien calcul est court : la décision en tête, puis POURQUOI, dans l'ordre —
quel fait a produit quelle conséquence. Le rapport Markdown complet (douze
contrôles, projections joueur par joueur, trois scénarios) part en pièce
jointe : le mail décide, les pièces jointes prouvent. HTML et texte sont
produits ensemble, et un test vérifie qu'ils portent la même équipe — un client
qui n'affiche que le texte ne doit pas recevoir une autre décision.

Aucune donnée personnelle n'entre dans Git : les rapports partent seulement en
pièce jointe, jamais en commit ni en artefact GitHub. Les journaux GitHub Actions
sont publics avec le dépôt : ils ne nomment ni joueur conseillé ni score.

Secrets à créer dans **Settings → Secrets and variables → Actions** :

| Secret | Contenu |
|---|---|
| `FPL_TEAM_ID` | les chiffres de l'URL `/entry/<id>/` |
| `FPL_LEAGUE_IDS` | les ligues séparées par des virgules : `1111111,2222222` |
| `SMTP_UTILISATEUR` | l'adresse d'envoi |
| `SMTP_MOTDEPASSE` | un **mot de passe d'application** Gmail, jamais celui du compte |
| `MAIL_DESTINATAIRE` | facultatif ; par défaut `SMTP_UTILISATEUR` |

**Un déclencheur `schedule` ne s'exécute que depuis la branche par défaut du
dépôt.** Tant que ce fichier n'y est pas, seul le bouton « Run workflow »
(`workflow_dispatch`) fonctionne.

## Audit d'effectif : où le modèle diverge de mon équipe

```bash
python3 -m fpl_advisor collect --with-history     # snapshot frais
python3 -m fpl_advisor audit-effectif             # rapport d'audit
python3 -m fpl_advisor audit-effectif --semaines 6   # chemin plus long
```

L'audit reconstruit les 15 joueurs que le moteur achèterait aujourd'hui **à la
valeur d'équipe du manager**, les compare à l'effectif détenu, chiffre l'écart
sur 4 GW et propose un chemin d'un transfert gratuit par semaine. Le rapport
part sous `data/reports/GW<n>-audit-effectif-<horodatage>.md`.

Trois choses à savoir avant de le lire :

- **Ce n'est pas un plan.** Rebâtir de zéro suppose quinze transferts
  simultanés, c'est-à-dire un wildcard. L'audit dit *où* le modèle diverge, pas
  quoi faire cette semaine — la décision de la semaine reste `run`/`advise`.
- **L'écart est un minorant.** L'optimiseur est une montée locale ; il s'arrête
  au premier sommet. Un écart nul dit « le moteur n'a pas trouvé mieux », pas
  « il n'y a rien de mieux » (voir `docs/anomalies-constatees.md`, A5).
- **Cet audit de reconstruction utilise les prix affichés** pour les deux
  équipes. Vérifier le prix de vente réel dans l'application.

La porte qualité de l'audit est celle de la semaine moins un contrôle :
`deadline_actionnable` n'est pas vérifiée, parce qu'un audit reste vrai après
17h30. La fraîcheur du snapshot, elle, est bien contrôlée.

## Figer les projections sans identifiants

```bash
python3 -m fpl_advisor freeze --with-history     --freeze-projections projections-figees/projections-GW2.json.gz
```

`freeze` écrit la trace point-in-time des projections **sans config, sans
team ID et sans effectif** : le contrat est public par construction. C'est ce
qui permet de figer avant une deadline depuis n'importe quelle machine, et de
verser le fichier au dépôt — un chemin en `.gz` est compressé à la volée
(~180 ko au lieu de 1,8 Mo). `--from-snapshot DOSSIER` réutilise un snapshot
déjà collecté au lieu d'en refaire un.

Les figeages conservés sont sous `projections-figees/` : `projections-GW<n>` pour
l'ancien moteur, `modele-GW<n>` pour le modèle des mails. Ils ne contiennent
aucune donnée personnelle et sont l'entrée obligatoire de `calibrate`.

## Avant la GW1 : construire l'effectif initial

```bash
python3 -m fpl_advisor initial-squad --with-history   # recommandé (voir plus bas)
python3 -m fpl_advisor initial-squad                  # sans les saisons passées
python3 -m fpl_advisor initial-bench                  # banc d'essai vs baseline publique
python3 -m fpl_advisor initial-squad --demo           # synthétique, hors ligne
```

Aucune configuration requise — ni team ID ni ligue : ce mode ne collecte que
des données publiques (bootstrap, calendrier, historique live s'il existe).
Il construit un effectif de 15 joueurs sous les contraintes FPL exactes —
budget 100,0 M£, 2 GB / 5 DEF / 5 MIL / 3 ATT, 3 joueurs maximum par club —
en optimisant une équipe statique (aucun transfert) sur les 4 premières GW à
venir : pour chaque GW, meilleur XI possible + bonus exact du brassard.
Optimisation par montée locale (échanges un-pour-un depuis l'effectif le
moins cher) : optimum local documenté, pas d'optimum global garanti.

Le rapport (`data/reports/GW<n>-effectif-initial-<horodatage>.md`) suit le
même format que le mode hebdomadaire : effectif complet avec EP par GW, XI,
banc ordonné, capitaine + vice (règle FPL exacte), projections, incertitude,
hypothèses [H], déclencheurs de révision, limites. Il ne contient aucune
donnée personnelle. Il ajoute deux sections propres à ce mode :

- **Trois scénarios et stabilité** : les projections sont recalculées sous un
  jeu de priors prudent, central et favorable, et un effectif complet est
  ré-optimisé sous chacun. Le rapport affiche l'amplitude entre scénarios et le
  recouvrement du top 15 ; en dessous de 12 joueurs communs sur 15, l'effectif
  est explicitement déclaré **instable** — une option parmi plusieurs, pas une
  recommandation ferme.
- **Provenance des données** : chaque source du contrat est listée présente ou
  absente, avec ce qui se dégrade sans elle.

`--with-history` ajoute un GET public par joueur (`element-summary`) pour
récupérer les saisons passées. C'est long, et c'est **la** donnée qui rend un
classement de pré-saison défendable : sans elle, les priors sont plats par
poste et le rapport le signale en confiance « faible ». Détail complet dans
`docs/contrat-de-donnees.md`.

## Mesurer la calibration — le seul juge du système

Un effectif qui marque beaucoup peut n'être que chanceux. Des probabilités bien
calibrées, elles, se vérifient : quand le moteur dit « 60 % », il faut
qu'environ 60 % de ces joueurs jouent vraiment 60 minutes.

Le protocole tient en deux commandes, séparées par les matchs :

```bash
# AVANT la deadline — fige les prédictions
python3 -m fpl_advisor run --freeze-projections data/projections-GW2.json

# APRÈS les matchs — recollecte, puis note les prédictions figées
python3 -m fpl_advisor run
python3 -m fpl_advisor calibrate --from-projections data/projections-GW2.json
```

Le figeage préalable n'est pas une commodité, c'est ce qui rend la mesure
valide : rejouer le moteur après coup sur les données d'après coup ne mesure
rien. `calibrate` refuse d'ailleurs de tourner sans `--from-projections`.

Le rapport (`data/reports/GW<n>-calibration-<horodatage>.md`, sans aucune donnée
personnelle) donne, pour `P(60+)` et `P(jouer)` :

- le **score de Brier**, et surtout le **score de compétence** contre une
  référence explicite — annoncer le taux de base à tout le monde. **Un score
  négatif signifie que le moteur fait pire que ne rien savoir** ;
- un **tableau de fiabilité** par tranche de probabilité, qui dit *où* le moteur
  se trompe : trop confiant sur les titulaires, trop prudent sur les remplaçants ;
- le décompte des exclus — joueurs sans match cette GW, joueurs absents des
  données observées — jamais comptés comme des absences.

Une journée ne démontre rien : elle peut seulement révéler un défaut grossier.
Et aucun paramètre ne doit être ajusté sur un seul résultat.

### Ce que valent ces projections

La couche de projection rétrécit chaque estimation vers un prior explicite
plutôt que de faire confiance aux petits échantillons : minutes fondées sur les
titularisations observées et la saison précédente (jamais 0 % ni 100 % pour un
joueur disponible), xG/xA rétrécis en continu sans seuil de bascule, hiérarchie
offensive tirée du poste et du rôle sur coups de pied arrêtés plutôt que du
prix, force offensive du club comptée une seule fois, bonus rapporté aux
minutes réellement jouées, DEFCON rétréci vers un prior de poste.

Aucune de ces valeurs de prior n'est calibrée : ce sont des ordres de grandeur
posés avant observation (`[H, NON CALIBRÉ]` dans `fpl_advisor/forecasting/priors.py`). Le
moteur est explicite sur ses sources ; il n'est pas démontré juste. La preuve
attendue vient du banc d'essai.

### Banc d'essai contre une baseline publique

`initial-bench` fige, depuis le même snapshot et avec le même optimiseur, deux
effectifs légaux : celui des projections internes cumulées sur GW1→GW4, et
celui d'une baseline publique naïve (champ officiel `ep_next`, ou repli
déterministe `selected_by_percent` défini à l'avance). Le fichier
`data/reports/GW<n>-banc-essai-initial.json` contient les deux effectifs, les
décisions figées par GW et le protocole de comparaison arrêté **avant** tout
résultat : score cumulé, score hors bonus de capitaine, joueurs à 0 minute et
calibration de `P(60+)` (score de Brier + tableau de fiabilité). C'est cette
dernière métrique qui juge le système, pas l'écart de score sur quatre GW.

## Comment le code est organisé

Trois métiers séparés, dans ce sens et jamais l'inverse :

```
données → forecasting → contrat de projections → evaluation → optimization → rapport
```

- **`fpl_advisor/forecasting/`** — *prévoir les points*. Le seul endroit qui
  transforme des données joueurs et équipes en points espérés (minutes, taux
  offensifs, adversité, bonus, DEFCON, scénarios).
- **`fpl_advisor/evaluation/`** — *vérifier les prévisions*. Rend un verdict
  déterministe — accepté, avertissement ou bloqué — et fournit la baseline
  publique et la mesure de stabilité. Ne choisit aucun joueur.
- **`fpl_advisor/optimization/`** — *optimiser l'équipe*. XI, banc, brassard,
  transferts, effectif initial. Ne lit jamais le snapshot, ne recalcule jamais
  une prévision, ne juge jamais leur crédibilité.

Le conseil des mails ne passe pas par là : `fpl_advisor/systeme.py` réunit le
modèle et la politique de `simulateur/`.

Entre les deux premiers passe un **contrat de projections** sérialisable : on
peut le figer sur disque et rejouer l'optimisation sans snapshot ni recalcul.

```bash
python3 -m fpl_advisor initial-squad --demo --freeze-projections projections.json
python3 -m fpl_advisor initial-squad --from-projections projections.json
```

Les deux modes empruntent ce chemin : `initial.py` construit un effectif de
zéro avant la GW1, `weekly.py` décide quoi faire chaque semaine de l'effectif
détenu. Si le contrôle qualité **bloque**, le résultat est quand même calculé
pour le diagnostic, mais le rapport l'appelle « candidat technique » (effectif)
ou « décision technique » (semaine), jamais « recommandation ». Détail
complet : `docs/architecture.md`.

## Où trouver team_id et league_id

Voir `docs/guide-j0.md` (section 2 et 3) : les deux se lisent dans les URLs de
`fantasy.premierleague.com` une fois connecté. Le protocole J0
(`scripts/j0_verification.py`) vérifie les règles du jeu à la source officielle
avant de faire confiance au barème codé dans `fpl_advisor/scoring.py`.

## Données personnelles et sécurité

Tout ce qui contient team ID, ID de ligue, noms de managers ou snapshots réels
vit sous `data/` et `config.local.json` — ignorés par Git (`.gitignore`).
Aucune interaction avec FPL n'est authentifiée : GET publics uniquement, aucun
cookie, aucune écriture côté FPL.

## Limites de l'ancien calcul (V0)

Pas de cotes de bookmakers, pas de corrélations entre joueurs, pas de
simulation de duel de mini-ligue, pas de hits ; chips : vérification du timing seulement (A12) ;
un transfert gratuit supposé. Le nouveau système compte les transferts gratuits,
joue les jokers et propose parfois un transfert payant. Le scan hebdomadaire utilise le coût du
dernier achat public permanent, ou le prix initial pour un joueur détenu
depuis la GW1 si l'historique est complet. Sinon, le prix affiché est une
borne haute. Vérifier le budget avant d'agir. En début de saison, les
historiques sont courts et les priors grossiers : le premier juge du système
est la calibration des minutes (section 12 du dossier), pas le score d'une
semaine. Les durcissements reportés sont listés dans `docs/backlog-v0.md`.

## Tests

```bash
python3 -m unittest discover -s tests
```

Hors ligne, sans dépendance : contraintes du XI vérifiées contre une recherche
exhaustive, formule du brassard, modèle de minutes, seuil de transfert,
EO locale (capitaine double), bout-en-bout complet sur le jeu synthétique,
plus les tests du protocole J0 (snapshots immuables, trace probante), ceux du
mode effectif initial (quotas, budget, limite de club, optimum local, rapport,
CLI sans config), ceux du mode hebdomadaire (décision passée par le contrat,
égalité chiffre à chiffre avec le chemin historique, deadline dépassée,
collecte périmée, joueur illisible, désaccord entre scénarios), les
régressions de la couche de projection (prix compté deux
fois, certitude excessive après une apparition, petit échantillon offensif non
rétréci, DEFCON binaire, présélection dominée par la GW1, instabilité non
détectée) et le test d'acceptation du banc d'essai.

Ces tests démontrent des invariants sur des données synthétiques. Ils ne
démontrent **pas** que les projections sont bonnes : cela demande quatre GW
réellement jouées et se mesure avec `initial-bench`.
