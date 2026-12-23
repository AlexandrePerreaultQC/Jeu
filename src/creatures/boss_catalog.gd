extends RefCounted
## Attaques des mini-boss : toutes annoncées au sol, toutes esquivables. Que des données ;
## boss_brain.gd choisit, boss_moves.gd applique. Dégâts, garde et nom : « cause », une
## entrée de Rules.ATTACKS.
##
## shape : « circle », « cone » (angle : demi-angle en degrés), « line » (length, width),
## « ring » (sans danger à moins de inner), « » (aucune zone).
## at : « self », « front » (offset m devant lui) ou « target » (sous les pieds de la cible ;
## count : autant de cibles au plus).
## windup : annonce (s) ; recover : il reste planté ensuite, c'est le moment de frapper.
## cooldown (s) ; near et far : distances à la cible où il y pense (m).
## effect : « dash » (il fonce au bout de la ligne), « blink » (il disparaît et reparaît loin).
## sight : un mur entre lui et la victime la protège. falls : ce qu'on voit tomber du ciel
## (view/boss_view.gd).

const MOVES := {
	"troll_slam": {"shape": "circle", "at": "front", "offset": 3.2, "radius": 5.0, "windup": 1.2,
			"recover": 1.9, "cooldown": 6.0, "near": 0.0, "far": 7.5, "cause": "troll_slam", "sight": true},
	"troll_sweep": {"shape": "cone", "at": "self", "radius": 6.0, "angle": 80.0, "windup": 0.9,
			"recover": 1.4, "cooldown": 3.5, "near": 0.0, "far": 6.0, "cause": "troll_sweep", "sight": true},
	"troll_boulder": {"shape": "circle", "at": "target", "radius": 3.5, "count": 1, "windup": 1.4,
			"recover": 1.2, "cooldown": 6.0, "near": 6.0, "far": 60.0, "cause": "troll_rock", "falls": "rock"},
	"mage_blink": {"shape": "", "at": "self", "windup": 0.4, "recover": 0.3, "cooldown": 12.0,
			"near": 0.0, "far": 4.0, "effect": "blink", "cause": "arcane"},
	"mage_nova": {"shape": "ring", "at": "self", "inner": 3.2, "radius": 10.0, "windup": 1.5,
			"recover": 1.8, "cooldown": 9.0, "near": 0.0, "far": 11.0, "cause": "nova", "sight": true},
	"mage_embers": {"shape": "circle", "at": "target", "radius": 3.0, "count": 3, "windup": 1.3,
			"recover": 1.2, "cooldown": 6.0, "near": 0.0, "far": 60.0, "cause": "ember", "falls": "fire"},
	"mage_bolt": {"shape": "line", "at": "self", "length": 30.0, "width": 2.2, "windup": 1.0,
			"recover": 0.9, "cooldown": 3.0, "near": 0.0, "far": 30.0, "cause": "arcane", "sight": true},
	"knight_charge": {"shape": "line", "at": "self", "length": 17.0, "width": 3.0, "windup": 1.1,
			"recover": 1.8, "cooldown": 8.0, "near": 6.0, "far": 24.0, "effect": "dash",
			"cause": "charge", "sight": true},
	"knight_whirl": {"shape": "circle", "at": "self", "radius": 4.5, "windup": 1.0, "recover": 1.5,
			"cooldown": 6.5, "near": 0.0, "far": 4.5, "cause": "whirl", "sight": true},
	"knight_cleave": {"shape": "cone", "at": "self", "radius": 5.0, "angle": 55.0, "windup": 0.85,
			"recover": 1.2, "cooldown": 3.0, "near": 0.0, "far": 5.0, "cause": "cleave", "sight": true},
	"knight_javelin": {"shape": "circle", "at": "target", "radius": 2.6, "count": 2, "windup": 1.1,
			"recover": 1.0, "cooldown": 6.0, "near": 8.0, "far": 60.0, "cause": "javelin", "falls": "spear"},
}

const RAGE_UNDER := 0.5     ## sous cette part de vie, il enchaîne plus vite
const RAGE_COOLDOWN := 0.65 ## facteur des délais entre deux attaques
const RESET_SECONDS := 20.0 ## sans combat ni coup reçu : il reprend toute sa vie
## Un coup porté de hors du repaire (à plus de `den` m de son centre, creature_catalog.gd)
## ne fait que cette part de ses dégâts ; le tireur en est averti.
const OUTSIDE_FACTOR := 0.15
const HEAR := 350.0         ## le fracas d'un combat s'entend à cette distance (m)
const DIN_EVERY := 2.5      ## au plus un fracas annoncé par ce temps (s)
