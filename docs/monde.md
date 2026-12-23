# Monde : maisons, lieux isolés, coffres, cachettes, heure et météo

## Où changer quoi

| Pour changer | Modifier |
|---|---|
| Tailles, couleurs, portes, fenêtres, meubles, nouvelle sorte de maison | `HOMES` dans `src/world/home_catalog.gd` |
| Nombre et sorte de maisons par village | `TIERS` dans `src/world/island_generator.gd` |
| Chalets, scieries, ruines, épaves, camps : nombre, zones, distances, pente, décor, habitants, butin | `PLACES` et `PROPS` dans `src/world/place_catalog.gd` |
| Forme d'une ruine, d'une épave ou d'un camp (murs, tentes, meubles, sol) | `HOMES` avec `blocks` dans `src/world/home_catalog.gd` ; dessin par matière dans `home_mesh.gd` |
| Objets de base et objets en bois | `BASIC_ITEMS`, `WOOD_ITEMS` dans `src/game/rules.gd` |
| Escaliers, parapets, galerie des remparts, tours, étages | `WALL`, `STAIR`, `TOWER`, `UPSTAIRS` dans `src/world/deck_plan.gd` |
| Caisses vers les toits : sortes de maisons, part par village, taille, écarts | `CRATES` dans `src/world/crate_plan.gd` ; dessin et couleurs dans `crate_mesh.gd` |
| Forme des toits praticables | `src/world/roof_plan.gd` (`roof` et `overhang` dans `HOMES`) |
| Coffres : portée, nombre d'objets par niveau, sortes tirées | constantes en tête de `src/game/chests.gd` |
| Objets posés au sol dans les villages | `count` dans `LOOT`, `src/game/rules.gd` |
| Nombre et emplacement des buissons | `BUSHES` dans `src/world/island_generator.gd` |
| Nombre et emplacement des hautes herbes | `GRASS_PATCHES` dans `src/world/island_generator.gd` |
| Aspect des hautes herbes | `GRASS_*` dans `src/world/island_view.gd` |
| Quelle cachette couvre un homme debout, nouvelle sorte | `COVERS` dans `src/game/sim_ground.gd` |
| Vitesse accroupi, hauteur, portées réduites, conditions pour être caché | « Discrétion » dans `src/game/rules.gd` ; `HIDDEN_*` dans `bot_brain.gd` |
| Pose accroupie | `CROUCH_*` dans `src/view/combat_anim.gd` |
| Messages de soin refusé | `HEAL_REFUSALS` dans `src/ui/hud.gd` |
| Durée du jour, heures, sortes de temps et leurs chances, effet sur la vue | constantes en tête de `src/world/weather.gd` |
| Couleurs du ciel, force des lumières, pluie | constantes en tête de `src/view/ambience.gd` |
| Où se trouve chaque sorte de butin, part de maisons abandonnées | `INDOORS`, `VACANT`, `LEAN`, `COURT_RINGS` dans `src/game/loot_table.gd` |

## Décor des bourgs et de la cour

Deux sortes, et pas d'autre :

- **Plein** (charrettes, foin, tonneaux, caisses, bois de chauffage, étals, râteliers) : une boîte déclarée dans `PROPS`, la même pour la simulation, les bots, les flèches et l'écran. Contre le dos et les côtés des maisons, sur la place autour du puits, au pied des remparts de la cour. Il est placé en dernier (`village_decor.gd`), avec son hasard tiré du numéro d'île : rien d'autre ne se déplace. Il est refusé s'il approche une porte, une route, le puits, un rempart de bourg (escaliers), un buisson ou de hautes herbes, s'il bouche une fenêtre ou s'il coupe un chemin.
- **Sans collision** (`src/view/village_dressing.gd`, `shaders/ground.gdshader`) : terre battue ou dalles devant les portes, paille, pavés des bourgs riches, des places et de la cour, allées et tapis. Tout est plat ; les bannières de la cour et des manoirs sont plaquées aux murs, au-dessus des têtes.

| Pour changer | Modifier |
|---|---|
| Quel décor selon la richesse, combien, distances à respecter | `src/world/decor_catalog.gd` |
| Taille (collision) d'un décor, nouvelle sorte | `PROPS` dans `src/world/place_catalog.gd`, forme dans `src/world/decor_mesh.gd`, nom dans `build_prop` (`home_mesh.gd`) |
| Pavés | `COBBLE_*` et `SQUARE_RADIUS` dans `src/world/ground_style.gd` |

Images : `tools/capture_villages.gd`. Les îles ont changé : version 3 du protocole réseau.

## Escaliers, remparts, tours et étages

