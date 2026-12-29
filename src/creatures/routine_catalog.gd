extends RefCounted
## La journée des habitants et ce qu'ils font quand on se bat près d'eux : tout ce qui se
## règle, sans aucun code. Mode d'emploi : docs/creatures.md.
## Les heures sont celles de la partie (world/weather.gd : un jour dure 840 s, soit 35 s
## par heure ; la partie commence entre 8 h et 11 h).

## Sorte d'habitant -> [[à partir de quelle heure, où], ...], dans l'ordre des heures.
## Avant la première ligne, c'est encore la dernière (la nuit). Les lieux sont dans PLACES.
## Une sorte absente (gardes, musicien, habitués) garde son poste.
## Le matin, le village fait son marché ; vers une heure moins le quart, on mange chez soi.
const DAYS := {
	"farmer": [[6.5, "field"], [12.7, "meal"], [13.7, "field"], [18.0, "tavern"], [22.0, "bed"]],
	"villager": [[7.0, "market"], [10.0, "craft"], [12.7, "meal"], [13.7, "craft"], [18.5, "tavern"], [22.0, "bed"]],
	"pauper": [[7.5, "square"], [12.7, "meal"], [13.7, "square"], [18.5, "tavern"], [22.5, "bed"]],
	"burgher": [[8.0, "market"], [10.0, "square"], [12.7, "meal"], [13.7, "square"], [18.5, "tavern"], [22.0, "bed"]],
	# Les marchands restent à leur étal tant qu'il fait jour.
	"pedlar": [[6.0, "stall"], [20.0, "tavern"], [22.0, "bed"]],
	"merchant": [[6.0, "stall"], [20.0, "tavern"], [22.0, "bed"]],
}
const SPREAD_HOURS := 0.6       ## chacun est en avance ou en retard d'au plus autant

## Lieu -> roam : promenade autour de sa place (m). fallback : lieu pris s'il n'existe pas
## dans son village (pas de champ, pas de taverne à portée).
const PLACES := {
	"field": {"roam": 5.0, "fallback": "craft"},   ## un champ du village (bâtiment « field »)
	"craft": {"roam": 3.0, "fallback": "square"},  ## à son métier, devant une maison
	"square": {"roam": 9.0},                       ## la place, autour du puits
	"stall": {"roam": -1.0},                       ## là où la partie l'a posé (-1 : « roam » du catalogue)
	"tavern": {"roam": 1.5, "fallback": "vigil"},  ## dans la taverne la plus proche
	"vigil": {"roam": 4.0},                        ## sans taverne : la veillée au puits
	"bed": {"roam": 0.0},                          ## chez lui, couché
	"meal": {"roam": 0.6, "fallback": "square"},   ## à table, chez lui
	"market": {"roam": 2.5, "fallback": "square"}, ## devant un étal du village
	"forge": {"roam": 0.0, "fallback": "craft"},   ## à l'enclume (world/work_spots.gd)
	"shore": {"roam": 0.0, "fallback": "craft"},   ## la canne à la main, au bord de l'eau
}

## Métiers : dans chaque village, le premier habitant de cette sorte va à ce poste au lieu
## du lieu « instead ». Le poste est donné par world/work_spots.gd ; sans place, pas de métier.
const JOBS := {
	"smith": {"kind": "villager", "instead": "craft", "place": "forge"},
	"fisher": {"kind": "villager", "instead": "craft", "place": "shore"},
}
const TAVERN_REACH := 150.0     ## la taverne d'un village voisin, au plus à cette distance
const TAVERN_SEATS := 10        ## places par taverne ; les autres font la veillée
const ARRIVE := 1.6             ## à cette distance de sa place, il y est
const ASLEEP_TALL := 0.55       ## hauteur du corps d'un dormeur (flèches et coups)
const GET_UP := 2.4             ## secondes pour se lever de son lit, le matin, avant de partir (view/slumber.gd)
const BATCH := 20               ## tics pour revoir tout le monde (20 : une fois par seconde)
## Loin de tous (personne pour le voir partir ni arriver), il est posé à sa nouvelle place
## sans marcher.
const UNSEEN := 140.0

## Le combat au village.
const ALARM := {
	"margin": 15.0,        ## un combat jusqu'à tant de mètres hors du village le concerne
	"calm": 25.0,          ## secondes sans coups avant de reprendre sa vie
	"notice": 22.0,        ## avant la cloche, seuls réagissent ceux qui sont à cette distance
	"wake": 12.0,          ## un combat à cette distance réveille un dormeur
	"ringer_reach": 70.0,  ## qui peut courir à la cloche
	"ringer_clear": 6.0,   ## sans être au cœur du combat
	"rings": 5,            ## coups de cloche
	"ring_gap": 2.0,       ## secondes entre deux coups
	"ring_again": 45.0,    ## la cloche ne reprend pas avant ce délai
	"guards": 2,           ## gardes qui viennent voir avant la cloche
	"guards_bell": 4,      ## et après
	"guard_reach": 70.0,   ## d'aussi loin
	"look_near": 4.0,      ## ils s'arrêtent à cette distance du lieu du combat
	"give_up": 20.0,       ## secondes au plus pour atteindre la cloche
}
## Avant la cloche, ce que fait un habitant : poids de chaque réaction.
## hide : se mettre à l'abri dans une maison ; flee : s'éloigner d'abord en courant.
const REACTIONS := {"hide": 0.65, "flee": 0.35}
const FLEE_FIRST := 4.0         ## secondes de course avant d'aller se cacher
## La cloche : sur le toit du puits de chaque village.
const BELL := {
	"stand": 2.4,          ## le sonneur vise ce point à côté du puits
	"reach": 4.0,          ## et tire la corde dès qu'il en est à cette distance
	"height": 3.55,        ## hauteur du battant
	"hear": 260.0,         ## on l'entend d'aussi loin (voir le son « bell »)
}
