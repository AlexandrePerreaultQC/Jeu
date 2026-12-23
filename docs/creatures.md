# Animaux et habitants

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Vie, vitesse, caractère, arme, butin d'un animal ou d'un habitant | `KINDS` dans `src/creatures/creature_catalog.gd` |
| Combien d'animaux, et où | `WILDLIFE`, même fichier |
| Qui habite les villages de chaque niveau | `VILLAGERS`, même fichier |
| Durée de l'avis de recherche | `WANTED_SECONDS`, même fichier |
| Distance et angle auxquels un crime est vu, effet de la nuit sur les loups | constantes en bas du même fichier |
| Dégâts des crocs, griffes et défenses | `WEAPONS` dans `src/game/rules.gd` |
| Silhouette d'un animal | `SHAPES` dans `src/view/animal_view.gd` |
| Allures et selle d'une monture | `ride` dans `KINDS` |
| Coups en selle, charge, chute, distance pour monter | `src/game/riding.gd` |
| Ce que les marchands demandent et donnent | `STALLS` dans `src/game/trading.gd` |
| Tenue d'un habitant | `look` dans le catalogue, et `src/view/resident_view.gd` pour un détail nouveau |

Ajouter un animal : une ligne dans `KINDS`, une dans `WILDLIFE`, une dans `SHAPES`. Ajouter un habitant : une ligne dans `KINDS` et son nombre dans `VILLAGERS`. Aucun code à écrire tant qu'un des six caractères convient.

## Caractères

- `shy` (lapin, cerf) : fuit tout combattant qui approche. Marcher, s'accroupir, rester immobile ou se cacher permet de s'approcher davantage.
- `tame` (montures) : se laisse approcher, ne fuit que les coups.
- `defend` (sanglier) : laisse tranquille à distance, charge qui vient trop près ou le frappe.
- `hunter` (loup, ours) : attaque ce qu'il remarque, de plus loin la nuit, et renonce loin de chez lui. La bande vient en renfort.
- `meek` (pauvre, fermier, marchand) : paisible, fuit les coups et les hors-la-loi.
- `guard` (milicien, soldat) : n'attaque que les hors-la-loi et ceux qui le frappent. Il monte aux remparts et aux étages (`climbs`) pour les atteindre, puis redescend. Loin de tous, il s'endort là où il est, même en haut.

## Crimes

Les objets rangés dans les maisons habitées, coffres compris, appartiennent au village (`owner`) ; ceux des maisons abandonnées et ceux du dehors sont à qui les prend. Pour les premiers, l'écran affiche « voler ». Pris sous les yeux d'un habitant, ou s'il frappe un habitant et que la victime survit ou qu'un autre le voit, un combattant devient recherché (`Fighter.wanted`) : tous les gardes de l'île le veulent mort, jusqu'à `WANTED_SECONDS` (90 s) sans nouveau crime vu. Ceux du voisinage accourent (`ALARM_RADIUS`), et partout ailleurs un garde part à sa recherche, même sans le voir, dès qu'il passe assez près (`SEEK_RADIUS`). Se cacher ou s'éloigner assez les sème. Accroupi, on vole de plus près sans être vu (`monde.md`, discrétion). Tuer un autre joueur n'est pas un crime. Les règles sont les mêmes pour les bots ; les plus habiles attendent de ne pas être vus.

## Montures

| Monture | Où | Galop | Vie | Armure |
| --- | --- | --- | --- | --- |
| Poney | côte | 9,8 m/s | 60 | |
| Cheval | arrière-pays | 11,3 m/s | 90 | |
| Coursier | hautes terres | 13 m/s | 110 | |
| Destrier | hautes terres | 12 m/s | 130 | niveau 2 |

À pied, on court à 7,5 m/s. F : monter, descendre. En selle on frappe à l'arme de mêlée, plus fort au galop, mais on ne tire pas, on ne garde pas, on ne roule pas, on ne se soigne pas, on ne s'accroupit pas, on n'est jamais caché et on ne ramasse rien : le cheval sert à voyager et à charger, sans donner l'avantage à l'arc. Un coup bas touche la monture, un coup haut le cavalier. Monture tuée : le cavalier tombe et vacille. Le galop ne coûte pas l'endurance du cavalier, et ses blessures ne ralentissent pas la monture. Elle refuse les maisons et l'eau profonde, et reste où on la laisse.

Une monture est une créature avec une entrée `ride`. Montée, elle suit son cavalier (`Fighter.mount`, `Fighter.rider`) et ne décide plus rien. En ajouter une : une ligne dans `KINDS`, une dans `WILDLIFE`, une dans `SHAPES` (`extra` : `mane`).

## Marchands

Les colporteurs (villages de niveau 1 et 2) et les riches marchands (niveau 3) troquent un objet contre un autre, sans monnaie. T : ouvrir ou fermer, 1 à 4 : choisir. Chacun tire quatre échanges de son étal, en quantité limitée. Ils refusent les hors-la-loi et ne traitent pas pendant qu'ils fuient. Les bots troquent aussi ce qu'ils ont en trop, jamais leur arme.

Un marchand est un habitant avec une entrée `stall`, le nom d'un étal de `STALLS`.

## Fonctionnement

`Creature` hérite de `Fighter` : les créatures se battent avec les règles des joueurs, mais ne comptent ni dans les survivants, ni dans les classements, et la brume ne les touche pas. `Population` les place et les cherche, `CreatureDirector` et `CreatureBrain` décident. Leurs numéros commencent à 1001 ; `MatchSim.being(id)` rend un combattant ou une créature. Loin de tous, elles ne bougent pas et ne coûtent presque rien.

La viande est la nourriture du sac (objet `food`, voir `soins.md`) : on la ramasse, puis on la mange avec le même temps d'utilisation que tout soin. Dans `drops`, la quantité est un nombre de portions. Les coups des créatures annulent le soin comme ceux des joueurs.
