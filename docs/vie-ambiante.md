# Vie ambiante

Décor seulement, chez chaque joueur : ni collision, ni cible, ni flèche arrêtée, rien dans
la partie ni sur le réseau (`src/view/wildlife_view.gd`).

- **Oiseaux** : mouettes sur les plages, corbeaux aux champs et aux villages, moineaux aux
  villages, pigeons aux bourgs. Ils s'envolent quand un combattant, une bête ou un habitant
  court ou passe près, tournent, puis se posent plus loin : un envol au loin trahit
  quelqu'un. Accroupi, lent ou immobile, on ne les dérange que de très près.
- **Ce que cela montre** : la vue ne lit que ce que le client reçoit déjà (les combattants à
  moins de 250 m et les créatures à moins de 130 m). Le serveur envoie aussi les joueurs
  cachés : un joueur caché et discret ne fait partir que des oiseaux à deux mètres de lui.
- **Fumée** aux cheminées des maisons de village, plus forte au matin et au soir, rabattue par
  la pluie. Les maisons abandonnées ne sont connues que du serveur : certaines fument aussi.
- **Papillons** de jour dans les hautes herbes, **lucioles** la nuit près des buissons et des
  rivières ; ni les uns ni les autres sous la pluie.
- **Poissons** sur les hauts-fonds et dans les rivières : ils filent quand on approche, et
  l'un saute de temps en temps (`FISH`).
- **Fanion** au vent sur le campanile de chaque village ; herbes, arbres et linge bougent avec
  le même vent.
- **Feux de camp** : une mince fumée même éteints (`EMBERS`).
- **Pluie** : le sol s'assombrit, des flaques se forment sur le plat, puis sèche en une minute
  (`WETTING`, `DRYING` dans `src/view/ambience.gd`).
- Les lieux ne dépendent que du numéro de l'île ; les mouvements sont propres à chaque écran.

## Métiers, volets et traces

- **Forgeron et pêcheur** : des villageois ordinaires à un poste (`src/world/work_spots.gd`,
  `JOBS` dans `src/creatures/routine_catalog.gd`). Allure des postes (outils, mains, buste,
  regard) dans `src/view/work_catalog.gd` ; son `anvil`. Les mains sont dans le repère du modèle :
  au moment du coup, le marteau et le fer rouge touchent la même marque de l'enclume (`mark`).
  L'enclume, le foyer, le panier, le seau et les outils : `outils.py` (docs/modeles.md).
- **Volets** : un combat à 30 m les entrouvre vers la fenêtre pendant 25 s
  (`src/view/shutters_view.gd`). À peine : les flèches les traversent, ils ne cachent personne.
- **Herbe couchée** : un pas dans les hautes herbes couche des brins (`CRUSHED`,
  `src/view/tracks_view.gd`).
- **Chats** près des maisons (`village_life_catalog.gd`).
- Marché le matin et repas vers 12 h 45 : `DAYS` dans `routine_catalog.gd`.

## Où changer quoi

| Pour changer | Aller dans |
| --- | --- |
| Une sorte d'oiseau (nombre, lieux, taille, modèle, vol) ou en ajouter une | `BIRDS`, `src/view/wildlife_catalog.gd` |
| Les gestes des oiseaux (picorer, queue, ailes) | `BIRD_MOVES`, même fichier ; articulations : `JOINTS`, `src/view/small_beasts.gd` |
| Les distances d'envol, la durée de la ronde | `DISTURB`, `FLIGHT`, même fichier |
| Fumée, papillons, lucioles | `SMOKE`, `BUTTERFLY`, `FIREFLY`, même fichier |
| Portées et nombres par niveau d'affichage | `bird_*`, `smoke_*`, `butterflies`, `fireflies` dans `src/view/display_settings.gd` |
| Le son d'envol | `wings` dans `src/audio/sound_catalog.gd` |

Le niveau léger coupe papillons et lucioles, dessine la moitié des oiseaux de chaque groupe
et moins loin, et moins de cheminées. Les envols sont les mêmes.

Images : `tools/capture_betes.gd` (chaque variante de près), `tools/capture_wildlife.gd`, `tools/capture_life.gd`. Essais : `tests/wildlife_test.gd`,
`tests/life_test.gd`.

## Cours des villages

Poules (elles fuient qui approche), chiens et cordes à linge : décor seul, mêmes places chez
tous. Un village n'a qu'une sorte de poules et une sorte de chiens, celles de son lieu ; de même une volée d'oiseaux et un banc
de poissons (docs/modeles.md, « Bêtes de ferme »). La poule marche, picore à l'arrêt et bat des ailes en fuyant (`HEN`).
Le linge pend au-dessus des têtes. Rien au profil « minimal ». Valeurs :
`src/view/village_life_catalog.gd`.
