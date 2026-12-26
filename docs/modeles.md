# Modèles peints (Blender)

Tous les modèles et toutes les textures sont créés par code dans `tools/blender/`, sans ressource externe. Ambiance de fantastique rustique (formes simples, peinture à gros grain, lumière chaude) avec une identité propre : ne reprendre aucun personnage, symbole, texture ou silhouette d'un autre jeu.

## Refaire

1. `python3 -m venv v && v/bin/pip install bpy pillow scipy`
2. `v/bin/python tools/blender/<script>.py assets/style` (un script par famille, ci-dessous)
3. `godot --headless --path . -s tools/blender/graver.gd` : range tout dans `assets/decor/`, que le jeu lit sans import, avec des formes allégées pour le lointain.

| Script | Contenu | Montage dans le jeu |
|---|---|---|
| `nature.py`, `textures.py` | arbres, buissons, rochers, images du sol et des murs | `src/view/decor.gd` |
| `corps.py` | corps, vêtements, tête, poing | `src/view/body_parts.gd`, `body_rig.gd` |
| `equipement.py` | armures, bottes, coiffures, tenues de métier | `body_parts.gd` (`ARMOR`, `BOOTS`), `resident_view.gd` (`HATS`, `TRADES`) |
| `armes.py` | armes et boucliers | `loot_view.gd` (`WEAPONS`, `SHIELDS`) |
| `betes.py` | animaux et montures ; lit ses cotes dans `SHAPES` de `animal_view.gd` | `animal_view.gd` |
| `monstres.py` | troll, sorcier, chevalier maudit, chauve-souris, araignées | `boss_view.gd`, `cave_beast_view.gd` (`model`) |
| `gobelins.py` | gobelins : membres, coiffures, parure du chef | `goblin_view.gd` (`HEADGEAR`, `GRIP`), `body_rig.gd` (« atlas ») |
| `dragon.py` | le Dragon de brume, une pièce par os (image `dragon`) | `dragon_view.gd` (`SHAPE` : mêmes cotes) |
| `sommet.py` | statues, stèle, porte de glace, nid, œuf, lame de givre (image `sommet`) | `dragon_site_view.gd`, `loot_view.gd` (`PICTURES`) |

Les outils communs (formes fondues, peinture, cuisson) sont dans `forme.py`. Le château reste construit par `island_view.gd` ; sa pierre taillée est dans `src/world/castle_dress.gd`.

## Couleurs

Le début du nom d'une matière dit comment le jeu la traite (`ZONES` dans `graver.gd`, shader `body.gdshader`) :

- `tunique`, `galon`, `braies`, `chaperon`, `peau`, `cheveux`, `robe`, `crins`, `tapis` : peintes en gris, teintées par le jeu. Ne pas commencer ainsi le nom d'une matière déjà colorée.
- `metal…` : brille. `lueur…` : éclaire dans le noir. Tout autre nom : couleur peinte telle quelle.

## Ajouter

- Une arme : une pièce dans `armes.py` (poignée à l'origine, pointe vers -z) et une entrée dans `WEAPONS`.
- Un animal : une entrée dans `SHAPES`, puis relancer `betes.py` et `graver.gd`.
- Une tenue de métier : `tenue_…` dans `equipement.py` et une entrée dans `TRADES`.

## Voir

`tools/capture_characters.gd` (`--only=face,metiers,dos,armes,rares,petites_betes,grandes_betes,renard,grottes,boss`) pour les modèles seuls, `tools/capture_beauty.gd` pour le jeu.

Coût, calcul sans carte graphique, île 1 : le décor peint demande 1,6 à 2,1 fois plus de temps par image que l'ancien ; les personnages, armes et bêtes en ajoutent environ 3 % (vue `combat`). Jamais mesuré sur une vraie carte graphique.
