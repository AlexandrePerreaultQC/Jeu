# Modèles peints (Blender)

Tous les modèles sont créés par code dans `tools/blender/`. Les textures aussi, sauf huit matières (sol, murs, toits, écorce) tirées de photos en domaine public : `photos.py`, sources dans [credits.md](credits.md). Ambiance de fantastique rustique (formes simples, peinture à gros grain, lumière chaude) avec une identité propre : ne reprendre aucun personnage, symbole, texture ou silhouette d'un autre jeu.

## Refaire

1. `python3 -m venv v && v/bin/pip install bpy pillow scipy`
2. `v/bin/python tools/blender/<script>.py assets/style` (un script par famille, ci-dessous)
3. `godot --headless --path . -s tools/blender/graver.gd` : range tout dans `assets/decor/`, que le jeu lit sans import, avec des formes allégées pour le lointain. Pour ne refaire qu'une famille : `-- --seulement=corps,equipement,gobelins`.

| Script | Contenu | Montage dans le jeu |
|---|---|---|
| `photos.py` | photos de matières (à lancer après `textures.py`, dont il remplace huit images), puis `graver.gd` | `src/view/decor.gd` |
| `nature.py`, `textures.py` | arbres, buissons, rochers, images du sol et des murs | `src/view/decor.gd` |
| `corps.py` | corps en pièces articulées (buste, bassin, bras, avant-bras, cuisse, tibia, pied, poings), vêtements, tête | `src/view/body_parts.gd`, `body_rig.gd` |
| `equipement.py` | armures, bottes, coiffures, tenues de métier | `body_parts.gd` (`ARMOR`, `BOOTS`), `resident_view.gd` (`HATS`, `TRADES`) |
| `perso.py` | visage féminin, coiffures et barbes de la personnalisation (image `perso`) | `cosmetics.gd`, `body_rig.gd` |
| `armes.py` | armes et boucliers | `loot_view.gd` (`WEAPONS`, `SHIELDS`) |
| `betes.py`, `cheval.py` | animaux et montures, chaque patte en trois pièces (haut, bas, pied) ; lit ses cotes dans `SHAPES` de `animal_view.gd`. Les chevaux sont dans `cheval.py` (tronc `TRUNK`, muscles `MUSCLES`, jambes, tête, crins). Pour juger une forme en quelques secondes : `betes.py <dossier> --seulement=horse --apercu` (sans peinture) | `animal_view.gd` |
| `monstres.py` | troll, sorcier, chevalier maudit, chauve-souris, araignées | `boss_view.gd`, `cave_beast_view.gd` (`model`) |
| `gobelins.py` | gobelins : membres, coiffures, parure du chef | `goblin_view.gd` (`HEADGEAR`, `GRIP`), `body_rig.gd` (« atlas ») |
| `dragon.py` | le Dragon de brume, une pièce par os (image `dragon`) | `dragon_view.gd` (`SHAPE` : mêmes cotes) |
| `autels.py` | les quatre autels de brume : socle, bassin, dalles, pierres levées et leurs runes ; sans image, la pierre est peinte par `shaders/power_stone.gdshader` (couleurs : `altar` dans `src/powers/power_looks.gd`) | `src/view/powers/altar_view.gd` |
| `sommet.py` | statues, stèle, porte de glace, nid, œuf, lame de givre (image `sommet`) | `dragon_site_view.gd`, `loot_view.gd` (`PICTURES`) |

## Les trois trolls

Le troll des cavernes (mousse), le troll des épaves et le troll des clochers sont bien plus détaillés que les autres et ne viennent pas de `tools/blender/` : `tools/concepts/ia/troll/opus_1.py` (mousse), `opus_2.py` (épaves) et `opus_3.py` (clochers).

1. `python opus_N.py <copie du jeu> <dossier> leger`
2. `python integrer.py <dossier> <mousse|epaves|clochers> <copie du jeu>`
3. `godot --headless --path . -s tools/blender/graver.gd -- --seulement=troll_<thème>,massue_<thème>`

Dans `boss_view.gd`, chaque troll a son entrée de `SHAPES` (pièces, image, massue, lumières) : la figure `troll` est celui de la mousse, `troll_epaves` et `troll_clochers` les deux autres. Pour que le zip Mac reste sous la limite de GitHub, `graver.gd` allège de moitié leurs mailles sauf le visage (`HEAVY_FACE`), réduit leurs images (`HEAVY`), ne leur donne pas de formes lointaines et ne range plus le troll d'origine de `monstres.py` (`DROPPED`). Ne pas baisser `LIGHT_SHARE` (`opus_lib.py`) : à 0,30, le torse du troll des clochers se troue.

Les outils communs (formes fondues, peinture, cuisson) sont dans `forme.py`. Le château reste construit par `island_view.gd` ; sa pierre taillée est dans `src/world/castle_dress.gd`.

## Pièces articulées

Les trolls plient au coude, au genou et à la cheville sans pièces séparées : `src/view/hinges.gd` donne les points de pli, `graver.gd` range un poids par sommet et `body.gdshader` plie la pièce.

Le corps se plie au coude, à la taille, au genou et à la cheville (`docs/animations.md`). Les cotes des articulations sont en tête de `corps.py` et de `gobelins.py`, et les mêmes dans `body_parts.gd` (`ELBOW`, `WAIST`, `ANKLE`) : les changer aux deux endroits. `graver.gd` coupe seul les armures et les tenues à la taille (`…_bas`) ; les bottes sortent en deux pièces (`botte_N`, `pied_botte_N`).

## Couleurs

Le début du nom d'une matière dit comment le jeu la traite (`ZONES` dans `graver.gd`, shader `body.gdshader`) :

- `tunique`, `galon`, `braies`, `chaperon`, `peau`, `cheveux`, `robe`, `crins`, `tapis` : peintes en gris, teintées par le jeu. Ne pas commencer ainsi le nom d'une matière déjà colorée.
- `metal…` : brille. `lueur…` : éclaire dans le noir. Tout autre nom : couleur peinte telle quelle.

## Ajouter

- Une arme : une pièce dans `armes.py` (poignée à l'origine, pointe vers -z) et une entrée dans `WEAPONS`.
- Un animal : une entrée dans `SHAPES`, puis relancer `betes.py` et `graver.gd`. Son tronc suit `BODY`, ou un profil à lui nommé dans `BODIES` (canidés, ours, lapin) ; les chevaux sont à part, dans `cheval.py`. Pour les voir en grand : `tools/capture_gestes.gd -- --scene=portraits --armes=horse,deer`.
- Une tenue de métier : `tenue_…` dans `equipement.py` et une entrée dans `TRADES`.

## Voir

`tools/capture_characters.gd` (`--only=face,metiers,dos,armes,rares,petites_betes,grandes_betes,renard,grottes,boss`) pour les modèles seuls, `tools/capture_beauty.gd` pour le jeu.

Coût, calcul sans carte graphique, île 1 : le décor peint demande 1,6 à 2,1 fois plus de temps par image que l'ancien ; les personnages, armes et bêtes en ajoutent environ 3 % (vue `combat`). Jamais mesuré sur une vraie carte graphique.
