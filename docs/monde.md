# Monde : maisons, buissons, heure et météo

## Où changer quoi

| Pour changer | Modifier |
|---|---|
| Tailles, couleurs, portes, fenêtres, meubles, nouvelle sorte de maison | `HOMES` dans `src/world/home_catalog.gd` |
| Nombre et sorte de maisons par village | `TIERS` dans `src/world/island_generator.gd` |
| Nombre et emplacement des buissons | `BUSHES` dans `src/world/island_generator.gd` |
| Conditions pour être caché | `HIDE_*` dans `match_sim.gd`, `HIDDEN_*` dans `bot_brain.gd` |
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

## Se cacher dans un buisson

`MatchSim.is_hidden(f)` : dans un buisson, vitesse d'au plus 2,1 m/s, sans coup donné ni reçu depuis 3 s. Un bot ne remarque alors le combattant qu'à moins de 4 m, ou 10 m s'il le suivait déjà. Le joueur caché voit « Caché » et son buisson devient à moitié transparent, chez lui seulement. L'accroupissement s'ajoutera ici.

## Heure et météo

`weather.gd` calcule tout à partir du numéro de l'île, du numéro de partie et du temps : aucun message réseau.

- Un jour dure 14 minutes. La partie commence entre 8 h et 11 h, la nuit tombe vers la 5e à la 7e minute et dure environ 5 minutes.
- Le temps change toutes les 100 à 220 secondes : clair, nuages, pluie, averse, brouillard. On débarque toujours au sec.
- Portée de vue des bots : moitié moins la nuit, 40 % de moins dans le brouillard, 20 % de moins sous l'averse, jamais sous 35 %.

`ambience.gd` applique l'état au ciel, au soleil ou à la lune, au brouillard, à la pluie et aux feux des quatre maisons les plus proches.

Images : `xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_world.gd -- --seed=1 --out=captures`
