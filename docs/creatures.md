# Animaux et habitants

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Vie, vitesse, caractère, arme, butin d'un animal ou d'un habitant | `KINDS` dans `src/creatures/creature_catalog.gd` |
| Combien d'animaux, et où | `WILDLIFE`, même fichier |
| Qui habite les villages de chaque niveau | `VILLAGERS`, même fichier |
| Combien d'habitants ordinaires en plus, et lesquels | `CIVILIANS` et `NEWCOMERS`, même fichier |
| Quels gardes tirent, avec quoi, et comment | `ARCHERS` et `RANGED`, même fichier |
| Durée de l'avis de recherche | `WANTED_SECONDS`, même fichier |
| Distance et angle auxquels un crime est vu, effet de la nuit sur les loups | constantes en bas du même fichier |
| Dégâts des crocs, griffes et défenses | `WEAPONS` dans `src/game/rules.gd` |
| Journée des habitants (heures, lieux, décalages, places à la taverne) | `DAYS`, `PLACES` dans `src/creatures/routine_catalog.gd` |
| Combat au village (cloche, distances, réactions, calme, gardes) | `ALARM`, `REACTIONS`, `BELL`, même fichier |
| Silhouette d'un animal | `SHAPES` dans `src/view/animal_view.gd` |
| Races d'une bête, et la distance entre deux races | `BREEDS` et `APART` dans `src/creatures/breeds.gd` |
| Lumières qu'une race porte la nuit, robe peinte d'une monture | `LOOKS` dans `src/view/breed_looks.gd` |
| Allures et selle d'une monture | `ride` dans `KINDS` |
| Coups en selle, charge, chute, distance pour monter | `src/game/riding.gd` |
| Ce que les marchands demandent et donnent | `STALLS` dans `src/game/trading.gd` |
| Apparences d'une sorte de personne (garde, bandit, gobelin…), clans | `LOOKS` dans `src/creatures/folk.gd` |
| Lumières qu'une personne porte, ses armes à elle, la longueur de ses bras | `LOOKS` dans `src/view/folk_looks.gd` |
| Comment il tient ses affaires, le geste qu'il refait | `BEARINGS` dans `src/view/bearing.gd` (`modeles.md`) |

Ajouter un animal : une ligne dans `KINDS`, une dans `WILDLIFE`, une dans `SHAPES`, et ses races dans `BREEDS`. Ajouter un habitant : une ligne dans `KINDS`, son nombre dans `VILLAGERS` et au moins une apparence dans `LOOKS` de `folk.gd` (« Gens », plus bas). Aucun code à écrire tant qu'un des six caractères convient.

Les monstres des grottes (`bat`, `spider`, `brood_spider`) sont placés par `crew` dans `src/world/cave_catalog.gd` ; leur silhouette, sans quatre pattes, a une clé `form` dans `SHAPES` et se dessine dans `src/view/cave_beast_view.gd`.

Les gobelins (`goblin`, `goblin_archer`, `goblin_chief`) sont des chasseurs armés, dessinés comme les autres gens (`resident_view.gd`). `archer` les fait tirer à l'arc, avec la portée, la cadence et l'écart de `aim`. La bande partage une ronde de salle en salle (`PATROL` dans `cave_catalog.gd`) ; elle l'abandonne pour attaquer, puis la reprend.

## Races

Une même bête vit sous une à trois apparences (`BREEDS`) : mêmes forces, mêmes gestes, même butin. Le serveur donne sa race à chaque bête au début de la partie, avec le hasard de l'île, et n'envoie que son rang (`breed`, absent pour la première). Règles d'Alexandre (27 décembre 2026), vérifiées par `tests/breeds_test.gd` :

- Deux races d'une même bête ne vivent jamais côte à côte : les bandes qui pourraient se croiser forment un seul territoire, d'une seule race (`territories`). `APART` dit de combien de laisses les écarter.
- Une grotte n'a qu'une sorte de chauves-souris, une sorte d'araignées.
- L'ours aux pierres ne vit que sur une île où le sorcier a son repaire (`boss`), dans les territoires les plus proches de lui, et reste le plus rare (`share`). Ses runes sont celles du Porteur de menhirs : si ce sorcier change de nom dans `KINDS`, changer `boss` aussi.
- Brebis : une seule sorte par élevage, celle de son lieu (`style`) : 134.3 au rivage, 134.2 dans les hauts lieux, 134.1 ailleurs. Si aucun élevage de l'île n'est dans l'un de ces lieux, le quart le plus proche de là prend sa sorte (`of_beasts`, `BEASTS_SHARE` dans `src/world/island_styles.gd`) : les trois se voient sur chaque île.
- Montures : une race par bande, les bandes se mêlent.

