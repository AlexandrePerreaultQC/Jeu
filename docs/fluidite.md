# Fluidité

But : une partie à 50 sans à-coups, même sur un PC modeste.

## Ce qui fait la fluidité

- **La partie se calcule sur un autre cœur** (`src/net/server_thread.gd`), hors ligne (`match_runner.gd`) et chez celui qui héberge une salle (`room.gd`). L'image n'attend jamais un tic. Pendant un calcul, ne pas toucher à `server` : passer par `send()` et `poll()`, ou par `thread.later()` dans la salle. L'entraînement, le serveur dédié et les tests restent sur le fil principal. `--sans-fil` coupe ce partage pour comparer.
- **Les silhouettes se préparent pendant le chargement** (`src/view/warmup.gd`) : chaque arme, chaque bête des catalogues et chaque effet des pouvoirs est dessiné une fois derrière l'écran de chargement. Rien à ajouter pour un nouveau. Les boss qui n'habitent pas cette île sont passés (`src/world/boss_versions.gd`).
- **Le décor aussi** (`src/view/scenery_samples.gd`) : un échantillon de chaque matière de l'île, puis tout repasse devant une lampe et un projecteur, car la carte graphique prépare à part chaque matière selon ses lumières. Ce qui naît plus tard dans la partie (éclat, écriteau, effet) doit être montré dans `warmup.gd`.
- **Aucun réglage global d'éclairage ne passe par zéro** : couper l'ombre du soleil (`shadow_enabled`) ou la brume côté soleil (`fog_sun_scatter`) en pleine partie fait tout préparer une seconde fois, d'un coup. Mesures : `tools/bench_sky.gd` (un jour accéléré), `tools/bench_walk.gd`, `tools/bench_boss.gd`, `tools/bench_meteor.gd` (la chute de la météorite), avec une copie de Godot sous un nouveau nom et un dossier utilisateur vide.
- **L'herbe et les petits objets du sol se calculent à part** (`src/view/ground_details.gd`), morceau par morceau, puis se posent d'un coup.
- **La netteté suit la carte graphique** (`src/view/sharpness.gd`) : au-delà de `slow_ms`, l'image 3D perd un cran ; elle le reprend dès qu'il tiendrait. L'interface reste nette. Bornes : `SHARPNESS` dans `src/view/display_settings.gd`.
- **On ne dessine que les morceaux regardés** : murs par 64 m, relief et arbres par 256 m (`WALL_CHUNK`, `TERRAIN_CHUNK`, `PROP_CHUNK` dans `src/world/island_view.gd`). Les détails de murs (`WALL_CRUMBS`) plus petits qu'un point de l'écran ne sont pas dessinés. Des morceaux plus petits coûtent plus d'appels de dessin au processeur : relief et arbres en 128 m l'ont ralenti de 40 % sur un vrai PC, sans rien gagner à l'image.
- **Les images de 1024 points et plus restent compressées dans la carte graphique** (`tools/blender/graver.gd`) : celles des bêtes et des tenues y prennent six fois moins de mémoire. Les plus petites, en WebP (races, trolls, boss), pèsent peu à télécharger mais pas dans la carte : ne préparer que celles qui serviront.
- **La brume du dragon a moins de bouffées sur les affichages léger et minimal** (`puff_share`), chacune plus opaque pour un voile d'ensemble proche.
- **Le tic écarte d'abord ce qui n'a rien à faire** : bêtes endormies, comptes à zéro, combattants loin de la montagne du dragon. Un calcul ajouté à chaque être et à chaque tic commence par un test bon marché. Pendant que bots et bêtes réfléchissent, `hold_still()` (`src/game/match_sim.gd`) garde les places relevées une fois : ils n'écrivent que des intentions, jamais une place.

## Le chargement

- **L'île se prépare dès l'écran de départ** (`prepare_ahead` dans `src/main.gd`, `src/game/next_match.gd`), comme pendant l'écran de fin. D'autres réglages, une partie en réseau : elle est abandonnée en route.
- **Son décor se construit ensuite dans un fil, derrière l'écran de départ** (`src/view/view_maker.gd`, `_work_ahead` dans `src/main.gd`) : au clic, la partie le reprend. Une seule construction à la fois : avant d'en faire une sur place, `ViewMaker.settle()`. Ne jamais attendre ce fil autrement : il a besoin que l'affichage avance.
- **La page de chargement dit le vrai avancement** (`src/ui/loading_page.gd`, son drakkar dans `loading_sea.gd`) : chaque étape annonce sa part (`tell`) à `src/game/load_steps.gd`, où `SHARES` donne sa place dans le total ; les parts à l'intérieur d'une étape sont dans `_run` (`island_generator.gd`) et `BUILD_STEPS` (`island_view.gd`). Une étape nouvelle ou bien plus longue : mesurer, puis corriger ces nombres. Ce qui était prêt avant le clic ne compte pas.
- **Rien de long ne se fait sur place derrière cette page** : elle se figerait. Le décor d'une île neuve s'y bâtit donc aussi dans un fil, même hors ligne.
- **Une île d'avance reste sur le disque d'un lancement à l'autre** (`src/game/island_store.gd`, `user://ile-prochaine.dat`, environ 2 Mo) : elle ne sert qu'une fois, et part si le numéro de version du jeu a changé. Rien n'est gardé dans l'éditeur, où le générateur change sans que ce numéro bouge.
- **Le relief, les maisons et les formes allégées se calculent sur plusieurs cœurs** (`_spread`, au plus `lanes` à la fois, dans `island_view.gd`). Ce qui y passe ne fait que lire l'île et ne touche à aucun nœud ; l'ordre des morceaux, donc l'île, reste le même.
- **La montagne du dragon s'essaie à moindre coût** (`src/world/dragon_plan.gd`) : une marche sur l'île (`walk_field`) est ce qui coûte le plus. Vérifier d'abord ce qui est rapide, donner à `until` les cases voulues pour s'arrêter dès qu'elles sont atteintes, et réutiliser les obstacles déjà calculés.

Aucun de ces réglages ne change ce qu'un joueur caché laisse voir : les distances des arbres, des buissons et des champs restent celles du profil « normal ».

## Mesurer

| Outil | Mesure |
|---|---|
| `tools/bench_match.gd` | durée de chaque image d'une vraie partie, au milieu des combats |
| `tools/bench_gpu.gd` | temps de la carte graphique, par famille de décor (sur un vrai PC) |
| `tools/bench_load.gd` | étapes du chargement, décor selon le nombre de cœurs |
| `tools/count_view.gd` | triangles et appels de dessin, sans carte graphique |

Les commandes sont en tête de chaque fichier. Les durées dépendent de la machine : comparer deux versions l'une après l'autre, rien d'autre ne tournant. Test : `tests/fluid_test.gd`.
