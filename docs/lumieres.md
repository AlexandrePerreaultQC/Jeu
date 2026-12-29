# Lumières du soir et de la nuit

Affichage seul, chez chaque joueur : ni la simulation ni le réseau n'en savent rien, et rien
ne gêne le passage ni la vue (les lueurs s'ajoutent à l'image, on voit au travers).

Ce qu'on voit : les fenêtres d'une partie des maisons de village s'éclairent entre 18 h 30 et
20 h 30, s'éteignent dans la soirée (quelques-unes veillent jusqu'à l'aube) ; des torches
s'allument aux passages des remparts des bourgs, sur les murs et les portes du château ; des
braseros brûlent dans les repaires ; les camps de bandits, les âtres et les lanternes des
portes reçoivent un halo ; des réverbères éclairent la place des villages, sauf ceux de la côte, qui
ont déjà leurs lanternes. La couleur suit le modèle : or, ou vert d'eau près des plages. Les feux des âtres et du
château brûlent aussi le jour. Le tirage ne dépend que du numéro de l'île. Toute
maison de village peut s'éclairer : seul le serveur sait lesquelles sont abandonnées.

## Où changer quoi

| Changer | Fichier |
|---|---|
| Heures, part des maisons qui veillent, couleurs des fenêtres | `src/view/light_settings.gd`, `WINDOWS` |
| Heures des torches et des feux | `light_settings.gd`, `NIGHTFIRE` |
| Taille, couleur, force, vacillement des halos et des taches au sol | `HALOS`, `POOLS` |
| Places des torches (château, remparts des bourgs) | `WALL_TORCHES`, `TOWN_WALL` |
| Réverbères : combien par village, distance au puits et aux routes | `STREET_LAMPS` |
| Braseros des repaires | `LAIR_FIRES` |
| Flamme, lueur et couleur d'une lanterne, d'une torche, d'un âtre | le script du modèle (`e92_lanternes.py`, `e96_atre.py`), puis `alleger_objet.py` |
| Nombre et portée des vraies lumières, portée des halos, par niveau | `src/view/display_settings.gd` |

## Comment c'est fait

- `src/view/light_plan.gd` : places et heures, sans aucun nœud (testé à part).
- `src/view/lights_view.gd` : vitres, halos, taches, torches et flammes en MultiMesh, un par
  case de 128 m ; shaders `light_halo`, `light_surface`, `fire` (le feu de `flames.gd`, le même pour tous). Le jour, tout
  ce qui brille y est caché ; les feux qui ne s'éteignent jamais sont posés par `island_view.gd`.
- Vraies lumières (`OmniLight3D`, près de la caméra) : âtres et estrade (`ambience.gd`),
  torches et braseros (`lights_view.gd`), lanternes et runes des bêtes (`breed_looks.gd`, invisibles
  de jour ; `carried_lights` dans `display_settings.gd`). En affichage léger : aucune. Une lumière de
  bête éclaire tout ce qui est à sa portée. Avec `own` dans son entrée de `LOOKS`, comme les runes de
  l'ours et le feu du destrier de braise, elle n'éclaire que les corps, la bête et les gens près d'elle,
  jamais le sol, même en pente (couche de rendu `BODIES`) ; « halo » montre d'où elle vient.

Essai : `tests/lights_test.gd`. Images : `tools/capture_lights.gd`.

De près, une vitre éclairée s'efface (`WINDOWS.near` dans `light_settings.gd`) : un joueur posté derrière reste visible.