Sur une île à plusieurs territoires, les races viennent à tour de rôle : on les voit toutes.

Ajouter une race : une ligne dans `BREEDS`, son modèle (`modeles.md`), et une entrée dans `LOOKS` si elle porte une lumière ou si c'est une monture. L'écran de chargement, les tests et les planches la prennent sans rien changer d'autre. La voir seule : `tools/capture_breeds.gd` ; dans une vraie partie : `tools/capture_breeds_world.gd` (photos) et `tools/film_breeds.gd` (elle marche, court et frappe ; `--pas=8` pour juger en une minute).

## Gens

De même, une sorte de personne vit sous une ou plusieurs apparences (`LOOKS` de `folk.gd`) : mêmes forces, mêmes gestes, même butin, un modèle complet et peint. Le serveur les donne au début de la partie, avec le hasard de l'île, et n'envoie que leur rang (`breed`, comme pour les races). Elles viennent à tour de rôle : on les voit toutes. Vérifié par `tests/folk_test.gd` :

- Une bande de gobelins n'a qu'un clan (`clan`) : les pilleurs de cuisine du roi Casserole, ou les champignons de la vieille Amanite. Deux terriers sur une île : un clan chacun. L'archer sert les deux. Qui arrive en cours de partie rejoint le clan de sa bande.
- Une apparence peut être réservée à qui porte une arme (`weapon`) : un modèle d'épéiste ne tombe jamais sur un archer.
- Les armes, les boucliers et les lumières d'un modèle sont dans `folk_looks.gd`. Son arme se voit seulement dans sa main ; celle qu'il laisse en mourant est celle du jeu. `"shield": ""` : il n'en montre jamais, même quand le jeu lui en donne un.
- Tout habitant a un modèle : une sorte sans apparence dans `LOOKS` est refusée.
- `feminine` : une femme ; son prénom et sa voix la suivent (`characters.gd`). `instrument` : ce que joue ce musicien ; il joue du sien, pas du luth du jeu.

Ajouter une apparence : une ligne dans `LOOKS` de `folk.gd`, son modèle (`modeles.md`), et une entrée dans `folk_looks.gd` si elle tient une arme à elle ou porte une lumière. L'écran de chargement, les tests et les planches la prennent sans rien changer d'autre. La voir : `tools/capture_folk.gd` (`--races=<modèle>` ; de face, de dos, de près, en plein coup, en marche, la nuit).

## Caractères

- `shy` (lapin, cerf) : fuit tout combattant qui approche. Marcher, s'accroupir, rester immobile ou se cacher permet de s'approcher davantage.
- `tame` (montures) : se laisse approcher, ne fuit que les coups.
- `defend` (sanglier) : laisse tranquille à distance, charge qui vient trop près ou le frappe.
- `hunter` (loup, ours) : attaque ce qu'il remarque, de plus loin la nuit, et renonce loin de chez lui. La bande vient en renfort.
- `meek` (pauvre, fermier, marchand) : paisible, fuit les coups et les hors-la-loi.
- `guard` (milicien, soldat) : n'attaque que les hors-la-loi et ceux qui le frappent. Il monte aux remparts et aux étages (`climbs`) pour les atteindre, puis redescend. Loin de tous, il s'endort là où il est, même en haut.

## Habitants en nombre

Après les habitants de `VILLAGERS` (et les habitués des tavernes), chaque village reçoit autant de gens ordinaires en plus qu'il a d'habitants paisibles (`CIVILIANS.factor` = 2) : fermiers, pauvres et artisans (`villager`), bourgeois (`burgher`) dans les hautes villes. Ni gardes, ni marchands (ce sont des étals avec leur butin : les doubler doublerait le troc), et un seul musicien par taverne. Ils sont placés en dernier avec leur propre hasard : les autres gardent numéros et places. Leurs couleurs et coiffures varient (`tunics` et `hats` dans `look`). Plus d'habitants, c'est aussi plus de témoins.

## La journée des habitants

Les habitants paisibles des villages suivent l'heure de la partie (35 s par heure de jeu ; on commence entre 8 h et 11 h, le soir tombe donc vers 5 à 6 minutes). Chacun est en avance ou en retard d'au plus `SPREAD_HOURS`.

