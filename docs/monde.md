# Monde : maisons, lieux isolés, coffres, cachettes, heure et météo

## Où changer quoi

| Pour changer | Modifier |
|---|---|
| Tailles, couleurs, portes, fenêtres, meubles, forme des maisons | `BASE` et `VARIANTS` dans `src/world/home_catalog.gd` (voir « Formes de maisons ») |
| Formes par niveau de village (poids, minimum, maximum), nombre de maisons | `TIERS` dans `src/world/island_generator.gd` |
| Écarts entre maisons, puits, routes, rivière, remparts, voisines différentes | `HOUSING` dans `src/world/island_generator.gd` |
| Chalets, scieries, ruines, épaves, camps : nombre, zones, distances, pente, décor, habitants, butin | `PLACES` et `PROPS` dans `src/world/place_catalog.gd` |
| Forme d'une ruine, d'une épave ou d'un camp (murs, tentes, meubles, sol) | `HOMES` avec `blocks` dans `src/world/home_catalog.gd` ; dessin par matière dans `home_mesh.gd` |
| Objets de base et objets en bois | `BASIC_ITEMS`, `WOOD_ITEMS` dans `src/game/rules.gd` |
| Escaliers, parapets, galerie des remparts, tours, étages | `WALL`, `STAIR`, `TOWER`, `UPSTAIRS` dans `src/world/deck_plan.gd` |
| Caisses vers les toits : sortes de maisons, part par village, taille, écarts | `CRATES` dans `src/world/crate_plan.gd` ; dessin : `pile` (mêmes modèles que les caisses des maisons, `home_fittings.gd`) |
| Forme des toits, cheminées | `src/world/roof_plan.gd` (`roof` et `overhang` dans `HOMES`) |
| Coffres : portée, nombre d'objets par niveau, sortes tirées | constantes en tête de `src/game/chests.gd` |
| Objets posés au sol dans les villages | `count` dans `LOOT`, `src/game/rules.gd` |
| Nombre et emplacement des buissons | `BUSHES` dans `src/world/island_generator.gd` |
| Nombre et emplacement des hautes herbes | `GRASS_PATCHES` dans `src/world/island_generator.gd` |
| Pavés des bourgs (haute ville, place du puits) : aucun buisson ni herbe à se cacher n'y pousse | `paved`, `TOWN_PAVING_INSET`, `SQUARE_RADIUS` dans `src/world/ground_style.gd` |
| Quel modèle d'arbre, de buisson, de rocher, d'herbe ou de culture pousse où, jusqu'où se voit chaque forme, teintes | `src/view/nature_looks.gd` |
| Petites choses au sol (bruyère, champignons, coquillages, crabes) : où, combien, taille | `DETAILS` dans `src/world/ground_style.gd` ; aucune ne dépasse 25 cm (`tests/nature_test.gd`) |
| Quelle cachette couvre un homme debout, nouvelle sorte | `COVERS` dans `src/game/sim_ground.gd` |
| Vitesse accroupi, hauteur, portées réduites, conditions pour être caché | « Discrétion » dans `src/game/rules.gd` ; `HIDDEN_*` dans `bot_brain.gd` |
| Pose accroupie | `CROUCH` dans `src/view/body_motion.gd` (`docs/animations.md`) |
| Messages de soin refusé | `HEAL_REFUSALS` dans `src/ui/hud.gd` |
| Durée du jour, heures, sortes de temps et leurs chances, effet sur la vue | constantes en tête de `src/world/weather.gd` |
| Couleurs du ciel, force des lumières, pluie | constantes en tête de `src/view/ambience.gd` |
| Où se trouve chaque sorte de butin, part de maisons abandonnées, part à prendre sans voler | `INDOORS`, `VACANT`, `FREE_SHARE`, `LEAN`, `COURT_RINGS` dans `src/game/loot_table.gd` |

## Formes de maisons

