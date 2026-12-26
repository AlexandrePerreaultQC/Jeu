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
## gesture : élan et frappe qu'on voit (view/boss_gestures.gd) ; les attaques du seigneur
## ont les gestes d'un combattant (view/resident_view.gd).
## effect : « dash » (il fonce au bout de la ligne), « blink » (il disparaît et reparaît loin),
## « leap » (il bondit au milieu de la zone visée).
## then : attaque enchaînée sans répit.
## lunge : au lancement, il avance d'autant vers sa cible (sans la dépasser).
## cling : la cible est restée à moins de `far` depuis tant de secondes : elle passe avant.
## chain : ne se lance que par enchaînement.
## sight : un mur entre lui et la victime la protège. falls : ce qu'on voit tomber du ciel
## (view/boss_view.gd).

const MOVES := {
	"troll_slam": {"gesture": "overhead", "shape": "circle", "at": "front", "offset": 2.6, "radius": 3.8, "windup": 1.1,
			"recover": 1.4, "cooldown": 4.5, "near": 0.0, "far": 7.5, "cause": "troll_slam", "sight": true},
	"troll_sweep": {"gesture": "sweep", "shape": "cone", "at": "self", "radius": 4.5, "angle": 80.0, "windup": 0.9,
			"recover": 1.3, "cooldown": 3.2, "near": 0.0, "far": 6.0, "cause": "troll_sweep", "sight": true},
	"troll_boulder": {"gesture": "hurl", "shape": "circle", "at": "target", "radius": 3.5, "count": 1, "windup": 1.1,
			"recover": 0.7, "cooldown": 7.0, "near": 6.5, "far": 60.0, "cause": "troll_rock", "falls": "rock"},
	"mage_blink": {"gesture": "vanish", "shape": "", "at": "self", "windup": 0.4, "recover": 0.3, "cooldown": 12.0,
			"near": 0.0, "far": 4.0, "effect": "blink", "cause": "arcane"},
	"mage_nova": {"gesture": "burst", "shape": "ring", "at": "self", "inner": 3.2, "radius": 10.0, "windup": 1.5,
			"recover": 1.8, "cooldown": 9.0, "near": 0.0, "far": 11.0, "cause": "nova", "sight": true},
	"mage_embers": {"gesture": "call", "shape": "circle", "at": "target", "radius": 3.0, "count": 3, "windup": 1.3,
			"recover": 1.2, "cooldown": 6.0, "near": 0.0, "far": 60.0, "cause": "ember", "falls": "fire"},
	"mage_bolt": {"gesture": "point", "shape": "line", "at": "self", "length": 30.0, "width": 2.2, "windup": 1.0,
			"recover": 0.9, "cooldown": 3.0, "near": 0.0, "far": 30.0, "cause": "arcane", "sight": true},
	"knight_charge": {"gesture": "rally", "shape": "line", "at": "self", "length": 17.0, "width": 3.0, "windup": 1.1,
			"recover": 1.8, "cooldown": 8.0, "near": 6.0, "far": 24.0, "effect": "dash",
			"cause": "charge", "sight": true},
	"knight_whirl": {"gesture": "whirl", "shape": "circle", "at": "self", "radius": 4.5, "windup": 1.0, "recover": 1.5,
			"cooldown": 6.5, "near": 0.0, "far": 4.5, "cause": "whirl", "sight": true},
	"knight_cleave": {"gesture": "cleave", "shape": "cone", "at": "self", "radius": 5.0, "angle": 55.0, "windup": 0.85,
			"recover": 1.2, "cooldown": 3.0, "near": 0.0, "far": 5.0, "cause": "cleave", "sight": true},
	"knight_javelin": {"gesture": "throw", "shape": "circle", "at": "target", "radius": 2.6, "count": 2, "windup": 1.1,
			"recover": 1.0, "cooldown": 6.0, "near": 8.0, "far": 60.0, "cause": "javelin", "falls": "spear"},
	# Le seigneur : trois coups qui avancent, un bond et une charge qui rattrapent qui
	# s'éloigne, un fracas autour de lui contre qui reste collé.
	"lord_slash": {"shape": "cone", "at": "self", "radius": 3.8, "angle": 55.0, "windup": 0.65,
			"recover": 0.0, "cooldown": 3.0, "near": 0.0, "far": 6.0, "cause": "lord_slash",
			"sight": true, "lunge": 2.5, "then": "lord_backslash"},
	"lord_backslash": {"shape": "cone", "at": "self", "radius": 3.8, "angle": 55.0, "windup": 0.55,
			"recover": 0.0, "cooldown": 0.0, "near": 0.0, "far": 6.0, "cause": "lord_slash",
			"sight": true, "lunge": 2.5, "then": "lord_finisher", "chain": true},
	"lord_finisher": {"shape": "cone", "at": "self", "radius": 4.4, "angle": 70.0, "windup": 0.8,
			"recover": 1.6, "cooldown": 0.0, "near": 0.0, "far": 6.0, "cause": "lord_finisher",
			"sight": true, "lunge": 3.0, "chain": true},
	"lord_leap": {"shape": "circle", "at": "target", "radius": 3.6, "count": 1, "windup": 0.85,
			"recover": 1.2, "cooldown": 4.5, "near": 5.0, "far": 40.0, "effect": "leap",
			"cause": "lord_leap"},
	"lord_charge": {"shape": "line", "at": "self", "length": 24.0, "width": 3.0, "windup": 0.8,
			"recover": 1.3, "cooldown": 5.0, "near": 5.0, "far": 40.0, "effect": "dash",
			"cause": "lord_charge", "sight": true},
	# Le Dragon de brume (world/dragon_catalog.gd). Son souffle s'arrête aux rochers du
	# plateau ; après chaque attaque il reste longtemps planté. « dragon_rain » et
	# « dragon_slam » ne se lancent que pendant et après ses envols (game/dragon_quest.gd).
	"dragon_breath": {"gesture": "breath", "shape": "cone", "at": "self", "radius": 17.0, "angle": 26.0, "windup": 1.5,
			"recover": 2.6, "cooldown": 8.0, "near": 0.0, "far": 22.0, "cause": "frost_breath", "sight": true},
	"dragon_bite": {"gesture": "bite", "shape": "cone", "at": "self", "radius": 6.5, "angle": 40.0, "windup": 0.85,
			"recover": 1.6, "cooldown": 3.6, "near": 0.0, "far": 7.5, "cause": "dragon_bite", "sight": true, "lunge": 2.5},
	"dragon_tail": {"gesture": "tail", "shape": "circle", "at": "self", "radius": 6.2, "windup": 1.2, "recover": 1.8,
			"cooldown": 7.5, "near": 0.0, "far": 5.5, "cling": 2.5, "cause": "dragon_tail", "sight": true},
	"dragon_pounce": {"gesture": "rear", "shape": "circle", "at": "target", "radius": 5.0, "count": 1, "windup": 1.1,
			"recover": 1.6, "cooldown": 8.0, "near": 10.0, "far": 40.0, "effect": "leap", "cause": "dragon_pounce"},
	"dragon_rain": {"gesture": "", "shape": "circle", "at": "target", "radius": 3.4, "count": 3, "windup": 1.4,
			"recover": 0.2, "cooldown": 0.0, "near": 0.0, "far": 80.0, "cause": "frost_shard", "falls": "frost",
			"chain": true},
	"dragon_slam": {"gesture": "rear", "shape": "circle", "at": "self", "radius": 7.5, "windup": 1.5, "recover": 3.4,
			"cooldown": 0.0, "near": 0.0, "far": 80.0, "cause": "dragon_slam", "chain": true},
	"lord_quake": {"shape": "circle", "at": "self", "radius": 5.0, "windup": 0.95, "recover": 1.4,
			"cooldown": 7.0, "near": 0.0, "far": 3.2, "cling": 2.0, "cause": "lord_quake",
			"sight": true},
}

const RAGE_UNDER := 0.5     ## sous cette part de vie, il enchaîne plus vite
const RAGE_COOLDOWN := 0.65 ## facteur des délais entre deux attaques
## Rage d'un boss « fierce » (creature_catalog.gd) : il court aussi plus vite et annonce
## ses coups moins longtemps.
const RAGE_PACE := 1.12
const RAGE_WINDUP := 0.85
const RESET_SECONDS := 20.0 ## sans combat ni coup reçu : il reprend toute sa vie
## Un coup porté de hors du repaire (à plus de `den` m de son centre, creature_catalog.gd)
## ne fait que cette part de ses dégâts ; le tireur en est averti.
const OUTSIDE_FACTOR := 0.15
const HEAR := 350.0         ## le fracas d'un combat s'entend à cette distance (m)
const DIN_EVERY := 2.5      ## au plus un fracas annoncé par ce temps (s)