| Qui | Jour | Soir | Nuit |
| --- | --- | --- | --- |
| Fermier | son champ (à défaut, devant une maison) | taverne ou veillée | chez lui, couché |
| Artisan | devant une maison | taverne ou veillée | chez lui |
| Pauvre, bourgeois | la place, autour du puits | taverne ou veillée | chez lui |
| Marchands | à leur étal jusqu'à 20 h | taverne ou veillée | chez lui |

Les trois hautes villes et les hameaux qui touchent la plage ont une taverne (`TAVERN_REACH`, `TAVERN_SEATS`) ; ailleurs, le soir, on veille au puits. Gardes, musicien et habitués gardent leur poste. Loin de tous (`UNSEEN`), un habitant est posé à sa nouvelle place sans marcher. Couché, il ne voit rien (un vol devant lui passe inaperçu), ne parle pas, et son corps est bas ; un coup ou un combat tout proche (`wake`) le réveille. Comment on le voit se coucher et dormir : `animations.md`. Ajouter une sorte à la journée : une ligne dans `DAYS`.

## Combat au village

Un coup, un tir ou une mort à moins de `margin` m d'un village : les habitants proches se cachent dans une maison (certains fuient d'abord), l'un d'eux court à la cloche, sur le toit du puits, et quelques gardes viennent voir. À la cloche, tout le village se met à l'abri et d'autres gardes accourent. Après `calm` secondes sans rien, chacun reprend sa journée. L'alerte ne rend personne hostile : les gardes ne s'en prennent toujours qu'aux hors-la-loi et à qui les frappe. Un marchand à l'abri ne troque pas. Les clients reçoivent `sleep` et `crouch` avec les habitants et l'événement `bell` (des ajouts seulement : `PROTOCOL` inchangé ; un ancien client les ignore). Code : `routine.gd`, `alarm.gd`, `src/view/bell_view.gd` ; essais `tests/routines_test.gd` ; images `tools/capture_routines.gd`.

## La laisse des gardes

Un garde de village ne poursuit pas à l'infini : dès que sa cible est à plus de `beyond` m du bord du village, il abandonne, ne tire plus sur elle et regagne son poste. Il faut revenir `slack` m en deçà pour qu'il reprenne. Qui le frappe au contact (`contact`) reçoit encore une riposte, sans qu'il avance. L'avis de recherche ne change pas. Valeurs : `VILLAGE_LEASH`, code : `src/creatures/leash.gd`.

## Gardes tireurs

Une part des gardes existants (`ARCHERS`, au moins un par lieu) porte une arme à distance selon le lieu : arc pour les miliciens de l'arrière-pays, arbalète pour les soldats des hautes villes. La côte n'a pas de garde, et ceux de la salle du trône gardent l'épée (la difficulté du seigneur est réglée pour deux épées). Ils n'ont ni bouclier ni arme de rechange, gardent leurs distances sans reculer, et ne tirent que sur qui ils ont le droit d'attaquer (hors-la-loi, qui les frappe, intrus dans la salle), à portée, en vue, et sans passant sur le trajet. Leurs flèches sont celles des joueurs (chute, murs, garde au bouclier). L'imprécision (`spread`) et la part du mouvement devancée (`lead`) se règlent dans `RANGED`, avec la portée, la cadence et les dégâts (`strength`). À la mort, ils laissent leur arme comme les autres. Code : `src/creatures/archery.gd`.

## Les bandits

Ils tiennent les camps (`crew` dans `PLACES`, `src/world/place_catalog.gd`) : un chef (épée, plastron, 95 PV) et deux hommes (hache, 65 PV), parfois un quatrième qui guette devant la palissade. Capuchon noir, foulard, ceinture et épaules rouges, et un fanion rouge sur le camp.

Chaque camp a toujours un tireur à l'arc (`ranged` dans `PLACES`). La bande, sauf le chef, sort de temps en temps s'embusquer accroupie près d'une route, puis rentre (`raid` dans `PLACES`, `src/creatures/camp_raids.gd`).