| Forme | Sorte | Ailes | Étage | Villages |
|---|---|---|---|---|
| Chaumière | `hut` | 1 | non | hameaux |
| Longère | `hut_long` | 1, longue | non | hameaux |
| Chaumière en L | `hut_ell` | 2 | non | hameaux (rare) |
| Maison | `house` | 1 | non | bourgs |
| Maison longue | `house_long` | 1, longue | non | bourgs |
| Maison en L | `house_ell` | 2 | non | bourgs |
| Maison à étage | `house_two` | 1 | oui | bourgs |
| Maison en L à étage | `house_ell_two` | 2 | oui | bourgs, hautes villes |
| Manoir | `manor` | 1 | oui | hautes villes |
| Manoir en L | `manor_ell` | 2 | oui | hautes villes |
| Grande demeure à cour (en U) | `estate` | 3 | oui | hautes villes seulement |
| Taverne | `tavern` | 1 | non | hautes villes et hameaux du rivage, une chacun (voir `musique.md`) |

Ajouter une forme :

1. Une entrée dans `VARIANTS` (`home_catalog.gd`) : `base` (la sorte dont on reprend couleurs, matières, porte), puis seulement ce qui change. `wings` : une liste `[x0, z0, x1, z1, étages, sens du faîte]`, en parts de la demi-largeur et de la demi-profondeur (-1 à 1 ; +z est la façade, sens 0 = faîte le long de x, 1 = le long de z). La première aile porte la porte et l'escalier ; les autres partent de sa face arrière ou avant et la touchent. `furniture` et `above` (l'étage) : `[sorte, ancrage, décalage, taille, aile]`. Avec `wings` ou `window_gap`, les fenêtres `front`, `back`, `left`, `right` de la base sont oubliées (les fenêtres se répartissent seules tous les `window_gap` mètres).
2. Une ligne dans `TIERS[niveau].homes` : `[sorte, poids, minimum, maximum]` par village.
3. `tests/homes_test.gd` vérifie tout seul : niveau, emprise, murs, toits, et un bot qui va de la porte au coffre, à chaque pièce et à l'étage, puis ressort. Garder les passages entre ailes libres.

