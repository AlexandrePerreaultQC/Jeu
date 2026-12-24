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

## Les bandits

Ils tiennent les camps (`crew` dans `PLACES`, `src/world/place_catalog.gd`) : un chef (épée, plastron, 95 PV) et deux hommes (hache, 65 PV), parfois un quatrième qui guette devant la palissade. Capuchon noir, foulard, ceinture et épaules rouges, et un fanion rouge sur le camp.

Ils attaquent à vue joueurs et bots, et viennent en renfort les uns des autres ; les gardes n'en sont pas avertis. Ce sont des hors-la-loi (`outlaw` dans `KINDS`) : ils ne témoignent d'aucun vol, les frapper ou les tuer n'est pas un crime, et ce qu'ils gardent est à qui le prend. Les bots faibles (moins de `CAMP_HP` PV, désarmés, ou moins de `CAMP_GEAR` niveaux d'armure et de bouclier réunis, `src/bots/bot_brain.gd`) les fuient et ne vont rien chercher à moins de `CAMP_DANGER` m d'eux.

Ajouter une bande à un lieu : ses sortes dans `KINDS` avec `outlaw`, puis les lignes `[sorte, place, chance]` dans `crew`.

Frappés ou alertés, ils foncent ensemble et poursuivent jusqu'à `pursuit` m (100), bien au-delà de la portée où les autres abandonnent ; ils courent un peu plus vite qu'un joueur (`pace`). Leurs dégâts, vie, cadence (`swing`) se règlent dans `KINDS`, avec le banc d'essai :

    godot --headless --path . -s tools/bench_camps.gd -- --islands=8 [--set=bandit.strength=0.4]

Mesure retenue (24 combats sans soin) : au corps à corps, joueur moyen (épée, armure 1, bouclier 1) 5 victoires, bien équipé (armure 2, bouclier 2) 12 ; à l'arc en reculant, 14 victoires sans être touché et 1 mort. Ce dernier point reste faible : les bandits ne montent pas les pentes raides et abandonnent loin de chez eux.

## Le seigneur du château

Un seigneur et deux gardes attendent dans la cour, fermée jusqu'à l'ouverture des portes. Le seigneur se tient à 30 m du centre, d'un côté du donjon tiré au sort ; les gardes veillent aux deux coins, ce qui permet de les prendre un par un. Portes ouvertes, ils attaquent qui entre dans la cour (`domain`), sans que les frapper soit un crime, et n'en sortent pas. Frappés de dehors (flèches par une porte), ils passent derrière le donjon (`cover`). Loin de tous, ils dorment.

Le seigneur est plus grand, en rouge et or, avec cape, heaume à cornes, et sa vie affichée au-dessus de lui. Il manie sa lame bien plus lentement qu'un joueur (`swing` : élan de 0,7 s, un coup toutes les 1,5 s) et n'avance presque plus pendant l'élan (20 % de son pas). L'élan est annoncé au sol par un secteur rouge : reculer en marchant à temps suffit, ou l'on roule, ou l'on bloque (un bouclier cède au deuxième ou troisième coup ; une parade le fait vaciller). À sa mort il laisse sa lame, une armure lourde, un bouclier de fer et des potions.

Mesure avec des bots (qui se défendent mal) : un seul perd presque toujours, même bien équipé ; deux alliés l'emportent le plus souvent. La brume ne touche pas la garnison, mais la partie finit sans elle : seuls les combattants comptent. Un bot n'affronte la garnison que s'il est armé, cuirassé et a au moins `BOSS_HP` PV (`src/bots/bot_brain.gd`) ; sinon il s'éloigne.

Réglages : `lord`, `castle_guard` et `CASTLE` dans `creature_catalog.gd`, `lordblade` dans `rules.gd`, apparence dans `look` et `resident_view.gd`. Essais : `tests/boss_test.gd` ; images : `tools/capture_boss.gd`.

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

## Musicien et habitués

Dans la taverne, `musician` et `patron` gardent leur poste (`post`), se réfugient à l'intérieur quand on menace ou frappe à portée (`earshot`) et reviennent après `calm` secondes. Voir `musique.md`.

## Fonctionnement

`Creature` hérite de `Fighter` : les créatures se battent avec les règles des joueurs, mais ne comptent ni dans les survivants, ni dans les classements, et la brume ne les touche pas. `Population` les place et les cherche, `CreatureDirector` et `CreatureBrain` décident. Leurs numéros commencent à 1001 ; `MatchSim.being(id)` rend un combattant ou une créature. Loin de tous, elles ne bougent pas et ne coûtent presque rien.

La viande est la nourriture du sac (objet `food`, voir `soins.md`) : on la ramasse, puis on la mange avec le même temps d'utilisation que tout soin. Dans `drops`, la quantité est un nombre de portions. Les coups des créatures annulent le soin comme ceux des joueurs.

## Mini-boss

Trois boss, chacun dans son repaire (voir `monde.md`). Ils ne sortent pas de leur arène,
ne vacillent pas, reprennent toute leur vie après 20 s sans adversaire et enchaînent plus
vite sous la moitié de leur vie.

| Boss | Repaire | Attaques (zones annoncées au sol) | Butin propre |
| --- | --- | --- | --- |
| Troll des cavernes | caverne de rochers | écrasement (disque), balayage (cône), rocher lancé | massue du troll (lente, à deux mains, brise les gardes) |
| Sorcier des pierres | pierres levées | anneau (sûr tout contre lui), braises, trait en ligne, disparition | lame sangsue (rend de la vie à chaque coup) |
| Chevalier maudit | champ de tombes | charge en ligne, tourbillon, taille en cône, javelots | écu maudit (bouclier de niveau 3) et armure |

Une attaque s'esquive en sortant de la zone ou en roulant à l'impact ; après chaque coup le
boss reste planté, c'est le moment de frapper. Le fracas d'un combat s'entend à 350 m, avec
une direction à l'écran. Sous une zone, les bots l'esquivent (pas toujours).

**Les bots** (réglages nommés en tête de `src/bots/lair_raid.gd`) : avant l'ouverture des
portes et tant qu'il reste du monde, ceux qui sont cuirassés et en état partent d'eux-mêmes
vers un repaire, à quelques-uns, s'attendent, puis attaquent sans se chercher querelle. Ils
se retirent blessés sans soin ou si la finale approche ; le boss tombé, chacun pour soi et
pour le butin. D'autres viennent au fracas pour participer ou contester. Mesure :
`godot --headless --path . -s tools/bench_bosses.gd -- --matches=6 --first=1`.

Pour changer ou ajouter :
- vie, butin, attaques, taille de l'arène : `src/creatures/creature_catalog.gd` ;
- forme, durée, portée d'une attaque, rage, portée du fracas : `src/creatures/boss_catalog.gd` ;
- dégâts des attaques : `src/game/rules.gd` (`ATTACKS`) ; armes gagnées : `WEAPONS` ;
- silhouette : `src/view/boss_view.gd` (`SHAPES`) ; son : `src/audio/sound_catalog.gd` (`BOSS_SOUNDS`) ;
- repaire : `src/world/lair_catalog.gd`.

Tests : `tests/lairs_test.gd`. Images : `tools/capture_lairs.gd`.