Ils attaquent à vue joueurs et bots, et viennent en renfort les uns des autres ; les gardes n'en sont pas avertis. Ce sont des hors-la-loi (`outlaw` dans `KINDS`) : ils ne témoignent d'aucun vol, les frapper ou les tuer n'est pas un crime, et ce qu'ils gardent est à qui le prend. Les bots faibles (moins de `CAMP_HP` PV, désarmés, ou moins de `CAMP_GEAR` niveaux d'armure et de bouclier réunis, `src/bots/bot_brain.gd`) les fuient et ne vont rien chercher à moins de `CAMP_DANGER` m d'eux. En route, ceux-là font aussi le tour du camp : ils restent à `CAMP_BERTH` m du bandit le plus proche, par pas de côté de `SKIRT_STEP` m, et reprennent leur chemin après `SKIRT_SECONDS` s si le tour ne mène nulle part.

Ajouter une bande à un lieu : ses sortes dans `KINDS` avec `outlaw`, puis les lignes `[sorte, place, chance]` dans `crew`.

Frappés ou alertés, ils foncent ensemble et poursuivent jusqu'à `pursuit` m (100), bien au-delà de la portée où les autres abandonnent ; ils courent un peu plus vite qu'un joueur (`pace`). Leurs dégâts, vie, cadence (`swing`) se règlent dans `KINDS`, avec le banc d'essai :

    godot --headless --path . -s tools/bench_camps.gd -- --islands=8 [--set=bandit.strength=0.4]

Mesure retenue (24 combats sans soin) : au corps à corps, joueur moyen (épée, armure 1, bouclier 1) 5 victoires, bien équipé (armure 2, bouclier 2) 12 ; à l'arc en reculant, 14 victoires sans être touché et 1 mort. Ce dernier point reste faible : les bandits ne montent pas les pentes raides et abandonnent loin de chez eux.

## Le seigneur du château

Le donjon est une salle du trône à ciel ouvert (36 m de côté, `src/world/throne_hall.gd`) avec une seule porte, face au sud (+z), qui ne s'ouvre qu'avec les portes du château. Le seigneur et deux gardes y attendent, immobiles. Y entrer n'est pas obligé : la partie se gagne sans lui. Le meilleur butin du sol (`LOOT` 4) est dans la salle.

- Ils ne s'en prennent qu'à qui est entré (`domain`) et ne passent jamais la porte. On ne les blesse qu'entré nettement : à `entry` (3 m) au moins de l'ouverture, au départ du coup (élan ou tir) comme à l'impact ; sinon le coup ne porte pas et le joueur est averti. Qui recule dans l'embrasure reste leur cible. Sans personne de nettement entré depuis `heal_after` (1,5 s), ils reprennent `heal` (12 %) de leur vie par seconde ; sans intrus pendant `reset` (8 s), toute leur vie. Le va-et-vient au seuil ne les use donc pas. À cheval, on met pied à terre à la porte.
- Le seigneur court plus vite qu'un joueur et ne vacille pas. Toutes ses attaques sont annoncées au sol (`boss_catalog.gd`) : trois coups de lame qui avancent, gardés dans la même direction (un pas de côté ou une roulade en sort, reculer tout droit non ; le bouclier les arrête), un bond et une charge contre qui s'éloigne, un fracas autour de lui contre qui reste collé. Sous la moitié de sa vie (`fierce`), il court plus vite, annonce moins longtemps et enchaîne plus souvent.
- Les gardes n'ont que leur épée, qu'ils manient lentement, et ne remarquent que de près, mais accourent à l'appel l'un de l'autre. Ils retiennent leur coup pendant que le seigneur arme le sien (`defers`).
- Le seigneur et sa garde restent jusqu'à la fin (`CASTLE.yield_radius` à 0 ; une valeur positive les ferait se retirer quand la brume finale atteint ce rayon). Sous `CASTLE.press_radius` (40 m), les bots entrent dans la salle même mal armés.

À sa mort il laisse sa lame, une armure lourde, un bouclier de fer et des potions.

Mesure (`tools/bench_lord.gd`, joueurs simulés de `tests/boss_duel.gd`, épée, armure 2, bouclier 1, île 1, 12 combats ; « soins » : 3 bandages et 1 potion) :

| Contre | Frappe et recule | Lit les annonces | Avec soins |
| --- | --- | --- | --- |
| le seigneur seul | 0 victoire, mort en 10 s | 12 sur 12, environ 107 s | 12 sur 12 |
| le seigneur et sa garde | 0 victoire | 3 sur 12 | 3 sur 12 |
| la garde, gardes visés d'abord | 0 victoire | 0 sur 12 | 0 sur 12 |

Le joueur simulé qui vise les gardes d'abord court les chercher sous les coups du seigneur : ce résultat juge sa tactique autant que la difficulté. Un joueur simulé qui frappe sans garder de quoi rouler perd aussi. Ces mesures ne remplacent pas un essai humain.

Les bots n'entrent que cuirassés (`BOSS_HP`, `BOSS_ARMOR`, `bot_brain.gd`) ; les plus hardis (`BOSS_SKILL`) y vont d'eux-mêmes, les autres restent dans la cour et ressortent s'ils y sont pris.

Réglages : `lord`, `castle_guard` et `CASTLE` dans `creature_catalog.gd`, les attaques `lord_*` dans `boss_catalog.gd` et `rules.gd` (`ATTACKS`), les mesures de la salle dans `throne_hall.gd`. Essais : `tests/boss_test.gd` ; images : `tools/capture_boss.gd`.

## Crimes

Les objets rangés dans les maisons habitées, coffres compris, appartiennent au village (`owner`) ; ceux des maisons abandonnées et ceux du dehors sont à qui les prend. Pour les premiers, l'écran affiche « voler ». Pris sous les yeux d'un habitant, ou s'il frappe un habitant et que la victime survit ou qu'un autre le voit, un combattant devient recherché (`Fighter.wanted`) : tous les gardes de l'île le veulent mort, jusqu'à `WANTED_SECONDS` (90 s) sans nouveau crime vu. Ceux du voisinage accourent (`ALARM_RADIUS`), et partout ailleurs un garde part à sa recherche, même sans le voir, dès qu'il passe assez près (`SEEK_RADIUS`). Se cacher ou s'éloigner assez les sème. Accroupi, on vole de plus près sans être vu (`monde.md`, discrétion). Tuer un autre joueur n'est pas un crime. Les règles sont les mêmes pour les bots ; les plus habiles attendent de ne pas être vus.

## Montures

La touche de saut fait sauter la monture d'environ 1,6 m (`HOP`, `src/game/riding.gd`, ou
`hop` dans la ligne de la monture ; 0 : ne saute pas). La charrette du convoi ne saute pas.

