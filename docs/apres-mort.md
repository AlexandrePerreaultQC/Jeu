# Après la mort

Étape 4 de la feuille de route : « regarder la partie, statistiques, relancer vite ».

## Regarder la partie

- À l'écran de fin, « Regarder la partie » (touche V ou bouton) suit celui qui vous a éliminé s'il est debout, sinon le survivant le plus proche.
- Clic gauche ou flèche droite : suivant ; clic droit ou flèche gauche : précédent (par numéro). Molette : distance. V : retour aux résultats, puis de nouveau à la partie. R : nouvelle partie, sans confirmation.
- Si celui qu'on regarde tombe, on passe à son tueur, sinon au survivant le plus proche de l'endroit où il est tombé.
- En duo, tant que l'allié est debout, la caméra le suit d'office et l'on ne peut suivre que lui. L'équipe éliminée, on regarde qui l'on veut.
- V ne répond qu'une seconde après l'écran de fin : la touche sert aussi à bloquer.
- À la fin de la partie, l'écran de fin revient avec le gagnant.

Le serveur choisit (`src/game/spectate.gd`). Un joueur vivant n'obtient jamais la vue d'un autre : sa demande est ignorée. Un mort reçoit ce qui entoure le combattant qu'il suit, sa vie, son arme, son armure et ses éliminations. Le monde reste éveillé autour de celui-ci (`MatchSim.spectated`).

## Statistiques

Comptées par le serveur pour les 50 combattants (`Fighter.tally`), envoyées au joueur avec sa mort puis avec la fin de la partie.

Ajouter une statistique : une ligne dans `STATS` (`src/game/stats.gd`), dans l'ordre voulu à l'écran. Si un événement de la partie suffit (`event`, `who`, `flag`), c'est tout. Sinon, ajouter `Stats.add(combattant, "clé")` là où la chose arrive.

- « Dégâts » : la vie réellement perdue, brume comprise pour les dégâts reçus. Les coups donnés à une bête comptent dans les dégâts infligés.
- « Précision au tir » : flèches et carreaux qui ont touché un corps, même arrêtés par un bouclier. « — » sans tir.
- « Tirs à la tête » : flèches seulement, pas les coups de mêlée.
- « Objets ramassés » : un objet reçu en échange n'en fait pas partie.

## Records personnels

Hors ligne seulement, dans `user://records.json` : des nombres, rien qui désigne le joueur, aucun classement entre joueurs. Meilleur rang par mode, plus d'éliminations en une partie, victoires, parties jouées (`RECORDS` dans `src/game/records.gd`). « Nouveau record » quand un record existant est battu. Fichier absent ou abîmé : on repart de rien.

Une partie compte quand le sort de l'équipe est joué. Abandonnée avant (R de son vivant, ou pendant que l'allié se bat encore), elle ne compte pas. Les tests et les outils n'écrivent rien.

## Relancer vite

Dès que le sort de l'équipe est joué, la partie suivante (île, carte, serveur) se prépare dans un fil (`src/game/next_match.gd`). Si le mode ou la couronne changent, seul le serveur est refait sur la même île.

Mesures sur une machine à 4 cœurs, sans carte graphique, entre R et le début de la partie :

| | Avant | Partie préparée |
| --- | --- | --- |
| Sans affichage | 5,6 à 7,8 s | 2,3 à 3,3 s |
| Rendu logiciel (xvfb) | 5,8 à 6,3 s | 3,0 à 3,5 s |

Pendant la préparation (4 s après la mort), image sans affichage inchangée (médiane 6,9 ms, pire 12 ms) et environ 22 Mo de plus. Le reste du délai est la construction du décor (`island_view.build`), sur le fil principal.

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Qui l'on peut suivre, à qui l'on passe | `src/game/spectate.gd` |
| Touches, douceur de la caméra | constantes en tête de `src/player/spectator.gd` |
| Bandeau du combattant suivi | `src/ui/spectator_panel.gd` |
| Statistiques | `STATS` dans `src/game/stats.gd` |
| Disposition des statistiques (colonnes, tailles) | constantes de `src/ui/end_stats.gd` |
| Records | `RECORDS` dans `src/game/records.gd` |
| Délai avant V et le choix du mode | `END_DELAY` dans `src/ui/hud.gd` |

## Tests et images

`tests/end_test.gd` (écran de fin, spectateur, partie préparée) et `tests/stats_test.gd` (comptage, envoi, records, demandes du spectateur). `tools/capture_end.gd` produit les images `captures/fin_*.png`.
