# La salle d'attente sur le grand bateau

Demande d'Alexandre (28 décembre) : un lobby où les joueurs se rejoignent, où l'on voit le personnage de chacun, sur un gros bateau (pas la barque du début) qui tourne autour de l'île, avec le décor de l'île derrière.

- Vaut pour les deux salles : « Trouver une partie » (le groupe) et « Héberger / Rejoindre » (16 joueurs). Les menus sont dans un cadre à gauche.
- Chacun porte sa tenue et son nom (le mien en doré) ; un changement de tenue se voit tout de suite chez les autres. Qui arrive sort de la cabine et rejoint sa place à pied ; qui part disparaît. La caméra recule quand le groupe grandit.
- Le pont ne montre que mon équipe (demande d'Alexandre, 28 décembre au soir), selon le mode choisi : seul en solo, à deux en duo, etc. (`team_ids()` de `room_client.gd` et `finder_client.gd`). Dans « Trouver une partie », tout le groupe se voit tant que la recherche n'est pas lancée, puis la liste ne nomme que l'équipe et compte les autres. Dans une salle d'amis, la liste écrite garde tout le monde, avec le numéro d'équipe.
- Tout est chez le joueur : le serveur envoyait déjà les noms et les tenues. Aucun message nouveau, même protocole.
- L'île derrière est une vraie île, mais pas celle de la partie qui vient (son numéro reste secret jusqu'au départ). Après une partie, c'est l'île où l'on vient de jouer.
- Bâtir l'île fige l'image un moment, derrière l'écran « Le navire prend la mer… ». Elle est libérée dès que la partie se prépare.
- `-- --sans-navire` garde le fond uni. Dans le code, l'option est `main.gd` `sail_lobby`, coupée par défaut pour les tests et les outils.

| Pour changer | Fichier |
| --- | --- |
| Vitesse, distance à la côte, places, caméra, heure, couleurs, marins | `src/view/voyage/voyage_settings.gd` |
| Route autour de l'île | `src/view/voyage/voyage_route.gd` |
| Navire, sillage, fanaux | `src/view/voyage/ship_view.gd` ; modèle : `tools/blender/navire.py` |
| Personnages et noms | `src/view/voyage/crew_view.gd` |
| Cadre des menus | `src/ui/lobby_screen.gd` (`DOCK_…`), `src/ui/finder_screen.gd` |
| Quand on embarque et débarque | `src/main.gd` (`_update_voyage`, `_leave_voyage`) |

Test : `tests/voyage_test.gd`. Images : `tools/capture_voyage.gd`.
