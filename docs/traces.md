# Pistage et couronne

Demande d'Alexandre : la météo et le pistage (« les joueurs, les chevaux et les blessés laissent des traces à suivre », « la pluie efface les traces »), et la couronne (« le gagnant commence la partie suivante avec une couronne visible de tous »).

## Traces

- Pas des combattants à pied (aucun accroupi), sabots des montures montées, sang selon la blessure : une goutte de temps en temps sous 90 PV, des taches sous 50 PV, plus serrées sous 25 PV avec des flaques en plus (les taches varient de forme, de taille et de teinte). Un blessé accroupi saigne toujours.
- Rien dans l'eau, sur un pont, dans une maison ni en l'air.
- **Les animaux et les habitants n'en laissent pas** : ils sont des centaines, cela coûterait cher et noierait les pistes des joueurs. Une monture sans cavalier non plus.
- Une trace dure 75 à 100 s au sec, cinq fois moins sous l'averse (moins sous une pluie faible). Elle pâlit avec l'âge et pointe dans le sens de marche.
- Un joueur ne reçoit que les traces à moins de 25 m, une seule fois chacune, sans nom ni numéro (message `tracks`, à part de l'instantané). Il ne voit ni les siennes ni celles de son allié.
- Les bots, après 2 minutes de partie, suivent les traces fraîches d'un ennemi perdu de vue pendant 15 s au plus, ou du sang frais pendant 30 s, puis font une pause de 45 s. Ils renoncent sous 45 PV, en équipe derrière un meneur, et devant la brume.

| Pour changer | Modifier |
|---|---|
| Sortes de traces : durée, écart, distance de visibilité | `KINDS` dans `src/game/tracks.gd` |
| Pluie, pas accroupi, seuils de sang, taille du tampon | constantes en tête de `src/game/tracks.gd` |
| Forme et couleur des marques, pâleur | `LOOKS` et constantes de `src/view/tracks_view.gd` |
| Pistage des bots | constantes en tête de `src/bots/tracker.gd` |

Ajouter une sorte : une entrée dans `KINDS`, une dans `LOOKS`, et l'appel à `_walk` qui la pose dans `Tracks.step`.

## Couronne

- Seul le gagnant précédent commence la partie suivante couronné : le joueur (en ligne, les joueurs de l'équipe gagnante), pas ses alliés bots. Hors ligne, si un bot gagne (ou dès que votre équipe est éliminée), un seul bot est couronné ensuite.
- Les autres voient la couronne sur sa tête et, à moins de 350 m, un repère sur la boussole et la carte (position arrondie à 10 m, exacte à moins de 60 m). En duo, un allié couronné n'a pas ce repère.
- À la mort du porteur, elle passe au combattant qui l'a éliminé. Sans tueur (brume, bête, garde) ou s'il en porte déjà une, elle disparaît. Aucun avantage au combat.
- Hors ligne, `user://couronne.txt` contient `player`, `bot` ou rien. Une partie abandonnée avant la fin n'y change rien.
- En ligne, c'est le serveur qui fournit les porteurs : `Crown.give(sim, numéros)`, ou `--crown=1,2` pour `src/net/server_main.gd`. Il ne les enchaîne pas encore tout seul (une partie par lancement).

| Pour changer | Modifier |
|---|---|
| Portée et précision du repère, fichier, message | constantes en tête de `src/game/crown.gd` |
| Aspect, hauteur, grossissement au loin | constantes de `src/view/crown_view.gd` |

## Tests et images

`tests/tracks_test.gd`, `tests/crown_test.gd`. `tools/capture_tracks.gd` produit `captures/trace_*.png` et `captures/couronne_*.png`.
