# Beauté

Style visé : médiéval en 3D à peu de polygones, facettes nettes, couleurs unies, lisible de loin.

## La tournée d'images

`tools/capture_beauty.gd` lance le vrai jeu (HUD et caméra du joueur) et prend les mêmes
vues à chaque fois : on compare avant et après image par image. Il affiche aussi les appels
de dessin, les triangles et, avec `--mesure=60`, le temps médian d'une image.

    xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
        --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_beauty.gd -- --seed=1 --out=captures/beaute

Options : `--only=plage,foret,combat` pour quelques vues, `--seed=8` pour une autre île.
Les images sont dans `captures/` (non suivi par git).

## Les 8 défauts les plus visibles (première tournée, îles 1 et 8)

Classés selon ce que voit le joueur dans ses dix premières minutes.

| Rang | Défaut | Image |
|---|---|---|
| 1 | Plage de départ brûlée : un aplat jaune presque blanc, sans un détail, et une bordure droite avec l'herbe | `ile8_plage`, `ile1_plage` |
| 2 | Herbe : grands aplats vert fluo, lisses et flous, sur la moitié de l'écran presque partout | `ile1_village1`, `ile8_village2` |
| 3 | Personnages en blocs : des boîtes empilées, la tête un cube brun vu de dos (à l'écran en permanence) | `ile1_plage`, `ile1_combat` |
| 4 | Montagnes et falaises : de grandes plaques grises lisses, sans échelle, et des raccords baveux avec l'herbe | `ile1_montagne`, `ile1_montagne_haut` |
| 5 | Arbres tous pareils : mêmes boules, même vert, même taille, plantés comme des piquets | `ile1_foret`, `ile8_foret` |
| 6 | Le mémo des touches couvre le personnage et le bas de l'écran pendant les 12 premières secondes | `ile1_plage` |
| 7 | Maisons : murs et toits en aplats, sans colombage, pierre ni tuiles | `ile1_village1`, `ile1_village2` |
| 8 | Sol des bourgs et de la cour du château : une nappe beige vide | `ile1_village3`, `ile1_chateau_cour` |

Vus aussi, moins graves : la caméra entre dans le feuillage (un sapin peut remplir l'écran) ;
crépuscule très sombre ; la brume de la zone teint tout en violet (voulu).
