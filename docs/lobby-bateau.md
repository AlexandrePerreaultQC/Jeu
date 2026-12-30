# La salle d'attente sur le grand bateau

Demande d'Alexandre (28 décembre) : un lobby où les joueurs se rejoignent, où l'on voit le personnage de chacun, sur un gros bateau (pas la barque du début) qui tourne autour de l'île, avec le décor de l'île derrière.

- Vaut pour les deux salles : « Trouver une partie » (le groupe) et « Héberger / Rejoindre » (16 joueurs). Les menus sont dans un cadre à gauche.
- Chacun porte sa tenue et son nom (le mien en doré) ; un changement de tenue se voit tout de suite chez les autres. Qui arrive sort de la cabine et rejoint sa place à pied ; qui part disparaît. La caméra recule quand le groupe grandit.
- Le pont ne montre que mon équipe (demande d'Alexandre, 28 décembre au soir), selon le mode choisi : seul en solo, à deux en duo, etc. (`team_ids()` de `room_client.gd` et `finder_client.gd`). Dans « Trouver une partie », tout le groupe se voit tant que la recherche n'est pas lancée, puis la liste ne nomme que l'équipe et compte les autres. Dans une salle d'amis, la liste écrite garde tout le monde, avec le numéro d'équipe.
- Tout est chez le joueur : le serveur envoyait déjà les noms et les tenues. Seul ajout : l'île annoncée, ci-dessous.
- L'île derrière est celle de la prochaine partie (demande d'Alexandre, 29 décembre : la générer pendant l'attente). La salle annonce son numéro et sa taille (`isle` dans le message `lobby`, `src/net/isle.gd`) ; chacun la génère dans un fil, le navire en fait le tour, et la partie reprend l'île et sa vue déjà bâties. Au lancement, il ne reste à l'hôte qu'à créer la partie. Le butin, tiré d'un numéro secret, n'est pas annoncé.
- Après une partie, le navire part de l'île où l'on vient de jouer, puis met le cap sur la suivante dès qu'elle est prête. À l'accueil de « Trouver une partie », aucune partie n'est encore connue : l'île est au hasard.
- Serveur de recherche : l'île d'une salle se génère pendant qu'elle se remplit. Celle d'une salle quittée avant de jouer sert à la suivante, pour qu'ouvrir et quitter des salles en boucle ne coûte rien.
- Champ ajouté sans changer le protocole : un ancien serveur ne l'envoie pas, un ancien jeu l'ignore, et l'île se génère alors au lancement comme avant.
- Le décor de l'île se bâtit dans un fil (`_view_ready` dans `src/main.gd`), derrière l'écran « Le navire prend la mer… » : la salle et sa connexion restent vivantes. Partir ou changer d'île l'arrête.
- `-- --sans-navire` garde le fond uni. Dans le code, l'option est `main.gd` `sail_lobby`, coupée par défaut pour les tests et les outils.

| Pour changer | Fichier |
| --- | --- |
| Vitesse, distance à la côte, places, caméra, heure, couleurs, marins | `src/view/voyage/voyage_settings.gd` |
| Route autour de l'île | `src/view/voyage/voyage_route.gd` |
| Navire, sillage, blason du joueur | `src/view/voyage/ship_view.gd` ; modèle : [modeles.md](modeles.md), « Le navire de la salle d'attente » |
| Personnages et noms | `src/view/voyage/crew_view.gd` |
| Cadre des menus | `src/ui/lobby_screen.gd` (`DOCK_…`), `src/ui/finder_screen.gd` |
| Quand on embarque et débarque | `src/main.gd` (`_update_voyage`, `_leave_voyage`) |

Test : `tests/voyage_test.gd`. Images : `tools/capture_voyage.gd`.
