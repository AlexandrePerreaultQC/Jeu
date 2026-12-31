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
| Détails près de la caméra | bruyère en nappes, fougères, champignons, pommes de pin, crabes (entrées « extra » de `DETAILS`) |
| Murs et toits | pierres, planches, ardoises, enduit (`shaders/built.gdshader`, matière dans l'alpha du sommet) |
| Vent | herbes, buissons, arbres et touffes, plus fort sous les nuages et la pluie ; pieds et collisions fixes |

Réglages : `src/view/surface_settings.gd` (matières et vent) et `src/world/ground_style.gd`.
En affichage léger (`surface_detail`) : murs unis, pas de taches ni de détails en plus, arbres
immobiles. Vues : `tools/capture_ground.gd`.

## Champs, herbe rase, arbres, maisons fleuries et vêtements

| Élément | Comment |
|---|---|
| Champs | blé, seigle, orge et chanvre de 1,9 à 2,2 m, en touffes serrées ; on s'y cache debout et les bots n'y voient pas mieux que le joueur (`monde.md`, « Discrétion ») |
| Herbe rase | touffes autour du joueur, à la couleur du sol, qui rapetissent avant de disparaître (`LAWN`) ; absente en léger et minimal |
| Arbres | trois formes selon la distance, puis une silhouette peinte à l'horizon ; en léger et minimal, la forme à mi-distance vient plus tôt et cache autant (`tests/nature_test.gd`) |
| Lumière du jour | soleil plus chaud, ombres plus bleues, vert de l'herbe moins fluo |
| Maisons | lierre au coin des murs, jardinières sous les fenêtres : `greenery` de chaque sorte dans `home_catalog.gd`, dessin dans `home_greenery.gd` ; près de la caméra seulement |
| Vêtements | tissu qui fonce vers le bas, ourlet, emmanchures, plis, genoux |
| Armures | pièces à pans : plastron bombé, épaulières à lames, casque arrondi ; le devant reste à 0,20 m pour les blasons |
| Accueil | le vrai château du jeu la nuit : `assets/menu/accueil.jpg` (sans aurore) et `ciel.png` (où est le ciel), prises par `tools/capture_menu.gd`, à refaire quand les graphismes changent ; l'aurore qui ondule et la brume qui dérive sont dans `shaders/menu_backdrop.gdshader` |

Coût (rendu logiciel, village2, île 1, affichage normal) : triangles +14 %, appels de dessin
+2 %, temps par image 538 puis 594 ms (+10 %, pour 15 % de variation habituelle).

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

Écran de départ : « Affichage » (normal, léger, minimal), gardé dans `user://display.json`
(ou `-- --affichage=minimal`). **Tous les profils ont des ombres** : sans elles, un
adversaire à l'ombre d'un mur ressort 12 à 40 % de plus. Le choix « Ombres : oui / non »
reste dans le code, coupé par `ALLOW_NO_SHADOWS` (`display_settings.gd`) : à `false`, le
bouton est caché, `--ombres=non` et le choix enregistré sont ignorés.

| Profil | Ombres (portée, image) | Lissage | 3D |
|---|---|---|---|
| normal | 220 m, 4096, deux cartes | 4x | 100 % |
| léger | 70 m, 4096, une carte | 4x | 75 % |
| minimal | 70 m, 1024, une carte | aucun | 60 % |

« minimal » reprend les coupes de « léger ». Personnages, silhouette des arbres, buissons,
hautes herbes et champs ne changent pas.

### Temps par image (rendu logiciel, 1280x720, île 1, `--mesure=60`)

| Vue | normal | minimal | minimal sans ombres |
|---|---|---|---|
| plage | 453 ms | 186 à 209 ms | 188 ms |
| forêt | 172 ms | 48 à 54 ms | 44 ms |
| village | 557 ms | 180 à 216 ms | 187 ms |
| combat | 452 ms | 184 à 191 ms | 161 ms |

Les mesures varient d'environ 15 %. Avec une image d'ombres de 4096, « minimal » coûtait
210 à 245 ms (forêt 73) ; la réduire à 512 ou raccourcir la portée à 50 m ne gagne rien de
mesurable, et à 50 m les ombres s'effacent dès 40 m. Une vraie carte graphique donnera
d'autres chiffres.

### Lisibilité d'un adversaire (`capture_sky.gd -- --only=lisible --portees=25,50,75,100`)

Somme des écarts de luminance des points qu'il couvre, normal puis minimal (île 1) :

| Cas | 25 m | 50 m | 75 m | 100 m |
|---|---|---|---|---|
| midi | 53 / 56 | 16 / 18 | 0,6 / 0 | 0,7 / 0 |
| soir | 37 / 32 | 9 / 10 | 0,1 / 0 | 0,1 / 0 |
| nuit | 41 / 40 | 12 / 15 | 0,5 / 0 | 0,5 / 0 |
| brume | 53 / 55 | 10 / 12 | 0,5 / 0 | 0,6 / 0 |
| ombre d'un mur, midi | 49 / 52 | 12 / 11 | 5,6 / 10 | 2,7 / 5,1 |
| ombre d'un mur, nuit | 25 / 27 | 7 / 8 | 3,8 / 5,8 | 1,4 / 1,1 |

Jusqu'à 50 m, l'écart reste entre −13 et +22 %. Limite : à 75 et 100 m contre un mur à
l'ombre, les quelques dizaines de points de l'adversaire sont plus francs en « minimal ».
Cela vient surtout de l'absence de lissage et des 60 % : « normal » réglé ainsi donne 9,3 et
4,4 à midi. « léger » n'y gagne rien (4,9 et 1,9 à midi, 3,5 et 1,0 la nuit).

## Où changer quoi

| Pour changer | Modifier |
|---|---|
| Couleurs du sol, grain, bord de plage, éclaircie de nuit, petites choses au sol | `src/world/ground_style.gd` |
| Dessin du grain | `shaders/ground.gdshader` |
| Portée et pose des petits objets | `src/view/ground_details.gd` |
| Style des façades et des toits de chaque sorte de maison (planches, colombages, pierre, chaume, tuiles, ardoise, lucarnes, bannières) | `facade`, `cover`, `quoins`... dans `src/world/home_catalog.gd` |
| Dessin et réglages de ces habillages | `src/world/facade_mesh.gd` |
| Distance d'affichage du menu dessin des maisons | `FACADE_RANGE` dans `src/world/island_view.gd` |
| Formes du corps humain, plis et ourlets | `src/view/body_mesh.gd` |
| Formes des armures | `PLATE`, `HELM`, `GREAVE`... et `STYLES` dans `src/view/armor_view.gd` |
| Sortes de cultures, hauteur, serrage | `CROPS` dans `src/world/crop_plan.gd` ; leurs modèles dans `CROPS` de `src/view/nature_looks.gd` |
| Herbe rase : hauteur, densité, portée | `LAWN` dans `src/world/ground_style.gd` |
| Lierre et jardinières | `greenery` dans `src/world/home_catalog.gd` |
| Ce que coupe chaque niveau d'affichage | `PRESETS` dans `src/view/display_settings.gd` |
| Quel arbre, buisson, rocher ou herbe pousse où, teintes, portée de chaque forme | `src/view/nature_looks.gd` |

Gros plans des personnages : `tools/capture_body.gd`.

## Menus, annonces et arbres devant la caméra

| Défaut | Ce qui a été fait |
|---|---|
| Défis, personnage, son, réglages sur fond uni | voile sur l'île animée du menu et cadre (`VEIL`, `FRAME`, `frame()` dans `src/ui/menu_theme.gd`) |
| Annonces du haut illisibles sur le ciel et le sable | bandeau sombre derrière (`src/ui/hud.gd`) |
| Un arbre qui remplit l'écran | feuilles effacées et tronc troué en points entre la caméra et le joueur, jamais au-delà, ombres entières, tous les affichages (`CAMERA_CLEAR` dans `src/view/surface_settings.gd`) |

## Sol, eau et décor posé (26 décembre)

| Sujet | Maintenant |
|---|---|
| Sol | plus de facettes : roche et neige naissent de la pente et de l'altitude dans `shaders/ground_common.gdshaderinc` ; sable, terre et pavés sont des parts par sommet (`LAYERS` dans `ground_style.gd`) au bord déchiré |
| Montagnes creuses | leur dehors se peint avec le même shader que le relief (`_build_crust`) |
| Eau | vagues et dentelle d'écume tirées d'un bruit doux (`water_common.gdshaderinc`, réglages dans `water_settings.gd`) ; la rivière prend la couleur de la mer à l'embouchure |
| Ombre des creux | `crevices.gdshader` lit la profondeur au centre des points ; sinon elle laisse des points et des traits sur le sol ; elle s'efface de près (`close`), où son grain, collé à l'écran, glissait sur les murs |
| Points jetés (`discard`) | toujours en toute fin de `fragment()` : jeté plus tôt, un point fausse les images de ses voisins sur une vraie carte graphique (végétation blanche en pointillés), ce que le rendu du nuage ne montre pas |
| Images lues (`textureGrad`) | jamais : sur une vraie carte graphique, il étirait les murs en cercles autour de la caméra, ce que le rendu du nuage ne montre pas. `texture`, et `shaders/image_step.gdshaderinc` pour les coutures (`tests/shaders_test.gd`) |
| Relief des murs rasés (`grazed`, `built.gdshader`) | le relief peint s'efface quand le soleil frôle la face, sinon chaque bosse devient une tache sombre |
| Finesse des modèles (`model_detail`, `display_settings.gd`) | 2 en affichage normal : maisons, remparts et objets gardent leurs tuiles et leurs pierres deux fois plus loin ; 1 en léger |
| Rien ne flotte | `tools/audit_sol.gd` écrit toute la géométrie posée, `tools/audit_sol.py` mesure l'écart avec le sol ; ni rocher ni buisson sur une paroi (`STEEPEST_SEAT`), ni herbe à travers un plancher |

## Chasse aux défauts (2026-12-26)

`tools/capture_tour.gd` fait la tournée d'une ou plusieurs îles à hauteur de joueur (villages,
lieux, repaires, grottes, ponts, rivières, rivages, églises, château).

