# Arrivée en barque avec choix de la plage

Demande du joueur : ne plus se retrouver à dix au même endroit à se frapper à coups de poing.

- Avant la partie, la carte s'affiche : chacun vise la plage de son choix (libre, sans réservation). Chaque plage montre combien la visent ; on voit les choix de son équipe.
- 45 s pour choisir ; dès que les 50 ont choisi, le décompte tombe à 5 s. Les bots se décident à des moments étalés (3 à 26 s), avec des tempéraments : foncer là où l'on se bouscule, au hasard, ou à l'écart. Les alliés bots suivent leur joueur. Sans choix : plage au hasard. Sur le serveur de recherche (rien ne doit distinguer un bot) : chaque bot choisit à son propre moment, un allié bot rejoint son joueur une seule fois après 2 à 10 s, et la traversée dure toujours 6 s, sans bouton pour la passer.
- La barque accoste (6 s, passable : la partie commence quand tous les joueurs l'ont passée, ou au bout des 6 s).
- Notre navire, celui de la salle d'attente, attend au large de la plage. Une fois débarqué, le passeur y ramène la barque (une minute environ), puis le navire reprend sa route et disparaît au loin. Apparence seule : chacun ne voit que le sien, et rien ne s'y heurte.
- Les équipes sont posées le long de la côte, sur les départs de l'île (chacun a son butin proche), à bonne distance les unes des autres ; les équipes avec un joueur sont servies les premières. Une plage pleine déborde sur la côte voisine. Chaque joueur a à côté de lui son coffre, que lui seul ouvre, avec le départ choisi pendant le choix de la plage (`src/game/departures.gd`, bouton en haut à gauche). Les bots d'une équipe partagent un coffre d'arme de base.
- Souris, clavier (flèches ou 1 à 8, Espace pour passer) et manette.
- La simulation n'avance pas pendant ce temps ; l'hôte seul juge. Pas à l'entraînement. `-- --sans-barque` la coupe (jeu et serveurs) ; dans le code, l'option est `MatchServer.beach_choice`, coupée par défaut (tests, outils, parties de bots).

| Pour changer | Fichier |
| --- | --- |
| Durées, plages, écarts, coffre, bots | `src/game/landing_rules.gd` |
| Déroulement du choix | `src/game/landing.gd` |
| Plages et étalement | `src/game/beaches.gd` |
| Navire au large, retour de la barque | `src/view/voyage/offing.gd`, réglages dans `src/view/voyage/voyage_settings.gd` |
| Écran de choix, barque | `src/ui/landing_screen.gd`, `src/view/landing_view.gd` |

Tests : `tests/landing_test.gd`. Images : `tools/capture_landing.gd`.