Meubles : ils longent les murs, sauf les tables. Règle d'Alexandre (29 déc. 2026) : une table n'est jamais collée à un mur, elle vit au milieu de la pièce avec ses bancs. Son ancrage est donc `Vector2(0, 0)` (le milieu de l'aile) et l'on en fait le tour. `BuildingPlan` regroupe une table et ses bancs (`ISLANDS`), pose un passage de bot à chaque coin (`AROUND`), déplace le « milieu » de la maison au bout de la table et écarte le butin qu'elle gêne, toujours hors de portée du dehors. `tests/overlap_test.gd` refuse une table à moins de 95 cm d'un mur ou dont on ne fait pas le tour, à toutes les tailles.

Une aile à étage demande que la maison ait `upstairs` (hauteur du plancher) et que l'escalier (`stair`, une entrée de `DeckPlan.UPSTAIRS`) tienne dans la première aile.

## Styles des bourgs, hautes villes et citadelle

Tout est dans `src/world/town_catalog.gd` : une entrée de `STYLES`, puis son nom dans `ORDER` (par niveau de village). `town_plan.gd` bâtit (terrasses, canal, douves, ponts, beffroi), `town_mesh.gd` dessine.

| Style | Où | Ce qui change |
| --- | --- | --- |
| `timbers` | les cinq bourgs | maisons autour d'une place pavée, beffroi à horloge, et depuis le 30 décembre 2026 une enceinte de pierre et de bois (52 m de rayon), ses portes et une église devant |
| `slate` | une haute ville | pierre claire, ardoise bleue, bannières bleues |
| `terraces` | une haute ville | deux terrasses de 3,2 m, cinq grands escaliers praticables, beffroi en haut |
| `canals` | une haute ville | douve d'eau autour du rempart, canal à gradins, deux ponts de pierre ; l'eau compte comme une rivière |

- La citadelle est l'entrée `CITADEL` : quatre portes, chacune avec son pont de pierre sur la douve rouge ; elles s'ouvrent toutes ensemble. La salle du trône garde sa porte unique.
- Les tours rondes (`IslandData.round_towers()`) sont des cylindres pour l'écran, la simulation et les bots.
- `GATE_LANE` (générateur) : une porte de ville est décalée ou élargie jusqu'à ce que la grille de marche y passe.
- Images : `tools/capture_towns.gd` (`--seed`, `--out`, `--only=slate,castle`, `--night`).

## Toits

`src/world/roof_plan.gd` est la seule description des toits (`BuildingPlan.make(b).roof`). Le dessin (`facade_mesh.gd`, `home_mesh.gd`), la collision à l'écran (`island_view.gd`), les flèches (`homes.gd`), la marche sur les toits (`decks.gd`), les cheminées et les caisses la lisent. Tout est dans le repère de la maison (x le long, z vers la façade, y = 0 au sol ; `Transform3D(Basis(Vector3.UP, b.rot), b.pos)` mène au monde).

Chaque pan est un polygone plan et convexe :

| Champ | Sens |
|---|---|
| `corners`, `outline`, `area` | ses sommets (sens direct vu du dessus), les mêmes en x et z, le rectangle qui l'entoure |
| `eave`, `ridge` | hauteur du haut des murs et du faîte (le bord du débord descend sous `eave`) |
| `pitch` | pente, en mètres par mètre |
| `axis`, `mid`, `side`, `reach` | faîte le long de x (0) ou de z (1), sa place en travers, côté du pan (+1 ou -1), distance du faîte au bord |
| `from`, `to`, `wing` | bouts du toit de son aile le long du faîte, numéro de l'aile |

`RoofPlan.covers(pan, x, z)` dit si le pan est là, `RoofPlan.height(pan, x, z)` à quelle hauteur, `RoofPlan.top(pans, x, z)` la hauteur du toit en un point. Entre ailes de même hauteur, les pans sont découpés en noues : deux pans ne se couvrent pas. Les lucarnes et le fronton sont un décor, sans collision. Un lieu à ciel ouvert n'a aucun pan.

## Décor des bourgs et de la cour

Deux sortes, et pas d'autre :

- **Plein** (charrettes, foin, tonneaux, caisses, bois de chauffage, étals, râteliers) : une boîte déclarée dans `PROPS`, la même pour la simulation, les bots, les flèches et l'écran. Contre le dos et les côtés des maisons, sur la place autour du puits, au pied des remparts de la cour. Il est placé en dernier (`village_decor.gd`), avec son hasard tiré du numéro d'île : rien d'autre ne se déplace. Il est refusé s'il approche une porte, une route, le puits, un rempart de bourg (escaliers), un buisson ou de hautes herbes, s'il bouche une fenêtre ou s'il coupe un chemin.
- **Sans collision** (`src/view/village_dressing.gd`, `shaders/ground.gdshader`) : terre battue ou dalles devant les portes, paille, pavés des bourgs riches, des places et de la cour, allées et tapis. Tout est plat ; les bannières de la cour et des manoirs sont plaquées aux murs, au-dessus des têtes.

| Pour changer | Modifier |
|---|---|
| Quel décor selon la richesse, combien, distances à respecter | `src/world/decor_catalog.gd` |
| Taille (collision) d'un décor, nouvelle sorte | `PROPS` dans `src/world/place_catalog.gd`, modèles dans `src/view/prop_looks.gd` |
| Quel modèle va où (plage, riche, château, ailleurs), pour les objets comme pour les coffres | styles et limites dans `src/world/island_styles.gd`, modèles dans `src/view/prop_looks.gd` et `src/view/chest_view.gd` |
| Puits, clôtures, portillons, lanternes, torches, réverbères | `FIXTURES` dans `src/view/prop_looks.gd` ; places : `island_view.gd` (`_well`), `countryside_view.gd` (`_fence`), `light_plan.gd` |
| Meubles des maisons, lanterne d'une porte, barres d'attache | modèles : `FURNITURE` dans `src/view/prop_looks.gd` ; taille, étirement et place : `src/view/home_fittings.gd` |
| Râteliers de la salle du trône | `BANNERS`, `RACK` et `RACK_GAP` dans `src/world/throne_hall.gd` |
| Pavés | `COBBLE_*` et `SQUARE_RADIUS` dans `src/world/ground_style.gd` |

Images : `tools/capture_villages.gd`, et `tools/capture_props.gd` pour chaque objet et chaque coffre à sa place. Les îles ont changé : version 3 du protocole réseau (5 depuis les maisons à ailes et les toits praticables).

## Escaliers, remparts, tours et étages

- On monte en marchant, sans sauter ni grimper. Les remparts des bourgs ont une galerie (4,5 m), un escalier à chaque bout de tronçon là où aucune maison ne gêne et des tours ouvertes dont la plateforme (8,5 m) se rejoint par une seconde volée. Les manoirs, les maisons à étage et la grande demeure ont un étage (3 m), ailes comprises, avec de vraies fenêtres et un butin. Les chaumières, maisons basses et chalets n'en ont pas.
- `deck_plan.gd` décrit planchers, volées, murets et points de passage ; `decks.gd` (simulation, bots), `deck_mesh.gd` (affichage, collisions) et les cases pleines du générateur en découlent. Un étage pour une autre maison : `upstairs` dans `HOMES` et une entrée dans `UPSTAIRS`.
- Plusieurs niveaux au même endroit : `SimGround.ground_y(x, z, pieds)` et `is_free(x, z, pieds)`. Sans hauteur des pieds, on reste au sol.
- Le serveur refuse qu'on s'élève en l'air sans avancer ; tomber est permis (sans dégât). Un cavalier qui prend un escalier met pied à terre (le cheval reste en bas), et on ne se met pas en selle en hauteur.
- Un pied d'escalier inaccessible à pied est refusé à la génération ; une tour qu'aucun escalier ne dessert n'est pas bâtie (le rempart reste). Dimensions : `WALL` et `TOWER` dans `deck_plan.gd`.
- Les bots montent et descendent par les points de passage (`Decks.route`) et suivent pendant 10 s un ennemi perdu de vue en hauteur. Ils ne sautent pas dans le vide. L'allié du duo suit son meneur en haut et redescend avec lui. Les gardes montent aussi (`climbs` dans `creature_catalog.gd`) ; les bêtes, les habitants paisibles et les cavaliers restent au sol.
- Les toits et les caisses passent par les mêmes mécanismes (voir ci-dessous).
- Le château n'a ni escalier ni plancher : il reste fermé jusqu'à l'ouverture des portes.

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_stairs.gd -- --seed=1 --out=captures`

## Caisses et toits

- Dans chaque village, environ une maison de plain-pied sur trois (chaumières et maisons : simples, longues ou en L) a des caisses empilées en marches contre le mur arrière de son corps principal. On monte en marchant (comme un escalier ; sauter marche aussi) jusqu'au bord du toit. Les maisons à étage et les manoirs n'en ont pas : le bord est trop haut (`high` dans `CRATES`).
- Tous les toits, débords compris, sont praticables : on y marche, on en descend ou on saute (sans dégât), et on peut y arriver d'un autre toit ou d'une tour. D'une aile à l'autre, on passe par la noue. Ils arrêtent les flèches.
- Le serveur refuse de s'élever en l'air et de passer à travers un toit (tomber dans une maison ou en sortir par le haut).
- Les bots montent et descendent par les caisses (poursuite, allié du duo, gardes), vont sur chaque aile par les points de passage de son faîte, et leurs chemins contournent les piles au sol. Ils ne sautent pas du toit.
- Le choix des maisons a son propre hasard, tiré du numéro d'île (`CratePlan.place`) : il ne déplace ni maisons ni départs ; il retire seulement les arbres qui gêneraient.
- Une nouvelle forme de maison n'a rien à déclarer ici : ses toits viennent de ses ailes ; il suffit d'ajouter sa sorte à `CRATES.kinds` si elle est de plain-pied.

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
- À l'écran, il se tient à 12 cm de son mur (`WALL` dans `src/view/chest_view.gd`) et son couvercle s'arrête juste avant le mur, quel que soit son modèle : l'angle se calcule d'après la forme du couvercle. Serré entre un mur et un meuble, il est un peu plus petit. `tests/props_test.gd` ouvre un coffre dans chaque sorte de maison, maisons des villages côtiers comprises, et vérifie que rien ne passe à travers ce qui est dessiné.
- Dans une maison habitée, l'ouvrir est un vol (mêmes témoins et avis de recherche) et le contenu reste à la maison. Maison abandonnée, chalet, scierie : jamais.
- Contenu tiré au début de la partie, selon le niveau du village (listes de `Rules.LOOT`), la liste du lieu, ou le secteur du lieu (`chest_sector` : ruines, épaves, et un niveau de plus pour les camps).
- Les bots les ouvrent quand ils passent à moins de 16 m, après le butin au sol.
- Le serveur envoie les numéros des coffres ouverts proches et l'invite (`me.chest_near`) ; `island_view.gd` relève les couvercles.

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_places.gd -- --seed=1 --out=captures`

## Entrer dans les maisons

- Toutes les formes de maisons, les chalets et les scieries ont une porte ouverte, des fenêtres et des meubles ; les maisons de village ont un feu. Les murs et la base des tours restent pleins ; le donjon est la salle du trône (`creatures.md`).
- `building_plan.gd` décrit chaque maison (murs, trous, meubles, points de butin). La simulation (`homes.gd`), la collision et l'affichage (`home_mesh.gd`) en découlent : ne jamais ajouter un mur à un seul endroit.
- Dans `IslandData.blocked`, 1 = plein, 2 = près ou dans une maison : `SimGround.is_free` et `NavGrid` y utilisent les murs exacts.
- On tire par les portes et les fenêtres, on ne passe que par la porte.
- Les meubles longent les murs : le milieu reste libre. D'une aile à l'autre, les bots suivent les points de passage du plan (`nodes`, puis `Homes.links`). La cour d'une maison à ailes est dehors.
- Les petits détails de façade sont dans le menu dessin : sans ombre, et cachés au-delà de `facade_range` (`display_settings.gd`). L'intérieur (lames du plancher, charpente, meubles, couvercles des coffres) est à part, en morceaux de 24 m cachés au-delà de `interior_range`. Coût d'une image dans les hautes villes : `tools/bench_view.gd` (commande en tête du fichier).
- Armures, boucliers et armes d'un village sont posés dans ses maisons, à plus de 2,5 m du dehors : il faut entrer pour les prendre. Une partie des maisons est abandonnée : s'y servir n'est pas un vol, et quand le butin libre manque les armes et armures suivantes vont de préférence dans l'une d'elles. Chaque village a au moins un objet gratuit. Dehors, seuls les vivres, les soins et les flèches attendent contre un mur ou près du puits (`tests/creatures_test.gd` le vérifie). Ailleurs : aux départs, une arme au pied d'un arbre ; dans la salle du trône du château ; dans les lieux isolés, une partie du butin attend dans leur cour.

## Discrétion

- **C** (touche physique, en partie) : s'accroupir ou se relever. En promenade, C reste « descendre » en vol. Courir ou sauter relève ; frapper, viser, garder, rouler, vaciller ou nager relève le temps du geste. Le serveur décide (`MatchSim._crouches`), le client n'envoie que l'envie (`crouch`).
- Accroupi : 1,9 m/s au plus, corps et tête 40 cm plus bas (les flèches passent au-dessus, la zone de tête suit).
- **Caché** (`MatchSim.is_hidden`) : dans un buisson (debout ou accroupi) ou, accroupi seulement, dans les hautes herbes ; lentement, sans coup donné ni reçu depuis 3 s. Un bot ou une créature ne remarque alors qu'à 4 m (10 m pour un bot qui le suivait déjà).
- **Champs** : les cultures cachent aussi debout, comme un buisson (`COVERS` dans `sim_ground.gd`). Elles arrêtent en plus la vue des bots et des créatures : à plus de 2 m de cultures entre les deux, ils ne remarquent personne (`crops_between`, `THICK` dans `crop_plan.gd`).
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

La caverne du troll est creusée dans une montagne (`massif` dans `lair_catalog.gd`).
`massif.gd` relève le terrain autour d'une salle plate (36 m libres), avec une falaise tout
autour (on ne monte pas sur le massif) et une gorge jusqu'à l'entrée ; il choisit un terrain
à l'écart des routes et des rivières, de préférence au flanc d'un relief, dont la salle et
l'entrée se rejoignent à pied. Le terrain ne permet pas de surplomb : la voûte, le sommet, la
galerie et la bouche sont dessinés par `cave_mesh.gd`. Cette voûte arrête les flèches et la
vue (`Massif.ray_hit`), et retient la caméra côté client ; on n'y marche pas. Sous la roche,
la lumière ambiante baisse (`CAVE_DIM`, `ambience.gd`), la pluie ne tombe pas, et les
braseros (`fires`) brûlent jour et nuit, aussi en qualité minimale.

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_cave.gd -- --seed=1 --out=captures [--quality=minimal] [--kind=goblin_warren] [--nth=2]`

## Les grottes

En plus de la caverne du troll (une grande salle, l'arène du boss) : des réseaux de galeries,
de salles et d'embranchements sous la montagne. Tout est dans `cave_catalog.gd` :

- `LAYOUTS` : les plans, en cases de 4 m (couloirs `ways`, salles `rooms` avec leur rôle,
  entrées `mouths`), tournés et retournés au hasard. `warren` (3 entrées, 5 salles), `passage`
  (droit au travers) et `elbow` (deux flancs voisins).
- `CAVES` : « Terrier des gobelins » (deux par île, toujours au moins un), « Boyaux des
  chauves-souris », « Antre des araignées ». Pour ajouter une grotte, ajouter une entrée.
- `SHAPE`, `TORCHES`, `PATROL`, `LOOT` : forme, éclairage, rondes et butin. Monstres et butin
  dépendent du niveau du secteur (`zone_tier`) : faibles sur la côte, forts vers le centre.
  Les armes uniques restent aux boss.
- Chaque grotte cache aussi un coffre (`CHEST`) dans un coin de la salle la plus loin des
  entrées (`cave_loot.gd`), en plus du butin au sol.

| Fichier | Rôle |
|---|---|
| `cave_plan.gd` | choisit la place : jamais sur une route, un bâtiment ou une rivière, et refusée si une salle ou une entrée n'est plus reliée à pied au reste de l'île |
| `cave_net.gd` | creuse le réseau dans le relief, dit où est la roche (murs, flèches, vue) |
| `cave_net_mesh.gd` | dessine la paroi, le sol, les étais, les torches et la face des entrées |

Le relief est une carte de hauteurs : les galeries y sont des tranchées, et la montagne
au-dessus (`data.caps`) est dessinée par-dessus. On ne marche donc pas sur la montagne, et
deux galeries ne passent pas l'une sur l'autre. Les cases contre la paroi sont fermées aux
chemins des bots et des créatures (`net.edges`), qui restent au milieu des galeries.

Sur la carte, la montagne garde son vrai relief et chaque entrée porte une petite arche
(`src/ui/map_marks.gd`).

## Contenu ajouté le 26 décembre (soir)

- **Bois** : six taches de forêt bien plus serrées (`WOODS` dans `src/world/island_generator.gd` : bandes, rayon, serrage).
- **Épave des naufrageurs** : deux par île au plus, près de l'eau, gardées (`"wrecker_wreck"` dans `src/world/place_catalog.gd` ; `wrecker` et `wreck_master` dans `src/creatures/creature_catalog.gd`). Le maître laisse un sabre d'abordage, et parfois une longue-vue. Les épaves simples restent sans garde.
- **Armes** : marteau de guerre (villages riches), hallebarde (villages moyens et riches), toutes deux à deux mains, et sabre d'abordage (maître naufrageur seulement). Fiches dans `WEAPONS` (`src/game/rules.gd`).
- **Longue-vue** : objet qui prend une case d'arme (au pied des tours en ruine, dans les villages moyens et riches, parfois sur un maître naufrageur). Tenir la garde ou l'attaque pour regarder à travers : vue rapprochée, à la première personne ; le repère posé vise ce qu'on regarde. `"scope"` dans `WEAPONS`, lentille dans `src/ui/spyglass_view.gd`.

## Campagne : bosquets et fermes

Réglages : `src/world/countryside_catalog.gd` ; pose : `countryside.gd` (après tout le reste, avec
son propre hasard) ; dessin : `src/view/countryside_view.gd`. Maquettes 44 et 45.

- **Bosquets** : arbres géants, marais aux lucioles (mares peu profondes, passerelle de planches,
  herbes où s'accroupir), cercle de pierres levées autour d'un cristal en forêt d'automne. Les
  troncs, pierres, cristal et meules sont des entrées de `IslandData.TRUNKS` : ils arrêtent pas et
  flèches, et se voient à toutes les distances dans tous les affichages.
- **Fermes** : entrée « farm » de `PlaceCatalog` (maison à colombages, grange rouge, coffre,
  moutons), plus meules, champ de blé, verger de pommiers et clôtures. Les clôtures n'ont pas de
  collision : on les enjambe, personne n'y reste coincé.
- Images : `tools/capture_countryside.gd`.

## Villages côtiers

Chaque île a deux villages au bord de la mer, choisis par Alexandre le 28 décembre 2026 : 39.1 « Les Coques renversées » (`coques`) et 39.3 « La Grande Baleine » (`baleine`). Chacun prend la place du hameau le plus proche ; les autres ne bougent pas.

| Quoi | Où |
|---|---|
| Choix du rivage, habitants, pontons et taverne-navire | `src/world/coast_catalog.gd` |
| Maisons où l'on entre : pièces, meubles, porte | `src/world/coast_homes.gd` |
| Relief, chemins, places des maisons, murs et arbres | `src/world/coast_layouts.gd`, écrit par `tools/concepts/ia/lieux/plans.py` : ne pas le changer à la main |
| Pose sur l'île | `src/world/coast_plan.gd` |
| Modèle, feux, fumées, reflets | `src/view/site_model.gd`, `site_view.gd`, `site_settings.gd` |

Un village regarde le sud, l'est, le nord ou l'ouest, pour que sa grève suive la grille de l'île. Son modèle dessine tout, murs et toits compris (`"made": true` dans une maison ou un ouvrage) ; le jeu y ajoute les meubles, le puits, les coffres et les gens, et calcule murs, planchers et flèches avec ses propres boîtes. Ces boîtes viennent du même script que le modèle : les deux vont toujours ensemble.

- **Toits bombés** : `"knee"` (place de la cassure, ce qu'elle dépasse la pente droite, en parts de la demi-largeur) donne deux pans par versant, comme une coque retournée (`roof_plan.gd`). Les pignons montent jusqu'à ce toit (`gable_top`) : une flèche ne passe pas entre les deux.
- **Talus de tourbe** : les ateliers de la Baleine s'adossent à un vrai talus ; on ne marche pas dans l'herbe (`P.banks`, `cote_3.py`).
- **Coques amarrées** : `"moored"` d'un ponton, le pont où l'on peut sauter. Le navire du modèle a un vrai pont à la même hauteur (`deck` dans `marine.py`).
- **Rochers** : ceux de plus d'un mètre au sec arrêtent pas et flèches (`cover` dans `cote_1.py`).

Changer un village : modifier `cote_1.py` ou `cote_3.py`, puis suivre « Les lieux d'un seul tenant » dans `docs/modeles.md`. En ajouter un : une entrée dans `VILLAGES` et son plan dans `coast_layouts.gd`.

## Écuries

Une par ferme et par village (`src/world/stable_plan.gd`, réglages dans `stable_catalog.gd`, bâtiment
« stable » de `home_catalog.gd`), posées après tout le reste avec leur propre hasard. Devant la porte, un
ou deux chevaux attachés (`population.gd`), de la qualité de la zone, assez loin de la barre pour brouter
sans y passer la tête (`BACK`, une distance par monture) ; leur nombre suit le réglage des
chevaux. On ne monte pas à l'intérieur (comme dans toute maison).

## Les cavernes sur la carte

La carte et la mini-carte les dessinent comme des montagnes ordinaires (`map_relief.gd`, le relief du jeu
ne change pas) ; seules leurs portes sont marquées (`ui/map_marks.gd`).
