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

## Les 8 défauts les plus visibles (première tournée, îles 1 et 8, commit 895baeb)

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

## Corrigé (défauts 1 à 5)

| Défaut | Ce qui a été fait |
|---|---|
| Plage | Sable moins clair, mouillé au bord de l'eau, rides, bordure irrégulière et herbe sèche, cailloux, coquillages et touffes |
| Herbe | Verts moins fluo, une couleur par triangle du relief puis des facettes d'un mètre, touffes rases, fleurs ; sol éclairci la nuit pour garder la même lisibilité |
| Personnages | Membres fuselés, mains, bottes avec un pied, visage à pans, cheveux ou capuchon, sac avec rouleau |
| Falaises | Couleur selon la pente de chaque facette, éclats et bancs de pierre, pierres au pied |
| Arbres | Teintes par bosquet (la forme ne change pas) |

Les défauts 6 à 8 sont traités plus bas.

Coût mesuré à la même place (rendu logiciel, 1280x720) : appels de dessin −2 % environ,
triangles +1 à 2 %, temps par image entre −3 % et +5 %.

## Corrigé (défaut 7 : maisons en aplats)

Affichage seul : murs, portes, fenêtres et collisions n'ont pas changé.

| Maisons | Murs | Toit |
|---|---|---|
| Huttes (côte, pauvres) | planches brunes disjointes, planches remplacées, boue au pied | chaume à bords effilochés, perches croisées |
| Maisons (arrière-pays) | enduit clair et colombages sombres | tuiles rouges, planches de rive |
| Manoirs (bourgs riches) | pierre de taille, gros chaînages d'angle, bannière à blason | ardoise, lucarnes, épis dorés |
| Chalets, scieries | rondins, planches | bardeaux |

Chaque maison a sa propre clarté. Le menu dessin (planches, rangs de tuiles, joints) n'a pas
d'ombre et disparaît au-delà de 130 m ; colombages, chaînages, lucarnes et bannières restent.

## Corrigé (défaut 8 : sol vide des bourgs et de la cour)

Pavés (bourgs riches, place des bourgs moyens, cour), terre battue ou dalles devant les
portes, charrettes, foin, tonneaux, caisses, bois, étals, râteliers, allées, tapis et
bannières (détails dans `monde.md`).

## Corrigé (défaut 6 : mémo des touches)

L'essentiel tient en cinq lignes à gauche, sous le nom de la zone, sur fond discret, pendant
12 s. **F1** montre toutes les touches (et les cache) ; la carte les fait revenir et se décale.
Réglages : `HELP_*` et `MATCH_HELP` dans `src/ui/hud.gd`.

## Sol, murs et végétation au vent

| Effet | Comment |
|---|---|
| Sol | facettes équilatérales (elles étaient étirées), relief moins contrasté d'un triangle à l'autre, grandes taches douces |
| Chemins | dessinés par le shader d'après la distance au chemin : bord irrégulier et herbe usée |
| Détails près de la caméra | touffes et massifs de fleurs, gravillons (entrées « extra » de `DETAILS`) |
| Murs et toits | pierres, planches, ardoises, enduit (`shaders/built.gdshader`, matière dans l'alpha du sommet) |
| Vent | herbes, buissons, arbres et touffes, plus fort sous les nuages et la pluie ; pieds et collisions fixes |

Réglages : `src/view/surface_settings.gd` (matières et vent) et `src/world/ground_style.gd`.
En affichage léger (`surface_detail`) : murs unis, pas de taches ni de détails en plus, arbres
immobiles. Vues : `tools/capture_ground.gd`.

## Ciel et lumière

| Effet | Comment |
|---|---|
| Couleurs selon l'heure et le temps | un « moment » par entrée (jour, pluie, heure dorée, crépuscule, nuit) dans `src/view/sky_settings.gd`, mélangés par `ambience.gd` |
| Ombres | moins noires (`SHADOW_OPACITY`), et une lumière d'appoint sans ombre qui distingue les facettes à l'ombre (coupée en affichage léger) |
| Ciel | nuages à contours brisés en deux tons, lueur du côté du soleil, soleil et lune à pans, étoiles et voie lactée (`shaders/sky.gdshader`) |
| Lointain | brume bleutée par beau temps (`FOG.haze`) ; la nuit, sous la pluie et dans le brouillard, la densité est la même qu'avant |
| Murs | ombre peinte sous l'avant-toit et au pied (`EAVE_SHADE`, `FOOT_SHADE` dans `facade_mesh.gd`) |

`tools/capture_sky.gd` (mêmes options que `capture_beauty.gd`) prend les mêmes vues à
plusieurs heures et mesure la lisibilité d'un adversaire à 25 et 50 m.

## Niveaux d'affichage et ombres

Écran de départ : « Affichage » (normal, léger, minimal) et « Ombres : oui / non », gardés
dans `user://display.json` (ou `-- --affichage=minimal --ombres=non`). Sans choix des
ombres, elles suivent le profil : « minimal » n'en a pas.

« minimal » coupe en plus le lissage des bords (le poste le plus cher), calcule la 3D à 60 %,
et reprend les coupes de « léger ». Personnages, arbres, buissons et herbes ne changent pas.
Image médiane en rendu logiciel (1280x720, île 1) : normal 200 à 660 ms, léger 140 à
440 ms, minimal 55 à 255 ms ; normal sans ombres 125 à 445 ms. Une vraie carte graphique
donnera d'autres chiffres.

Sans ombres, `flat_sun` et `flat_ambient` (`sky_settings.gd`) rétablissent la clarté.
Limite connue pour l'équité : un adversaire au pied d'un mur, côté ombre, se détache alors
plus qu'avec les ombres (écart de luminance +12 à +40 % selon l'heure et la distance,
`tools/capture_sky.gd -- --only=lisible`). Rien ne le compense sans assombrir toute l'image.

## Où changer quoi

| Pour changer | Modifier |
|---|---|
| Couleurs du sol, grain, bord de plage, éclaircie de nuit, cailloux et fleurs | `src/world/ground_style.gd` |
| Dessin du grain | `shaders/ground.gdshader` |
| Portée et pose des petits objets | `src/view/ground_details.gd` |
| Style des façades et des toits de chaque sorte de maison (planches, colombages, pierre, chaume, tuiles, ardoise, lucarnes, bannières) | `facade`, `cover`, `quoins`... dans `src/world/home_catalog.gd` |
| Dessin et réglages de ces habillages | `src/world/facade_mesh.gd` |
| Distance d'affichage du menu dessin des maisons | `FACADE_RANGE` dans `src/world/island_view.gd` |
| Formes du corps humain | `src/view/body_mesh.gd` |
| Ce que coupe chaque niveau d'affichage | `PRESETS` dans `src/view/display_settings.gd` |
| Teintes des arbres | `TREE_TINTS` dans `src/world/island_view.gd` |

Gros plans des personnages : `tools/capture_body.gd`.