- On monte en marchant, sans sauter ni grimper. Les remparts des bourgs ont une galerie (4,5 m), un escalier à chaque bout de tronçon là où aucune maison ne gêne et des tours ouvertes dont la plateforme (8,5 m) se rejoint par une seconde volée. Les manoirs ont un étage (3 m) avec de vraies fenêtres et un butin. Les chaumières, maisons et chalets sont trop bas pour en avoir un.
- `deck_plan.gd` décrit planchers, volées, murets et points de passage ; `decks.gd` (simulation, bots), `deck_mesh.gd` (affichage, collisions) et les cases pleines du générateur en découlent. Un étage pour une autre maison : `upstairs` dans `HOMES` et une entrée dans `UPSTAIRS`.
- Plusieurs niveaux au même endroit : `SimGround.ground_y(x, z, pieds)` et `is_free(x, z, pieds)`. Sans hauteur des pieds, on reste au sol.
- Le serveur refuse qu'on s'élève en l'air sans avancer ; tomber est permis (sans dégât). Un cavalier qui prend un escalier met pied à terre (le cheval reste en bas), et on ne se met pas en selle en hauteur.
- Un pied d'escalier inaccessible à pied est refusé à la génération ; une tour qu'aucun escalier ne dessert n'est pas bâtie (le rempart reste). Dimensions : `WALL` et `TOWER` dans `deck_plan.gd`.
- Les bots montent et descendent par les points de passage (`Decks.route`) et suivent pendant 10 s un ennemi perdu de vue en hauteur. Ils ne sautent pas dans le vide. L'allié du duo suit son meneur en haut et redescend avec lui. Les gardes montent aussi (`climbs` dans `creature_catalog.gd`) ; les bêtes, les habitants paisibles et les cavaliers restent au sol.
- Les toits et les caisses passent par les mêmes mécanismes (voir ci-dessous).
- Le château n'a ni escalier ni plancher : il reste fermé jusqu'à l'ouverture des portes.

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_stairs.gd -- --seed=1 --out=captures`

## Caisses et toits

- Dans chaque village, environ une chaumière ou maison sur trois a des caisses empilées en marches contre son mur arrière. On monte en marchant (comme un escalier ; sauter marche aussi) jusqu'au bord du toit. Les bourgs de manoirs n'en ont pas (toits trop hauts) : ils ont leurs remparts.
- Tous les toits à deux pans, débords compris, sont praticables : on y marche, on en descend ou on saute (sans dégât), et on peut y arriver d'un autre toit ou d'une tour. Ils arrêtent les flèches.
- Le serveur refuse de s'élever en l'air et de passer à travers un toit (tomber dans une maison ou en sortir par le haut).
- Les bots montent et descendent par les caisses (poursuite, allié du duo, gardes) et leurs chemins les contournent au sol. Ils ne sautent pas du toit.
- Le choix des maisons a son propre hasard, tiré du numéro d'île (`CratePlan.place`) : il ne déplace ni maisons ni départs ; il retire seulement les arbres qui gêneraient.
- Une nouvelle forme de maison (plusieurs toits) : faire rendre un pan par toit à `RoofPlan.panes` ; les caisses se posent contre le premier, côté -z.

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_crates.gd -- --seed=1 --out=captures`

## Lieux isolés

Hors des villages, sur chaque île :

| Lieu | Nombre | Où | Ce qu'on y trouve |
|---|---|---|---|
| Chalet abandonné | 8 | partout | objets de base, coffre |
| Scierie | 3 (parfois 2) | partout, près des forêts | chaque objet de base en bois |
| Tour en ruine, chapelle effondrée | 3 ou 4 en tout | arrière-pays et hautes terres | murs cassés qui arrêtent les flèches, coffre du secteur |
| Épave | 3 | plage, à plus de 40 m de tout départ | coque où l'on entre par la poupe, caisses, mât couché, coffre |
| Camp de bandits | 3 | arrière-pays, à l'écart des villages (55 m) et des routes (18 m) | palissade ouverte, tentes, feu, 3 ou 4 bandits, coffre d'un niveau au-dessus |

Rien n'y appartient à personne : ce n'est jamais un vol. Ils ont leur propre hasard, tiré du numéro d'île, et ne déplacent ni les villages ni les départs. Ruines, épaves et camps sont placés en dernier (`late`) : ils ne changent pas non plus le reste de la forêt, ils retirent seulement les arbres de leur clairière. Un lieu qui ne trouve pas de place est abandonné. Le nom du lieu s'affiche avec la région, en haut à gauche de l'écran, quand on y est.

Un lieu à ciel ouvert est une « maison » sans toit (`blocks` dans `HOMES`) : ses murs, son coffre et son entrée passent par les mêmes règles (collision, flèches, bots). Deux contraintes pour les bots : un passage sur le devant (+z), et du seuil comme du milieu, le coffre et les points de butin visibles en ligne droite, sans meuble entre les deux (`tests/places_test.gd` le vérifie).

Ajouter un lieu (moulin, tour de guet) :