| Monture | Où | Galop | Vie | Armure |
| --- | --- | --- | --- | --- |
| Poney | côte | 9,8 m/s | 60 | |
| Cheval | arrière-pays | 11,3 m/s | 90 | |
| Coursier | hautes terres | 13 m/s | 110 | |
| Destrier | hautes terres | 12 m/s | 130 | niveau 2 |

À pied, on court à 7,5 m/s. E : monter, descendre (voir `controles.md`). En selle on frappe à l'arme de mêlée, plus fort au galop (sans attaque chargée), et on tire à l'arc ou à l'arbalète (visée comme à pied, la flèche part de la hauteur en selle ; au galop elle s'écarte davantage, `GALLOP_SPREAD` dans `riding.gd`), mais on ne garde pas, on ne roule pas, on ne se soigne pas, on ne s'accroupit pas, on n'est jamais caché et on ne ramasse rien : Les bots, eux, mettent toujours pied à terre pour se battre. Un coup bas touche la monture, un coup haut le cavalier. Reçu au torse ou plus haut (`UNSEAT_HEIGHT`), il le jette à terre, sauf paré ; la charrette, non. Monture tuée : le cavalier tombe et vacille. Le galop ne coûte pas l'endurance du cavalier, et ses blessures ne ralentissent pas la monture. Elle refuse les maisons et l'eau profonde, et reste où on la laisse.

Une monture est une créature avec une entrée `ride`. Montée, elle suit son cavalier (`Fighter.mount`, `Fighter.rider`) et ne décide plus rien. En ajouter une : une ligne dans `KINDS`, une dans `WILDLIFE`, une dans `SHAPES` (animal_view.gd ; avec `mane`, elle prend la robe choisie par son cavalier), et ses races (plus haut).

Les meilleures (coursier, destrier) ne sont pas en liberté : on ne les trouve qu'aux trois écuries les plus proches du centre (`BEST` et `BEST_STABLES` dans `stable_catalog.gd`).

## Marchands

Les colporteurs (villages de niveau 1 et 2) et les riches marchands (niveau 3) troquent un objet contre un autre, sans monnaie. T : ouvrir ou fermer, 1 à 4 : choisir. Chacun tire quatre échanges de son étal, en quantité limitée. Ils refusent les hors-la-loi et ne traitent pas pendant qu'ils fuient. Les bots troquent aussi ce qu'ils ont en trop, jamais leur arme.

