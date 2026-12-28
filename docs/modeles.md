# Modèles peints (Blender)

Tous les modèles sont créés par code dans `tools/blender/`. Les textures aussi, sauf huit matières (sol, murs, toits, écorce) tirées de photos en domaine public : `photos.py`, sources dans [credits.md](credits.md). Ambiance de fantastique rustique (formes simples, peinture à gros grain, lumière chaude) avec une identité propre : ne reprendre aucun personnage, symbole, texture ou silhouette d'un autre jeu.

## Refaire

1. `python3 -m venv v && v/bin/pip install bpy pillow scipy`
2. `v/bin/python tools/blender/<script>.py assets/style` (un script par famille, ci-dessous)
3. `godot --headless --path . -s tools/blender/graver.gd` : range tout dans `assets/decor/`, que le jeu lit sans import, avec des formes allégées pour le lointain. Pour ne refaire qu'une famille : `-- --seulement=corps,equipement,gobelins`. Pour lire les modèles ailleurs que dans `assets/style` : `--depuis=<dossier>`.

| Script | Contenu | Montage dans le jeu |
|---|---|---|
| `photos.py` | photos de matières (à lancer après `textures.py`, dont il remplace huit images), puis `graver.gd` | `src/view/decor.gd` |
| `nature.py`, `textures.py` | arbres, buissons, rochers, images du sol et des murs | `src/view/decor.gd` |
| `corps.py` | corps en pièces articulées (buste, bassin, bras, avant-bras, cuisse, tibia, pied, poings), vêtements, tête | `src/view/body_parts.gd`, `body_rig.gd` |
| `equipement.py` | armures, bottes, coiffures, tenues de métier | `body_parts.gd` (`ARMOR`, `BOOTS`), `resident_view.gd` (`HATS`, `TRADES`) |
| `perso.py` | visage féminin, coiffures et barbes de la personnalisation (image `perso`) | `cosmetics.gd`, `body_rig.gd` |
| `armes.py` | armes et boucliers (la lame-sangsue et l'écu maudit sont refaits avec le butin des boss, plus bas) | `loot_view.gd` (`WEAPONS`, `SHIELDS`) |
| `betes.py`, `cheval.py` | le coursier et le destrier, et les anciens animaux, remplacés par les races (plus bas ; `DROPPED` dans `graver.gd` ne les range plus). Chaque patte en trois pièces (haut, bas, pied) ; lit ses cotes dans `SHAPES` de `animal_view.gd`. Les chevaux sont dans `cheval.py` (tronc `TRUNK`, muscles `MUSCLES`, jambes, tête, crins). Pour juger une forme en quelques secondes : `betes.py <dossier> --seulement=horse --apercu` (sans peinture) | `animal_view.gd` |
| `monstres.py` | le rocher que lancent les boss (l'ancien troll, l'ancien sorcier, l'ancien chevalier, la chauve-souris et l'araignée ne sont plus rangés) | `zone_things.gd` |
| `gobelins.py` | gobelins : membres, coiffures, parure du chef | `goblin_view.gd` (`HEADGEAR`, `GRIP`), `body_rig.gd` (« atlas ») |
| `autels.py` | les trois autels de brume : socle, bassin, dalles, pierres levées et leurs runes ; sans image, la pierre est peinte par `shaders/power_stone.gdshader` (couleurs : `altar` dans `src/powers/power_looks.gd`) | `src/view/powers/altar_view.gd` |
| `sommet.py` | statues, stèle, porte de glace, nid, œuf (image `sommet`) ; sa lame de givre est refaite avec le butin des boss, plus bas | `dragon_site_view.gd` |

## Les trois trolls

Le troll des cavernes (mousse), le troll des épaves et le troll des clochers sont bien plus détaillés que les autres et ne viennent pas de `tools/blender/` : `tools/concepts/ia/troll/opus_1.py` (mousse), `opus_2.py` (épaves) et `opus_3.py` (clochers).

1. `python opus_N.py <copie du jeu> <dossier> leger`
2. `python integrer.py <dossier> <mousse|epaves|clochers> <copie du jeu>`
3. `godot --headless --path . -s tools/blender/graver.gd -- --seulement=troll_<thème>,massue_<thème>`

Dans `boss_view.gd`, chaque troll a son entrée de `SHAPES` (pièces, image, massue, lumières) : la figure `troll` est celui de la mousse, `troll_epaves` et `troll_clochers` les deux autres. Pour que le zip Mac reste sous la limite de GitHub, `graver.gd` allège de moitié leurs mailles sauf le visage (`HEAVY_FACE`), réduit leurs images (`HEAVY`, en WebP), ne leur donne pas de formes lointaines et ne range plus le troll d'origine de `monstres.py` (`DROPPED`). Ne pas baisser `LIGHT_SHARE` (`opus_lib.py`) : à 0,30, le torse du troll des clochers se troue.

## Les boss 22 à 25 et leur butin

Les deux sorciers, les trois chevaliers, l'idole d'obsidienne et les trois dragons viennent aussi de `tools/concepts/ia/` (un script par choix, les outils des trolls). Ils gardent les pièces et les articulations du jeu. Python : `pip install bpy pillow scipy meshoptimizer`.

1. `python tools/concepts/ia/sorcier/opus_1.py <copie du jeu> <modèles>/sorcier-1` (de même `chevalier/`, `golem/`, `dragon/`) ; `python tools/concepts/ia/butin/armes.py <copie du jeu> <modèles>/butin` pour les quatre pièces de butin qu'aucun boss ne porte, et `python tools/concepts/ia/butin/reliques.py <copie du jeu> <modèles>/reliques` pour la lame-sangsue, l'écu maudit et la lame de givre (`brouillon` à la fin : plus grossier, en deux minutes ; un nom de pièce : elle seule).
2. `python tools/concepts/ia/integrer_boss.py <modèles> <copie du jeu> sorcier_menhirs` : allège (`alleger.py` : ce que personne ne voit d'abord, puis ce qui se voit le moins ; triangles et parties à garder dans `MODELS`), donne ses noms à la famille et ajoute ce que lancent ses attaques (`projectiles.py`).
3. `godot --headless --path . -s tools/blender/graver.gd -- --seulement=sorcier_menhirs` (une nouvelle silhouette a d'abord besoin de son entrée dans `PARTS` de `boss_flex.gd` : où son buste, sa tête et sa robe plient ; voir `animations.md`)
4. Regarder : `tools/concepts/ia/portraits.gd` (le boss seul, de jour et de nuit), `tools/concepts/ia/butin/photo.gd` (une pièce de butin seule), `tools/capture_attaques.gd` (chaque attaque).

Un boss compte 17 000 à 25 000 triangles et pèse 250 à 390 Ko à télécharger, image comprise, sans formes lointaines (`BOSSES` dans `graver.gd`). Son image de 896 points prend 4 Mo dans la carte graphique : `warmup.gd` ne prépare que les boss présents sur l'île (`boss_versions.gd`). Ses lumières sont dans `SHAPES` (`boss_view.gd`) et `LOOKS` (`dragon_view.gd`), portées par `body_lights.gd`.

## Les races de bêtes

Les vingt races choisies par Alexandre (`styles.md`) sont faites par `tools/concepts/ia/betes/` : un script par bête, les outils des trolls (`opus_lib.py`), `monture.py` pour le corps commun des chevaux. Elles gardent les os et les pièces du jeu, donc ses gestes. Python : `pip install bpy pillow scipy numba pyfqmr`. Une race prend une à trois minutes.

1. `PYTHON=<python> tools/concepts/ia/betes/finir.sh <copie du jeu> <dossier> 30.1 30.2` : les modèles, en pleine qualité. Pour le jeu, `MODE=leger` devant : deux fois moins de triangles, sans différence à l'œil (`atelier.py`).
2. `python tools/concepts/ia/betes/integrer.py <dossier> <dossier 2> 30.1 30.2` : donne à chaque modèle le nom de sa race (`CHOSEN`), et aux montures les matières qui prennent la robe du cavalier.
3. `godot --headless --path . -s tools/blender/graver.gd -- --depuis=<dossier 2> --seulement=loup_gris,loup_enchaine`
4. Regarder : `tools/capture_breeds.gd -- --out=<dossier> --races=loup_gris` (de jour, de nuit, de loin, dans chaque robe, montée).

Les pattes d'araignée ont trois os et les ailes deux parties : leurs cotes sont en tête de `src/view/cave_beast_view.gd`, que `grottes.py` relit. Les os des autres sont dans `SHAPES` de `animal_view.gd`.

Une race pèse environ 230 Ko à télécharger, image comprise. De près elle compte 13 000 à 27 000 triangles (deux à cinq fois plus que l'ancien animal), à 25 m autant que lui, à 50 m moins.

## Le poids des pièces

Le zip Mac approche la limite de GitHub (104,8 Mo). `graver.gd` range donc chaque pièce tassée (`src/view/packed_mesh.gd`) : deux fois moins lourde que la ressource ordinaire, à moins d'un millimètre près. Le jeu les déplie toutes derrière l'écran de chargement, sur tous les cœurs (`Body.prepare()`). Les images des races, des trolls et des boss sont en WebP (`Decor.pack_picture`).

Après avoir réuni une branche dont `graver.gd` range encore à l'ancienne : `godot --headless --path . -s tools/blender/tasser.gd`. Il ne touche pas aux pièces déjà tassées. Si git signale un conflit sur une pièce de `assets/decor/corps`, garder celle de la branche qui l'a refaite, puis lancer `tasser.gd`.

## Outils communs

Les outils communs (formes fondues, peinture, cuisson) sont dans `forme.py`. Le château reste construit par `island_view.gd` ; sa pierre taillée est dans `src/world/castle_dress.gd`.

## Pièces articulées

Les boss plient au coude, au genou et à la cheville sans pièces séparées : `src/view/hinges.gd` donne les points de pli, `graver.gd` range un poids par sommet et `body.gdshader` plie la pièce.

Le corps se plie au coude, à la taille, au genou et à la cheville (`docs/animations.md`). Les cotes des articulations sont en tête de `corps.py` et de `gobelins.py`, et les mêmes dans `body_parts.gd` (`ELBOW`, `WAIST`, `ANKLE`) : les changer aux deux endroits. `graver.gd` coupe seul les armures et les tenues à la taille (`…_bas`) ; les bottes sortent en deux pièces (`botte_N`, `pied_botte_N`).

## Couleurs

Le début du nom d'une matière dit comment le jeu la traite (`ZONES` dans `graver.gd`, shader `body.gdshader`) :

- `tunique`, `galon`, `braies`, `chaperon`, `peau`, `cheveux`, `robe`, `crins`, `tapis` : peintes en gris, teintées par le jeu. Ne pas commencer ainsi le nom d'une matière déjà colorée.
- `metal…` : brille. `lueur…` : éclaire dans le noir. Tout autre nom : couleur peinte telle quelle.

## Ajouter

- Une arme : une pièce dans `armes.py` (poignée à l'origine, pointe vers -z, le fil selon x) et une entrée dans `WEAPONS`. Une lame à un seul tranchant le tourne vers +x (à ajouter à `ONE_EDGED`, `tests/gestures_test.gd`) ; un fer tourné vers -y, comme une hache, se déclare par `edge` dans `CARRY` (`gestures.gd`).
- Un animal : une entrée dans `SHAPES` (ses os), ses races dans `BREEDS` (`creatures.md`) et leur script dans `tools/concepts/ia/betes/`. Sans race, il prend les pièces de `betes.py` à son nom.
- Une tenue de métier : `tenue_…` dans `equipement.py` et une entrée dans `TRADES`.

## Voir

`tools/capture_characters.gd` (`--only=face,metiers,dos,armes,rares,petites_betes,grandes_betes,renard,grottes,boss`) pour les modèles seuls, `tools/capture_beauty.gd` pour le jeu.

Coût, calcul sans carte graphique, île 1 : le décor peint demande 1,6 à 2,1 fois plus de temps par image que l'ancien ; les personnages, armes et bêtes en ajoutent environ 3 % (vue `combat`). Jamais mesuré sur une vraie carte graphique.