1. Son bâtiment dans `HOMES` (`home_catalog.gd`). Sans `hearth_side` ni meuble `hearth`, pas de feu ni de cheminée. À ciel ouvert : `blocks`, `floor_color`, `spots` (un bloc de matière `flagpole` porte un fanion). Toujours `floor`, le sol sous les pas.
2. Une entrée dans `PLACES` (`place_catalog.gd`) : bâtiments et positions, terrain aplani, zones, distances, butin ; au besoin `late`, `shore`, `crew` (habitants).
3. Pour un décor nouveau : une entrée dans `PROPS` (sa boîte de collision) et sa forme dans `home_mesh.gd` (`build_prop`).

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_sites.gd -- --seed=1 --out=captures`

## Coffres

- Tout meuble `chest` d'un plan est un coffre qui s'ouvre une fois (touche E), depuis la même pièce, à 2 m, à la hauteur du plancher et sans mur entre les deux. Son contenu tombe près de lui, loin des murs, et se ramasse comme le reste.
- Dans une maison habitée, l'ouvrir est un vol (mêmes témoins et avis de recherche) et le contenu reste à la maison. Maison abandonnée, chalet, scierie : jamais.
- Contenu tiré au début de la partie, selon le niveau du village (listes de `Rules.LOOT`), la liste du lieu, ou le secteur du lieu (`chest_sector` : ruines, épaves, et un niveau de plus pour les camps).
- Les bots les ouvrent quand ils passent à moins de 16 m, après le butin au sol.
- Le serveur envoie les numéros des coffres ouverts proches et l'invite (`me.chest_near`) ; `island_view.gd` relève les couvercles.

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_places.gd -- --seed=1 --out=captures`

## Entrer dans les maisons

- Cabanes, maisons, manoirs, chalets et scieries ont une porte ouverte, des fenêtres et des meubles ; les trois premiers ont un feu. Le donjon, les murs et la base des tours restent pleins.
- `building_plan.gd` décrit chaque maison (murs, trous, meubles, points de butin). La simulation (`homes.gd`), la collision et l'affichage (`home_mesh.gd`) en découlent : ne jamais ajouter un mur à un seul endroit.
- Dans `IslandData.blocked`, 1 = plein, 2 = près ou dans une maison : `SimGround.is_free` et `NavGrid` y utilisent les murs exacts.
- On tire par les portes et les fenêtres, on ne passe que par la porte.
- Les meubles longent les murs : le milieu reste libre, ce qui permet aux bots de marcher droit une fois entrés.
- Armures, boucliers et la plupart des armes posés au sol d'un village sont dans ses maisons, à plus de 2,5 m du dehors : il faut entrer pour les prendre. Une partie des maisons est abandonnée : s'y servir n'est pas un vol. Chaque village a au moins un objet gratuit. Dehors, soins, flèches et quelques armes sont posés contre un mur ou près du puits ; aux départs, au pied d'un arbre ; dans la cour du château, au pied du donjon ou des remparts.

## Discrétion

- **C** (touche physique, en partie) : s'accroupir ou se relever. En promenade, C reste « descendre » en vol. Courir ou sauter relève ; frapper, viser, garder, rouler, vaciller ou nager relève le temps du geste. Le serveur décide (`MatchSim._crouches`), le client n'envoie que l'envie (`crouch`).
- Accroupi : 1,9 m/s au plus, corps et tête 40 cm plus bas (les flèches passent au-dessus, la zone de tête suit).
- **Caché** (`MatchSim.is_hidden`) : dans un buisson (debout ou accroupi) ou, accroupi seulement, dans les hautes herbes ; lentement, sans coup donné ni reçu depuis 3 s. Un bot ou une créature ne remarque alors qu'à 4 m (10 m pour un bot qui le suivait déjà).
- Accroupi à découvert : bots, créatures et habitants remarquent à 70 % de leur portée. Un bot qui suivait déjà ne perd pas sa cible pour autant.
- Vol accroupi : un témoin ne le voit qu'à 8 m au lieu de 16, et de dos à 1,5 m au lieu de 3.
- L'écran dit « Caché » ou « Visible » (et « accroupi »). La touffe ou le buisson du joueur devient à moitié transparent, chez lui seulement.
- Seul l'allié d'un duo s'accroupit parmi les bots, quand son meneur le fait (`teamwork.gd`).

## Heure et météo

`weather.gd` calcule tout à partir du numéro de l'île, du numéro de partie et du temps : aucun message réseau.

- Un jour dure 14 minutes. La partie commence entre 8 h et 11 h, la nuit tombe vers la 5e à la 7e minute et dure environ 5 minutes.
- Le temps change toutes les 100 à 220 secondes : clair, nuages, pluie, averse, brouillard. On débarque toujours au sec.
- Portée de vue des bots : moitié moins la nuit, 40 % de moins dans le brouillard, 20 % de moins sous l'averse, jamais sous 35 %.

`ambience.gd` applique l'état au ciel, au soleil ou à la lune, au brouillard, à la pluie et aux feux des quatre maisons les plus proches.

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_world.gd -- --seed=1 --out=captures`

## Repaires des mini-boss

`src/world/lair_plan.gd` place les repaires de `lair_catalog.gd` en dernier, avec son
propre hasard (numéro d'île) : rien d'autre ne bouge sur l'île. Il choisit le terrain le
plus plat de la zone demandée, loin du château, des départs et des autres repaires,
l'aplanit et y retire la végétation. Les rochers, menhirs, pans de mur et tombes sont des
obstacles exacts (ni passage, ni flèche).

La caverne est bâtie en surface (le terrain ne permet pas de souterrain) : un anneau de
hauts rochers avec deux entrées, **à ciel ouvert** pour que la caméra suive le joueur.