Un marchand est un habitant avec une entrée `stall`, le nom d'un étal de `STALLS`.

## Musicien et habitués

Dans la taverne, `musician` et `patron` gardent leur poste (`post`), se réfugient à l'intérieur quand on menace ou frappe à portée (`earshot`) et reviennent après `calm` secondes. Voir `musique.md`.

## Fonctionnement

`Creature` hérite de `Fighter` : les créatures se battent avec les règles des joueurs, mais ne comptent ni dans les survivants, ni dans les classements, et la brume ne les touche pas. `Population` les place et les cherche, `CreatureDirector` et `CreatureBrain` décident. Leurs numéros commencent à 1001 ; `MatchSim.being(id)` rend un combattant ou une créature. Loin de tous, elles ne bougent pas et ne coûtent presque rien.

La viande est la nourriture du sac (objet `food`, voir `soins.md`) : on la ramasse, puis on la mange avec le même temps d'utilisation que tout soin. Dans `drops`, la quantité est un nombre de portions. Les coups des créatures annulent le soin comme ceux des joueurs.

## Mini-boss

Trois repaires, un boss dans chacun (voir `monde.md`). Ils ne sortent pas de leur arène,
ne vacillent pas, reprennent toute leur vie après 20 s sans adversaire et enchaînent plus
vite sous la moitié de leur vie.

**Versions.** Le même repaire abrite un boss ou un autre selon l'île : `bosses` dans
`lair_catalog.gd`, `KINDS` dans `dragon_catalog.gd` ; `world/boss_versions.gd` tire au sort, à partir
du numéro de l'île. Une seule version par île, et toujours autant de boss. Les versions d'un même
boss partagent ses attaques communes et ses chiffres ; chacune a les siennes en plus (`own`) et laisse
un butin à elle. Elles doivent se valoir : les mesurer avec `tools/bench_bosses.gd` (plus bas).

| Boss | Ses attaques à lui | Butin à lui |
| --- | --- | --- |
| Porteur de menhirs (`sorcerer`) | menhirs qui tombent, roulent ou se lèvent en rangées et en cercle, puits et marée de runes | marteau-menhir : le coup le plus lourd et le plus lent, aucune garde n'y tient |
| Sorcier-corbeau (`sorcerer_raven`) | envols, nuée de corbeaux, plumes, vole-vie, feux follets, éclipse | lame-sangsue : rend de la vie à chaque coup |
| Le Gisant (`cursed_knight`) | dalle jetée, éclats et rais du vitrail, rangées de tombes, lumière du vitrail | écu maudit (bouclier de niveau 3) |
| Chevalier aux ronces (`knight_thorns`) | ronces qui agrippent, haies, jardin de roses, fouet qui fait saigner, rose de braise | épée aux ronces : la blessure saigne |
| Armure aux neuf épées (`knight_swords`) | neuf lames en pluie, en éventail, en roue, en grille ; elle disparaît et frappe dans le dos ; feu froid | neuvième lame : rapide, terrible dans le dos |
| Idole d'obsidienne (`magma_golem`) | rangées, crinière et tourbillon de lames noires, larmes et marée de lave | hache d'obsidienne : ignore une bonne part de l'armure |
| Vieux Roi des glaces (`mist_dragon`) | harpons, crêtes de glace, sol gelé, rugissement | lame de givre : ralentit |
| Dragon des aurores (`aurora_dragon`) | rideaux d'aurore, constellation, tourbillon, nuit polaire | lance des aurores : la plus longue des armes de main |
| Dormeur sous la colline (`hill_dragon`) | éboulis, pins abattus, pierres gravées, racines, ensevelissement | pavois de la colline (bouclier de niveau 4) |

Les trois trolls sont prêts aussi (figures `troll`, `troll_epaves`, `troll_clochers` de
`boss_view.gd`) ; seul le premier a son entrée dans `KINDS`.

**Les marées** (`"shape": "flood"`) couvrent toute l'arène, sauf quelques abris ronds dessinés en
clair (`holes`) : il faut en gagner un. **Ce qui reste** (`linger`) blesse encore après l'impact.
Ce que chaque attaque lance ou fait sortir de terre (`falls`, `rises`, `shoots`, `rolls`, `topples`)
est une entrée de `THINGS`, dans `view/zone_things.gd`.

