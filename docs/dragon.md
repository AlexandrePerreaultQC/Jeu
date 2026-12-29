# Le dragon de la montagne (boss caché)

Demandé par Alexandre le 26 décembre 2026. Rien ne l'annonce sur la carte : il faut le trouver.

Trois dragons depuis le 28 décembre (choix 25.1 à 25.3 d'Alexandre), un seul par île, tiré de son numéro : le Vieux Roi des glaces, le Dragon des aurores et le Dormeur sous la colline. Ils ont 22 attaques communes, cinq ou six à eux et chacun son butin (tableau dans `creatures.md`). L'énigme et l'œuf sont les mêmes.

Chaque dragon a sa montagne depuis le 29 décembre (choix 47.1 à 47.3 d'Alexandre : « tous les garder et en attribuer un par boss ») :

| Dragon | Montagne | `layout` |
| --- | --- | --- |
| Dormeur sous la colline | 47.1, l'Escalier des géants : des colosses portent le sommet, braseros et cascades gelées | `escalier` |
| Vieux Roi des glaces | 47.2, le Glacier aux ossements : un crâne de dragon ferme la porte, on monte entre ses côtes | `glacier` |
| Dragon des aurores | 47.3, les Orgues de l'aurore : basalte fendu de cristaux, blocs qui flottent | `orgues` |

## Ce que vit le joueur

1. **La placette.** Au pied de la plus haute montagne, trois statues (renard, corbeau, loup), une stèle et une porte de glace qui barre le sentier. La stèle montre les trois bêtes dans un ordre, marqué d'un, deux et trois points ; cet ordre change à chaque partie.
2. **L'énigme des trois échos.** On frappe les statues au corps à corps, dans l'ordre de la stèle. Un écho juste éveille son gardien, chante une note, et un feu court de son pied jusqu'à la porte. Une erreur remet tout à zéro et réveille trois gobelins. Le bon ordre enfonce la porte dans le sol.
3. **La montée.** Une corniche fait presque le tour de la montagne, le vide d'un côté. Toutes les neuf secondes, une rafale descend du sommet : on la voit et on l'entend venir (traits, flocons, nuée qui roule en tête, hurlement), puis elle emporte vers le bas qui n'est pas derrière l'une des dix colonnes du sentier. Quand elle retombe, on court jusqu'à la colonne suivante. On monte debout, à son allure ; compter environ une minute et demie. (Demandé par Alexandre le 28 décembre 2026, à la place du verglas qu'on passait accroupi.)
4. **Le nid.** Au sommet, un grand plateau, six rochers et un œuf. Le dragon n'est pas là.
5. **L'œuf.** Trois coups le brisent. Le dragon paraît alors loin dans le ciel en criant (toute l'île l'entend et lit l'annonce). Il passe au-dessus de tout, replie ses ailes, plonge vers le milieu du plateau, puis les rouvre d'un coup pour freiner et se poser : dix secondes en tout.
6. **Le combat.** Il mord, fouette de la queue, bondit, et souffle une brume glacée qui blesse et gèle (on avance presque deux fois moins vite pendant quelques secondes) ; les rochers arrêtent le souffle. À deux tiers puis un tiers de sa vie, il s'envole, tourne au-dessus du plateau en faisant pleuvoir le givre (aux Orgues, il monte tout droit entre les aiguilles et replonge), puis se repose lourdement : il reste alors planté un long moment, c'est l'heure de frapper. On ne le touche qu'au sol, au corps à corps (ou à l'arc). Une tourmente couronne le sommet pendant tout le combat : on la voit de loin, et ses rugissements portent à 900 m. Avant ses souffles et sa plus grande attaque, il crie un mot de sa langue, écrit à l'écran : qui le connaît sait ce qui vient.
7. **La récompense.** Selon le dragon, la lame de givre (ses coups gèlent), la lance des aurores ou le pavois de la colline, avec deux potions et une armure de niveau 3.

S'il perd de vue tout le monde, il reprend sa vie et le combat recommence du début.

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Taille du plateau, largeur du sentier, statues, coups de l'œuf | `src/world/dragon_catalog.gd` |
| Ses vols, étape par étape (instant, distance au milieu, hauteur, côté) : l'arrivée, et l'envol propre à chaque montagne | `ARRIVE`, `DIVE`, `FLIGHTS`, même fichier ; puis lancer `tests/flight_test.gd` |
| Son attitude en vol (planer, plonger, monter, freiner) et le rythme de ses ailes | `POSES` dans `src/view/dragon_gestures.gd` ; `FLIGHT`, `STROKE` dans `src/view/dragon_motion.gd` |
| Jusqu'où il s'éloigne du milieu, au sol | `arena` (et `penned`), `src/creatures/creature_catalog.gd` |
| Les rafales : rythme, durée, force, vitesse, abri, ce qu'on en entend | `WIND`, même fichier |
| Ce qu'on en voit : nombre, tailles, couleurs de chaque montagne | `src/view/wind_settings.gd` |
| Quelle montagne pour quel dragon | `KINDS` dans `tools/concepts/ia/lieux/plan_montagne.py`, puis refaire le plan |
| Tracé du sentier, colonnes, rochers, emplacements de chaque montagne | `src/world/dragon_layouts.gd`, **fabriqué** avec les modèles : ne pas l'écrire à la main |
| Quels dragons peuvent venir | `KINDS` dans `src/world/dragon_catalog.gd` |
| Vie, armure, attaques et butin de chacun | `mist_dragon`, `aurora_dragon`, `hill_dragon` dans `KINDS`, `src/creatures/creature_catalog.gd` |
| Les attaques (portée, élan, repos, cadence) | communes : `dragon_…` ; propres : `king_…`, `aurora_…`, `hill_…` dans `MOVES`, `src/creatures/boss_catalog.gd` |
| Dégâts et gel de ses attaques, lame de givre, force du gel | `ATTACKS`, `WEAPONS`, `CHILL_PACE` dans `src/game/rules.gd` |
| Allure et lumières de chacun ; articulations, attitudes et gestes communs | `LOOKS` ; `SHAPE`, `POSES`, `GESTURES` dans `src/view/dragon_view.gd` |
| Éveil des gardiens, feu qui court, porte, œuf, nid, tourmente | `src/view/dragon_site_settings.gd` |
| Leurs voix, leurs mots et les attaques qui se crient | `DRAGON_VOICES` et `"shout"` dans `MOVE_SOUNDS`, `src/audio/sound_catalog.gd` ; voir `sons.md`, « La langue des dragons » |
| Autres sons | `echo_…`, `ice_crack`, `egg_crack`, `dragon_…` et `DRAGON_SOUNDS` dans `src/audio/sound_catalog.gd` |
| Annonces | `DRAGON_NEWS` dans `src/ui/hud.gd` |
| Modèles | `tools/concepts/ia/dragon/` (les dragons), `tools/concepts/ia/lieux/` (les montagnes) : voir `modeles.md` |

## Comment c'est fait

- `src/world/dragon_plan.gd` pose la montagne à la fin de la génération : un tracé tout fait (`dragon_layouts.gd`), tourné d'un quart de tour ou retourné, posé là où l'île s'y prête le mieux ; voir « Où la montagne se pose ».
- `src/world/peak_ground.gd` donne le sol exact du sentier, de la placette et du sommet, tel que le modèle le montre (`assets/decor/lieux/sol_*.res`) : on marche sur les marches qu'on voit. Là où une fente est plus étroite qu'un corps, ou un creux trop profond pour en ressortir d'un saut, le sol est relevé (`open_up`, `tools/concepts/ia/lieux/jeu_montagne.py`).
- `src/world/dragon_wind.gd` dit, d'après l'heure de la partie et l'endroit, si une rafale souffle et ce qu'elle emporte. Le serveur, les joueurs, les joueurs automatiques, l'image et le son y lisent la même chose, sans rien s'envoyer. `src/view/wind_view.gd` la dessine : `shaders/dragon_wind.gdshaderinc` refait le même calcul ; changer une formule, c'est la changer aux deux endroits.
- `src/view/dragon_site_view.gd` anime les pièces à part du modèle (`site_part.gd`) ; le reste de la montagne est un lieu d'un seul tenant (`site_view.gd`), comme les villages côtiers.
- `src/world/dragon_flight.gd` dit où il est à chaque instant d'un vol, et de quel côté il regarde, d'après les étapes de `dragon_catalog.gd` : une courbe sans à-coup, la même pour le serveur, les essais et les images.
- `src/game/dragon_quest.gd` tient l'état de la partie (`SEALED`, `OPEN`, `AWAKE`, `DONE`) : énigme, porte, œuf, arrivée, envols. Le combat au sol est celui des autres boss (`boss_brain.gd`, `boss_moves.gd`).
- Les joueurs bougent chez eux : le serveur refuse de traverser la porte close, d'entrer sur le plateau par la falaise et de remonter une rafale hors d'un abri (`claim_ok`, avec le retard et l'écart que pardonne `WIND`).
- Le serveur n'envoie l'ordre des statues qu'aux joueurs proches de la stèle ; le dragon, lui, est envoyé à tout le monde.

## Essais

- `tests/dragon_test.gd` : énigme, porte, œuf, arrivée, envols, gel, butin, vues. `tests/peak_test.gd` : les trois montagnes, leur sol, leurs abris, leurs pièces, le chemin des joueurs automatiques. `tests/climb_test.gd` : le vrai personnage, avec ses collisions, monte et redescend sans un refus du serveur.
- `tests/flight_test.gd` : le vrai dragon animé suit chacun de ses vols, depuis neuf places et caps, et l'essai compare son cou, sa queue et ses ailes à la vraie forme de la montagne ; aucun ne doit la toucher. `--detail` dit quoi et quand, `--lieu=orgues` n'en essaie qu'une.
- `godot --headless --path . -s tools/bench_bosses.gd -- hill_dragon --combats=10` : combats d'un joueur simulé (épée, armure 3, bouclier 2) qui esquive comme un bot moyen, sur l'île 1. Le 28 décembre : 7, 10 et 8 victoires sur 10 contre le Vieux Roi, le Dragon des aurores et le Dormeur, en un peu plus de deux minutes. La difficulté réelle reste à juger par Alexandre.
- Images : `tools/capture_dragon.gd` (l'île 1 a les Orgues, la 3 l'Escalier, la 4 le Glacier).

## Limites connues

- Des bots tentent aussi la quête (`src/bots/dragon_hunt.gd`) : au plus trois, dans certaines parties, près de la montagne et en état. Ils lisent la stèle, frappent les statues, montent d'abri en abri, réveillent le dragon, se mettent derrière un rocher pour se soigner et redescendent. En parties de bots, le dragon s'éveille environ une fois sur six ; un humain ne l'a pas encore vu.
- Tard dans la partie, la brume peut recouvrir la montagne.
- Le dragon n'a pas de collision chez le joueur : on peut entrer dans son corps à l'écran (le serveur, lui, compte bien sa carrure pour les coups).

## Où la montagne se pose

La montagne est un modèle fini, falaises et raccord compris : elle ne se plie pas à l'île. `dragon_plan.gd` compare le relief de l'île au sien, à chaque place et dans quatre sens (un quart de tour à la fois), et garde la place où il y a le moins à rattraper, sans gêner un bâtiment, une porte, une route ni un repaire (`SITE`). Il la pose, puis vérifie qu'on vient à pied jusqu'à la placette et que le sommet, porte close, ne se rejoint par aucun autre côté ; sinon il défait et essaie la place suivante. Les 24 îles d'essai ont toutes leur dragon ; une île sans place n'aurait ni montagne ni quête (`IslandData.dragon` vide), et tout le reste marcherait.

## Il ne passe à travers rien

Alexandre, le 29 décembre 2026 : « Quand les dragons arrivent dans l'arène ils passent à travers des obstacles. » C'était vrai : la descente en spirale rasait le plateau entre trois et sept mètres de haut, à travers les colonnes et les aiguilles.

- **En vol**, il vient de plus haut que tout et descend au milieu, là où rien ne dépasse. Aux Orgues, l'espace entre les aiguilles n'est assez large que dans un sens (`NARROW`) : il s'y tourne avant de monter ou de plonger.
- **Au sol**, long de quinze mètres, il toucherait les rochers, qui commencent à treize mètres du milieu. Il reste donc à moins de `arena` mètres du milieu ; `penned` limite aussi ses bonds, et il ne bondit que si ce bond atteint quelqu'un : c'est donc une attaque contre qui est tout près, à moins de huit mètres du milieu (`near` de `dragon_pounce`). `dragon_quest.hold`, après les déplacements et les attaques, l'y ramène : il ne tombe donc plus sur la corniche, d'où il ne remontait jamais (chasse aux bogues du 26 décembre).
- Reste : sur 480 envols tirés au hasard, quatre frôlent un rocher du bout de l'aile, moins d'un vingtième de seconde.
- Reste aussi : aux Orgues, quand il se dresse au bord de sa zone en tournant le côté au milieu, le bout d'une aile touche une aiguille à 7 ou 8 mètres du sol (6 placements sur 160, moins d'une demi-seconde). Une zone encore plus petite n'y changerait presque rien.

## Règles ajoutées à la relecture

- Dans une rafale, hors d'un abri, rien ne remonte : ni bottes, ni monture, ni élan (`DragonWind.blown`, chez le client). Le serveur refait le calcul et ne pardonne que le retard de l'horloge et de ses messages (`WIND.late`, `WIND.slack`).
- Au sommet, les cornes, les portails et les pierres levées du bord sont pleins. Un rocher que l'un d'eux touche ne se contourne que d'un côté (`rock_closed`) : les joueurs automatiques le savent.
- On n'arrive sur le plateau que par le sentier. Qui en est tombé sur le rebord y remonte pendant `TOP_AGAIN` secondes ; au-delà, il refait la montée.
- Cette règle juge le sol sous le joueur (`_over_top`), pas sa hauteur : au pied de la falaise, qui saute plus haut que le bord n'est pas retenu en l'air.
- Une colonne pleine a la hauteur que l'image montre à cet endroit (`column`, `jeu_montagne.py`) : une flèche ne se plante pas dans le vide au-dessus d'elle.
- Les gobelins de l'énigme : au plus `WAKE_MAX` réveils par partie, et aucun tant que les précédents vivent.
- Une montagne dont le sommet se rejoindrait porte close est défaite (vérifié à la génération).
