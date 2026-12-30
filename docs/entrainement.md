# Entraînement

Étape 4 de la feuille de route : une courte zone d'entraînement, hors ligne seulement.

## En jeu

- Toujours facultatif. Écran de départ : « Tutoriel (2 minutes) » (touche 3) et « Entraînement complet » (touche 4). Au tout premier lancement, le tutoriel est mis en avant (mémoire : `user://entrainement.json`) ; « JOUER » reste libre. L'écran de fin d'une partie ne propose que l'entraînement complet (touche 3). Ligne de commande : `--tutoriel`, `--training`.
- La vraie île, la vraie simulation et les vraies règles, près d'un village côtier. Aucun autre joueur ; la brume ne touche personne, les portes restent fermées, le ciel reste celui du matin, la partie ne finit pas. À bout de vie, on se relève au départ et la leçon reprend, les buts déjà atteints restant acquis (pendant l'affichage de la réussite ou sur l'écran de fin, la chute ne relance rien).
- La leçon se remet en place, avec un mot, quand elle ne peut plus se finir : on est recherché (sauf si c'est son but), un personnage est mort ou le marchand a pris peur, un objet nécessaire a disparu.
- Parade : la garde doit avoir été baissée, puis levée juste avant l'impact. Appuyer 0,25 à 0,30 s après le début du coup de hache pare.
- Clavier : N passer, P leçon précédente, R recommencer, Retour arrière : menu. Les mêmes sont en boutons (Échap libère la souris).
- À la fin : boutons Solo et Duo (1 et 2), revoir la dernière leçon, menu ; après le tutoriel, aussi l'entraînement complet (3). Revenir à une leçon reprend la souris.
- Rien ne compte pour les records, les défis ni la couronne.

## Les leçons

Bouger et courir, attaquer, bloquer et parer, rouler, tirer à l'arc, changer d'arme, se soigner, ouvrir un coffre, monter à cheval, échanger avec un marchand, se cacher, voler sans être vu, semer un garde.

## Les parcours

`COURSES` dans `src/training/lessons.gd`. Complet : les treize leçons ci-dessus. Tutoriel : bouger, attaquer, bloquer (deux coups, sans la parade : champ `changes`), se soigner, ouvrir un coffre, puis une carte sur le but de la partie (`CARDS`, sans but à atteindre, passée avec la touche « suivante »).

## Ajouter, retirer ou déplacer une leçon

Une entrée de `LESSONS` dans `src/training/lessons.gd` (les champs y sont décrits), et sa clé dans les parcours qui la jouent : la liste `lessons` d'un parcours donne l'ordre du jeu.

Si la leçon dépend d'un objet que le joueur peut jeter ou consommer, le nommer dans `needs`. Si être recherché en fait partie, `wanted_ok`.

Conditions disponibles pour `goals` (`[condition, combien, libellé]`) :

| Condition | Compte |
| --- | --- |
| `reach` | le repère `point` est rejoint |
| `run` | secondes de course |
| `hit` | coups portés à l'adversaire d'exercice (`dummy`) |
| `shot` | flèches qui le touchent |
| `block`, `parry` | coups gardés, parades |
| `roll`, `swap` | roulades, changements d'arme |
| `heal` | soins terminés |
| `open` | le coffre d'exercice (`chest`) est ouvert |
| `gallop` | secondes au galop |
| `trade` | échanges conclus |
| `hide` | secondes accroupi et caché |
| `steal` | l'objet `loot` pris sans être repéré |
| `escape` | secondes hors de portée du garde (`villager`) après le vol |

Une condition nouvelle : un cas de plus dans `_measure()` de `src/training/course.gd`.
Le joueur simulé de `tests/training_test.gd` doit aussi savoir jouer la nouvelle leçon (méthode `_play_<key>`).

## Réglages

Tous dans `src/training/lessons.gd` : équipement de départ (`GEAR`), place de départ (`STATION`), durée d'affichage de la réussite (`HOLD`), rythme et force de l'adversaire (`SPAR_*`), vitesse du galop, distance pour semer le garde. Vitesse et force du milicien : dans sa leçon (`villager`). Heure, brume : `src/training/training_sim.gd`. Choix du terrain : `src/training/arena.gd`.

## Étal ouvert (aussi en vraie partie)

Tant que l'étal d'un marchand est ouvert, un clic ne frappe pas (`_read_keyboard` dans `src/player/player.gd`) : on croirait cliquer sur l'offre. T le referme aussitôt et le clic suivant frappe. La garde reste possible, et un arc déjà bandé le reste. Un clic commencé sur l'étal reste sans effet jusqu'à son relâchement.

## Code

| Fichier | Rôle |
| --- | --- |
| `src/training/training_server.gd`, `training_sim.gd` | la partie : `MatchServer` et `MatchSim`, quelques points remplacés |
| `src/training/course.gd`, `lessons.gd` | déroulement et données |
| `src/training/dummy_director.gd` | l'adversaire d'exercice (intentions seulement) |
| `DUMMY_BODY` dans `lessons.gd` | son corps, l'homme de paille ([modeles.md](modeles.md)) |
| `src/training/arena.gd` | le lieu |
| `src/ui/training_panel.gd` | panneau, repère, fin |

Images : `tools/capture_training.gd` (`captures/entrainement_*.png`) ; le mannequin seul : `-- --mannequin`.