| Défaut | Ce qui a été fait |
|---|---|
| Rivière qui finit en rectangle dans la mer | elle devient transparente en descendant vers la mer et s'y fond (`river_mouth.gdshader`, `mouth_fade`) |
| Source coupée net, large comme la rivière | un filet qui s'élargit (`source_length`) |
| Sol des camps et rampes des ponts en faux plancher | un aplat (alpha 1) prend le veinage du bois : la terre porte `RAW_ROCK` |
| Églises : fentes noires sur les flancs | fenêtres en ogive encadrées de pierre |
| Rivières en facettes | tracé adouci et sinueux (`_wander`), rive en une seule pente (`RIVER_SHORE`, `SHORE_SLOPE`), berge basse (`LEVEE`) dans `island_generator.gd` |
| Deux portes de ville côte à côte, chemin sous un pilier | `TOWN_GATE` : écart minimal, et le chemin passe droit au milieu de l'arche (`_reroute`) |
| Chemins coupés après coup | `_ensure_roads` passe avant la mesure des départs ; un village encore coupé rouvre son chemin plus large (`ROAD_WALK_WIDE`) |
| Buissons troués, chaume uni, cheminées en planches | buissons refaits (`nature_looks.gd`), textures `chaume` et `fumee` (`textures.py`), cheminées de pierre (`home_mesh.gd`) |

## Flammes

Les flammes des attaques de boss et la traînée de la météorite sont un même pan animé, tourné vers la caméra (`shaders/fire_tongue.gdshader`, `src/view/flame_card.gd`). Les couleurs des attaques sont dans `THINGS` (`zone_things.gd`), celles de la météorite dans `meteor_view.gd`.
