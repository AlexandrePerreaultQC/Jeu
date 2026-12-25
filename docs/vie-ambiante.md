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
- Les lieux ne dépendent que du numéro de l'île ; les mouvements sont propres à chaque écran.

## Où changer quoi

| Pour changer | Aller dans |
| --- | --- |
| Une sorte d'oiseau (nombre, lieux, taille, couleurs, vol) ou en ajouter une | `BIRDS`, `src/view/wildlife_catalog.gd` |
| Les distances d'envol, la durée de la ronde | `DISTURB`, `FLIGHT`, même fichier |
| Fumée, papillons, lucioles | `SMOKE`, `BUTTERFLY`, `FIREFLY`, même fichier |
| Portées et nombres par niveau d'affichage | `bird_*`, `smoke_*`, `butterflies`, `fireflies` dans `src/view/display_settings.gd` |
| Le son d'envol | `wings` dans `src/audio/sound_catalog.gd` |

Le niveau léger coupe papillons et lucioles, dessine la moitié des oiseaux de chaque groupe
et moins loin, et moins de cheminées. Les envols sont les mêmes.

Images : `tools/capture_wildlife.gd`. Essais : `tests/wildlife_test.gd`.

## Cours des villages

Poules (elles fuient qui approche), chiens et cordes à linge : décor seul, mêmes places chez
tous. Le linge pend au-dessus des têtes. Rien au profil « minimal ». Valeurs :
`src/view/village_life_catalog.gd`.
