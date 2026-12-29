extends RefCounted
## Ce qui bouge et s'allume sur la montagne du dragon (dragon_site_view.gd). Les formes et les places viennent des
## modèles (tools/concepts/ia/lieux/montagne_*.py) ; les éveils se comptent de 0 (éteint) à 1 (comme sur la planche).

## Un gardien : au repos, le temps qu'il met à s'éveiller ou à s'éteindre (s), son éclat au moment de l'écho.
const STATUE := {"rest": 0.12, "seconds": 0.6, "flash": 2.6}
## Le feu qui court de son pied à la porte : m/s ; et le temps qu'il met à mourir après une erreur (s). dull : là, ce
## sont des cristaux pris dans le dallage : éteints, on les voit encore, à cet éveil.
const TRAIL := {"speed": 14.0, "dies": 0.7, "dull": {"orgues": 0.12}}
## Le cristal que certaines montagnes font paraître au-dessus : tours (rad/s), va-et-vient (m, s).
const CRYSTAL := {"spin": 1.6, "bob": 0.12, "seconds": 3.2}
## La porte : au repos, puis de plus en plus vive à chaque feu qui l'atteint ; ouverte, elle tremble et
## s'enfonce de toute sa hauteur, et d'un peu plus.
const GATE := {"rest": 0.2, "flash": 2.2, "seconds": 2.8, "shake": 0.22, "deeper": 0.6}
const WALL := {"beside": 8.0, "high": 16.0} ## ce qui barre le passage : plus large que le sentier, haut
## L'œuf bat comme un cœur, plus fort à chaque coup reçu.
const EGG := {"rest": 0.45, "beat": 1.25, "pulse": 0.4, "each": 0.45}
## Brisé : à cette part de sa hauteur ; ce qu'il en luit d'abord, puis après tant de secondes.
const SHELL := {"broken": 0.42, "flash": 3.0, "rest": 0.25, "seconds": 5.0}
const NEST := {"flat": Vector3(1.12, 0.3, 1.12), "seconds": 0.8} ## le dragon l'écrase en sortant
const HEART := {"rest": 0.5, "beat": 3.4, "pulse": 0.9}            ## le cœur gelé (47.2)
const FLOAT := {"high": 0.5, "seconds": 11.0}                      ## les roches qui flottent (47.3)
const SHAKE := {"seconds": 0.5, "statue": 0.10, "egg": 0.12}       ## frappé, on tremble (m, au sommet)
const THUMP := [[0.0, 1.0], [0.30, 0.65]]                           ## un battement : [quand (s), force]
const THUMP_SECONDS := 0.13
## Vraies lumières des pièces à part, aux plus proches : combien, choisies tous les tant de secondes, jusqu'où (m).
const LAMPS := {"count": 3, "every": 0.25, "reach": 80.0}

## La tourmente qui couronne le sommet pendant le combat : on la voit de toute l'île.
const STORM := {"ring": {"radius": 34.0, "inner": 16.0, "height": 22.0}, "lift": 14.0, "amount": 80, "size": 20.0,
		"seconds": 7.0, "speed": [1.0, 3.5], "spread": 0.4, "spin": 0.3, "color": Color(0.42, 0.50, 0.66, 0.5)}
