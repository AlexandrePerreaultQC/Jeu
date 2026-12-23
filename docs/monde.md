# Monde : maisons, cachettes, heure et météo

## Où changer quoi

| Pour changer | Modifier |
|---|---|
| Tailles, couleurs, portes, fenêtres, meubles, nouvelle sorte de maison | `HOMES` dans `src/world/home_catalog.gd` |
| Nombre et sorte de maisons par village | `TIERS` dans `src/world/island_generator.gd` |
| Nombre et emplacement des buissons | `BUSHES` dans `src/world/island_generator.gd` |
| Nombre et emplacement des hautes herbes | `GRASS_PATCHES` dans `src/world/island_generator.gd` |
| Aspect des hautes herbes | `GRASS_*` dans `src/world/island_view.gd` |
| Quelle cachette couvre un homme debout, nouvelle sorte | `COVERS` dans `src/game/sim_ground.gd` |
| Vitesse accroupi, hauteur, portées réduites, conditions pour être caché | « Discrétion » dans `src/game/rules.gd` ; `HIDDEN_*` dans `bot_brain.gd` |
| Pose accroupie | `CROUCH_*` dans `src/view/combat_anim.gd` |
| Ce qui se grimpe, vitesse, endurance, tolérances du serveur | « Escalade » dans `src/game/rules.gd` |
| Pose d'escalade | `CLIMB_*` dans `src/view/combat_anim.gd` |
| Messages de soin refusé | `HEAL_REFUSALS` dans `src/ui/hud.gd` |
| Durée du jour, heures, sortes de temps et leurs chances, effet sur la vue | constantes en tête de `src/world/weather.gd` |
| Couleurs du ciel, force des lumières, pluie | constantes en tête de `src/view/ambience.gd` |
| Où se trouve chaque sorte de butin, part de maisons abandonnées | `INDOORS`, `VACANT`, `LEAN`, `COURT_RINGS` dans `src/game/loot_table.gd` |

## Entrer dans les maisons

- Cabanes, maisons et manoirs ont une porte ouverte, des fenêtres, des meubles et un feu. Le donjon, les tours et les murs restent pleins.
- `building_plan.gd` décrit chaque maison (murs, trous, meubles, points de butin). La simulation (`homes.gd`), la collision et l'affichage (`home_mesh.gd`) en découlent : ne jamais ajouter un mur à un seul endroit.
- Dans `IslandData.blocked`, 1 = plein, 2 = près ou dans une maison : `SimGround.is_free` et `NavGrid` y utilisent les murs exacts.
- On tire par les portes et les fenêtres, on ne passe que par la porte.
- Les meubles longent les murs : le milieu reste libre, ce qui permet aux bots de marcher droit une fois entrés.
- Armures, boucliers et la plupart des armes d'un village sont dans ses maisons, à plus de 2,5 m du dehors : il faut entrer pour les prendre. Une partie des maisons est abandonnée : s'y servir n'est pas un vol. Dehors, soins, flèches et quelques armes sont posés contre un mur ou près du puits ; aux départs, au pied d'un arbre ; dans la cour du château, au pied du donjon ou des remparts.

## Escalade

- À pied, **Espace tenu en avançant contre un mur** : on monte à 2,6 m/s pour 12 d'endurance par seconde. Lâcher, ou n'avoir plus de souffle, fait retomber (sans dégâts). On ne frappe, ne garde, ne tire ni ne se soigne agrippé.
- Se grimpent : maisons (jusque sur les toits, praticables) et murailles de bourg (on tient sur leur sommet). Pas le château, les tours, les puits, les arbres ni les rochers ; pas à cheval. Une nouvelle sorte : son nom dans `Rules.CLIMBABLE` (forme prise de sa taille et, pour une maison, de la pente de son toit).
- Le serveur juge (`MatchSim._height_allowed`) : un humain ne monte que d'un saut au-dessus d'un appui, ou contre un mur grimpable en le demandant (`climb`) avec du souffle, pas plus vite que l'escalade ; en l'air, le plafond redescend. Portes fermées, rien ne s'élève à moins de 8 m de l'enceinte du château.
- Les bots ne grimpent pas. Sans arme de tir qui l'atteigne, ils ignorent un joueur en hauteur au lieu de rester à ses pieds. Les gardes et les bêtes, eux, attendent en bas.

## Discrétion

- **C** (touche physique, en partie) : s'accroupir ou se relever. En promenade, C reste « descendre » en vol. Courir ou sauter relève ; frapper, viser, garder, rouler, vaciller ou nager relève le temps du geste. Le serveur décide (`MatchSim._crouches`), le client n'envoie que l'envie (`crouch`).
- Accroupi : 1,9 m/s au plus, corps et tête 40 cm plus bas (les flèches passent au-dessus, la zone de tête suit).
- **Caché** (`MatchSim.is_hidden`) : dans un buisson (debout ou accroupi) ou, accroupi seulement, dans les hautes herbes ; lentement, sans coup donné ni reçu depuis 3 s. Un bot ou une créature ne remarque alors qu'à 4 m (10 m pour un bot qui le suivait déjà).
- Accroupi à découvert : bots, créatures et habitants remarquent à 70 % de leur portée. Un bot qui suivait déjà ne perd pas sa cible pour autant.
- Vol accroupi : un témoin ne le voit qu'à 8 m au lieu de 16, et de dos à 1,5 m au lieu de 3.
- L'écran dit « Caché » ou « Visible » (et « accroupi »). La touffe ou le buisson du joueur devient à moitié transparent, chez lui seulement.
- Les bots ne s'accroupissent pas encore.

## Heure et météo

`weather.gd` calcule tout à partir du numéro de l'île, du numéro de partie et du temps : aucun message réseau.

- Un jour dure 14 minutes. La partie commence entre 8 h et 11 h, la nuit tombe vers la 5e à la 7e minute et dure environ 5 minutes.
- Le temps change toutes les 100 à 220 secondes : clair, nuages, pluie, averse, brouillard. On débarque toujours au sec.
- Portée de vue des bots : moitié moins la nuit, 40 % de moins dans le brouillard, 20 % de moins sous l'averse, jamais sous 35 %.

`ambience.gd` applique l'état au ciel, au soleil ou à la lune, au brouillard, à la pluie et aux feux des quatre maisons les plus proches.

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_world.gd -- --seed=1 --out=captures`