| Boss | Repaire | Attaques communes à ses versions (zones annoncées au sol) |
| --- | --- | --- |
| Troll des cavernes | caverne de rochers | 20, dont écrasement, balayage, revers, claquement, piétinement, onde, charge, bond, rocher, éboulement, fissure (butin : massue du troll, lente, à deux mains, brise les gardes) |
| Les deux sorciers | pierres levées écroulées | 20 et la disparition, dont anneau, braises, trait (parfois double), éventail, croix, cage, comète, sillon, grêle, souffle, flammes |
| Les trois chevaliers maudits | champ de tombes | 20, dont charge, tourbillon, taille, javelots, estocade, revers, bond, onde de bouclier, croix, pluie de lames, saut en arrière |

Le seigneur du château, l'idole d'obsidienne et les trois dragons en ont au moins 20 aussi.

**Force** (`creatures/boss_strength.gd`) : pour tous, +35 % de vie, +12 % de vitesse et des
délais plus courts. La force suit le mode choisi (solo, duo, 3…), pas le nombre de ceux qui
l'affrontent : le seul survivant d'une équipe de quatre trouve un boss taillé pour quatre.
Chaque place d'équipe de plus ajoute 60 % de vie effective (sa barre descend moins vite), des
attaques plus rapprochées, +8 % de dégâts et plus de cibles visées, jusqu'à six.

**Formes** : en plus du rond, de l'arc, de la ligne et de l'anneau, des anneaux emboîtés, des
couronnes, des encerclements, des murs en travers, des couloirs, des damiers et des spirales
(`boss_moves.zones_for`). Une attaque peut porter en **vagues** (`wave`, secondes entre deux
zones) : chaque zone se remplit à son tour, et l'on n'est touché qu'une fois par attaque. Pour qu'on ne les apprenne pas
par cœur : tirage au sort qui montre d'abord ce qu'on n'a pas vu et évite les dernières
reprises, enchaînements au hasard, annonce de durée variable. **Essoufflement** : toutes les
5 à 8 attaques le boss s'arrête, plié et haletant, « Essoufflé ! » au-dessus de lui ; les
longs répits se voient aussi (`boss_moves.gd`, `view/winded_mark.gd`, réglages `TIRED_*`).

