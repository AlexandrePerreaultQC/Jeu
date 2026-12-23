# Animaux et habitants

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Vie, vitesse, caractère, arme, butin d'un animal ou d'un habitant | `KINDS` dans `src/creatures/creature_catalog.gd` |
| Combien d'animaux, et où | `WILDLIFE`, même fichier |
| Qui habite les villages de chaque niveau | `VILLAGERS`, même fichier |
| Distance et angle auxquels un crime est vu, effet de la nuit sur les loups | constantes en bas du même fichier |
| Dégâts des crocs, griffes et défenses | `WEAPONS` dans `src/game/rules.gd` |
| Silhouette d'un animal | `SHAPES` dans `src/view/animal_view.gd` |
| Tenue d'un habitant | `look` dans le catalogue, et `src/view/resident_view.gd` pour un détail nouveau |

Ajouter un animal : une ligne dans `KINDS`, une dans `WILDLIFE`, une dans `SHAPES`. Ajouter un habitant : une ligne dans `KINDS` et son nombre dans `VILLAGERS`. Aucun code à écrire tant qu'un des cinq caractères convient.

## Caractères

- `shy` (lapin, cerf) : fuit tout combattant qui approche. Marcher, s'accroupir, rester immobile ou se cacher permet de s'approcher davantage.
- `defend` (sanglier) : laisse tranquille à distance, charge qui vient trop près ou le frappe.
- `hunter` (loup, ours) : attaque ce qu'il remarque, de plus loin la nuit, et renonce loin de chez lui. La bande vient en renfort.
- `meek` (pauvre, fermier, marchand) : paisible, fuit les coups et les hors-la-loi.
- `guard` (milicien, soldat) : n'attaque que les hors-la-loi et ceux qui le frappent.

## Crimes

Les objets rangés dans les maisons appartiennent au village (`owner`) : l'écran affiche « voler ». Pris sous les yeux d'un habitant, ou s'il frappe un habitant et que la victime survit ou qu'un autre le voit, un combattant devient recherché (`Fighter.wanted`) : jusqu'à la fin de la partie, tous les gardes de l'île le veulent mort. Ceux du voisinage accourent (`ALARM_RADIUS`), et partout ailleurs un garde part à sa recherche, même sans le voir, dès qu'il passe assez près (`SEEK_RADIUS`). Se cacher ou s'éloigner assez les sème. Accroupi, on vole de plus près sans être vu (`monde.md`, discrétion). Tuer un autre joueur n'est pas un crime. Les règles sont les mêmes pour les bots ; les plus habiles attendent de ne pas être vus.

## Fonctionnement

`Creature` hérite de `Fighter` : les créatures se battent avec les règles des joueurs, mais ne comptent ni dans les survivants, ni dans les classements, et la brume ne les touche pas. `Population` les place et les cherche, `CreatureDirector` et `CreatureBrain` décident. Leurs numéros commencent à 1001 ; `MatchSim.being(id)` rend un combattant ou une créature. Loin de tous, elles ne bougent pas et ne coûtent presque rien.

La viande est la nourriture du sac (objet `food`, voir `soins.md`) : on la ramasse, puis on la mange avec le même temps d'utilisation que tout soin. Dans `drops`, la quantité est un nombre de portions. Les coups des créatures annulent le soin comme ceux des joueurs.