**Absents ou endormis** : aucun boss n'attend debout. Le troll dort assis, la tête sur la
poitrine (s'approcher accroupi le laisse dormir, sauf de tout près), le chevalier sort d'un
tertre, le sorcier apparaît dans une fumée violette, le seigneur est assis sur son trône et
se lève ; le dragon attend l'œuf. S'approcher ou frapper réveille, et un boss réveillé ne se
rendort pas. Réglages : `sleep` dans `creature_catalog.gd` ; `creatures/boss_wake.gd`,
`view/wake_marks.gd`, `view/enthroned.gd` (le seigneur).

**Annonces** au sol en rouge (`view/zone_marks.gd`), au choix d'Alexandre, même avec le style « Brume nordique ».

**Abords** : pas de rond net. Les enceintes sont écroulées (`ragged`), le sol s'abîme peu à
peu, les arbres s'éclaircissent et meurent, des os et des restes annoncent le repaire
(`around` dans `lair_catalog.gd`, `world/lair_surroundings.gd`).

Chaque attaque a son geste (`gesture`) : le boss lève son arme ou ses bras, tient, puis
frappe à l'instant exact des dégâts. Poses et durées dans `src/view/boss_gestures.gd`
(le client seul ; rien de plus ne passe sur le réseau). L'annonce reste d'au moins 0,8 s.
Images : `tools/capture_attaques.gd` (chaque attaque d'un boss, à plusieurs instants).

**Force** : `godot --headless --path . -s tools/bench_bosses.gd -- knight_thorns --combats=16` fait
combattre un joueur simulé qui esquive comme un bot moyen, et dit combien de vie il perd par minute
et à cause de quelle attaque. Le 28 décembre, en PV par minute : sorciers 36 et 41 (l'ancien : 33),
chevaliers 51, 58 et 56 (48), idole 45 (45), dragons 35, 32 et 37.
À refaire quand une attaque change ; viser 15 % d'écart au plus entre les versions d'un boss.

Une attaque s'esquive en sortant de la zone ou en roulant à l'impact ; après chaque coup le
boss reste planté, c'est le moment de frapper. Le fracas d'un combat s'entend à 350 m, avec
une direction à l'écran. Sous une zone, les bots l'esquivent (pas toujours).

**Les bots** (réglages nommés en tête de `src/bots/lair_raid.gd`) : avant l'ouverture des
portes et tant qu'il reste du monde, ceux qui sont cuirassés et en état partent d'eux-mêmes
vers un repaire, à quelques-uns, s'attendent, puis attaquent sans se chercher querelle. Ils
se retirent blessés sans soin ou si la finale approche ; le boss tombé, chacun pour soi et
pour le butin. D'autres viennent au fracas pour participer ou contester. Mesure :
`godot --headless --path . -s tools/bench_raids.gd -- --matches=6 --first=1`.

Pour changer ou ajouter :
- vie, butin, attaques, taille de l'arène : `src/creatures/creature_catalog.gd` ;
- une version de plus : une entrée dans `KINDS` (attaques de la famille, `own`, `drops`), son nom dans
  `bosses` du repaire, sa silhouette dans `SHAPES`, son cri dans `BOSS_SOUNDS` (`src/audio/sound_catalog.gd`)
  et sa musique dans `BOSS_TRACKS` (`src/audio/music_catalog.gd`) ; `lairs_test.gd` et `gestures_test.gd` disent
  ce qui manque ;
- forme, durée, portée d'une attaque, rage, portée du fracas : `src/creatures/boss_catalog.gd` ;
- dégâts des attaques : `src/game/rules.gd` (`ATTACKS`) ; armes gagnées : `WEAPONS` ;
- silhouette : `src/view/boss_view.gd` (`SHAPES`) ; gestes : `src/view/boss_gestures.gd` ; son : `src/audio/sound_catalog.gd` (`BOSS_SOUNDS`) ;
- repaire : `src/world/lair_catalog.gd`.

Les trois trolls (mousses, épaves, clochers) partagent la caverne : une version par île, mêmes
20 attaques de base et même force, 5 attaques et une massue à chacun. Les épaves et les clochers
ont une salle plus noire à eux (`view/lair_room_settings.gd`), qui remplace braseros et torches.
Images : `tools/capture_cave.gd -- --boss=troll_epaves`.

Tests : `tests/lairs_test.gd`. Images : `tools/capture_lairs.gd`.

## La météorite et l'idole d'obsidienne

Au milieu de la partie (après 2 min 30 s dès qu'il reste 60 % des combattants, au plus tard à
5 min, jamais après l'ouverture du château), une météorite tombe en 6 s dans un endroit vide à
20-45 m du combattant qui a le plus d'éliminations au début de la chute (plus loin faute de
place). Elle se voit de toute l'île (boule de feu, colonne de lueur, carte, boussole) ; on ne
l'entend qu'à moins de 450 m (chute) et 550 m (impact), de moins en moins fort avec la distance.
À 7 m de l'impact, on meurt quoi qu'on porte. Du cratère sort l'idole d'obsidienne : 26 attaques,
essoufflement, sans repaire (il vous voit à 60 m et marche vers qui est à 140 m). Les gardes à
45 m l'attaquent et ses coups les atteignent. Les bots s'écartent de la chute.

Réglages : `game/meteor_rules.gd` (moment, chute, place visée), `magma_golem` dans
`creature_catalog.gd`, attaques `magma_*` dans `boss_catalog.gd` et `rules.gd`, apparence dans
`view/meteor_view.gd` et `boss_view.gd` (figure `magma`). Réglage de partie « Météorite » (oui
ou non). Essais : `tests/meteor_test.gd` ; images : `tools/capture_meteor.gd`.

## Le convoi

Une fois par partie (réglages « Convoi » et « Départ du convoi »), une charrette et son escorte
(deux lanciers et un archer, en plus des habitants) vont d'un bourg à un autre par les chemins.
L'annonce s'affiche et la carte le montre. Toucher à la charrette ou à un garde n'est un crime
que pour l'escorte, qui défend. Charrette brisée ou escorte tombée : butin riche à terre. Il
disparaît à destination ou dans la brume. Valeurs : `src/creatures/convoy_catalog.gd` et les
lignes `cart`, `convoy_guard` de `creature_catalog.gd` ; logique : `convoy.gd`.

L'escorte tombée et la charrette intacte, un joueur peut la conduire (touche de monte) : plus
lente qu'à pied en courant, réglages « drive » de la ligne `cart`. Les bots ne la conduisent pas.
