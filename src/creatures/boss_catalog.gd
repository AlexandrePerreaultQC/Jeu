extends RefCounted
## Attaques des mini-boss : toutes annoncées au sol, toutes esquivables. Que des données ;
## boss_brain.gd choisit, boss_moves.gd applique. Dégâts, garde et nom : « cause », une
## entrée de Rules.ATTACKS.
##
## Pour qu'on ne les apprenne pas par cœur : chaque boss en a onze ou plus, tirées au sort
## sans reprendre les MEMORY dernières, celles qu'on n'a pas vues depuis longtemps d'abord ; l'annonce dure plus ou moins
## longtemps (WINDUP_JITTER) et certaines sont parfois suivies d'une autre (« then »).
##
## shape : « circle », « cone » (angle : demi-angle en degrés), « line » (length, width),
## « ring » (sans danger à moins de inner), « » (aucune zone).
## at : « self », « front » (offset m devant lui), « target » (sous les pieds de la cible ;
## count : autant de cibles au plus) ou un motif de plusieurs zones :
## « fan » (count zones partant de lui,
## écartées de spread degrés), « path » (count zones alignées vers la cible, la première à
## offset m puis tous les step m), « scatter » (count zones semées dans son repaire, la
## première sur la cible).
## turn : la zone est tournée d'autant de degrés (> 0 : vers sa droite).
## windup : annonce (s) ; recover : il reste planté ensuite, c'est le moment de frapper.
## cooldown (s) ; near et far : distances à la cible où il y pense (m).
## gesture : élan et frappe qu'on voit (view/boss_gestures.gd) ; les attaques du seigneur
## ont les gestes d'un combattant (view/resident_view.gd).
## effect : « dash » (il fonce au bout de la ligne), « blink » (il disparaît et reparaît loin),
## « leap » (il bondit au milieu de la zone visée), « retreat » (il saute de « back » m en
## arrière).
## then : attaque enchaînée sans répit : son nom, ou {nom: chance} (le reste : aucune).
## lunge : au lancement, il avance d'autant vers sa cible (sans la dépasser).
## cling : la cible est restée à moins de `far` depuis tant de secondes : elle passe avant.
## chain : ne se lance que par enchaînement.
## sight : un mur entre lui et la victime la protège. falls : ce qu'on voit tomber du ciel
## (view/boss_view.gd).

const MOVES := {
	"troll_slam": {"gesture": "overhead", "shape": "circle", "at": "front", "offset": 2.6, "radius": 3.8, "windup": 1.1,
			"recover": 1.4, "cooldown": 4.5, "near": 0.0, "far": 7.5, "cause": "troll_slam", "sight": true},
	"troll_sweep": {"gesture": "sweep", "shape": "cone", "at": "self", "radius": 4.5, "angle": 80.0, "windup": 0.9,
			"recover": 1.3, "cooldown": 3.2, "near": 0.0, "far": 6.0, "cause": "troll_sweep", "sight": true,
			"then": {"troll_stomp": 0.3}},
	"troll_boulder": {"gesture": "hurl", "shape": "circle", "at": "target", "radius": 3.5, "count": 1, "windup": 1.1,
			"recover": 0.7, "cooldown": 7.0, "near": 6.5, "far": 60.0, "cause": "troll_rock", "falls": "rock"},
	"mage_bolt2": {"gesture": "point", "shape": "line", "at": "self", "length": 30.0, "width": 2.2, "windup": 0.8,
			"recover": 1.1, "cooldown": 0.0, "near": 0.0, "far": 30.0, "cause": "arcane", "sight": true, "chain": true},
	"mage_blink": {"gesture": "vanish", "shape": "", "at": "self", "windup": 0.4, "recover": 0.3, "cooldown": 12.0,
			"near": 0.0, "far": 4.0, "effect": "blink", "cause": "arcane"},
	"mage_nova": {"gesture": "burst", "shape": "ring", "at": "self", "inner": 3.2, "radius": 10.0, "windup": 1.5,
			"recover": 1.8, "cooldown": 9.0, "near": 0.0, "far": 11.0, "cause": "nova", "sight": true},
	"mage_embers": {"gesture": "call", "shape": "circle", "at": "target", "radius": 3.0, "count": 3, "windup": 1.3,
			"recover": 1.2, "cooldown": 6.0, "near": 0.0, "far": 60.0, "cause": "ember", "falls": "fire"},
	"mage_bolt": {"gesture": "point", "shape": "line", "at": "self", "length": 30.0, "width": 2.2, "windup": 1.0,
			"recover": 0.9, "cooldown": 3.0, "near": 0.0, "far": 30.0, "cause": "arcane", "sight": true,
			"then": {"mage_bolt2": 0.4}},
	"knight_charge": {"gesture": "rally", "shape": "line", "at": "self", "length": 17.0, "width": 3.0, "windup": 1.1,
			"recover": 1.8, "cooldown": 8.0, "near": 6.0, "far": 24.0, "effect": "dash",
			"cause": "charge", "sight": true},
	"knight_whirl": {"gesture": "whirl", "shape": "circle", "at": "self", "radius": 4.5, "windup": 1.0, "recover": 1.5,
			"cooldown": 6.5, "near": 0.0, "far": 4.5, "cause": "whirl", "sight": true},
	"knight_cleave": {"gesture": "cleave", "shape": "cone", "at": "self", "radius": 5.0, "angle": 55.0, "windup": 0.85,
			"recover": 1.2, "cooldown": 3.0, "near": 0.0, "far": 5.0, "cause": "cleave", "sight": true,
			"then": {"knight_thrust": 0.35}},
	"knight_javelin": {"gesture": "throw", "shape": "circle", "at": "target", "radius": 2.6, "count": 2, "windup": 1.1,
			"recover": 1.0, "cooldown": 6.0, "near": 8.0, "far": 60.0, "cause": "javelin", "falls": "spear"},
	# Le seigneur : trois coups qui avancent, un bond et une charge qui rattrapent qui
	# s'éloigne, un fracas autour de lui contre qui reste collé.
	"lord_slash": {"shape": "cone", "at": "self", "radius": 3.8, "angle": 55.0, "windup": 0.65,
			"recover": 0.0, "cooldown": 3.0, "near": 0.0, "far": 6.0, "cause": "lord_slash",
			"sight": true, "lunge": 2.5, "then": {"lord_backslash": 0.8}},
	"lord_backslash": {"shape": "cone", "at": "self", "radius": 3.8, "angle": 55.0, "windup": 0.55,
			"recover": 0.0, "cooldown": 0.0, "near": 0.0, "far": 6.0, "cause": "lord_slash",
			"sight": true, "lunge": 2.5, "then": {"lord_finisher": 0.6, "lord_spin": 0.4}, "chain": true},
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
	# --- Troll, suite -------------------------------------------------------
	"troll_stomp": {"gesture": "stomp", "shape": "circle", "at": "self", "radius": 3.4, "windup": 0.9,
			"recover": 1.0, "cooldown": 5.0, "near": 0.0, "far": 3.6, "cause": "troll_stomp", "sight": true},
	"troll_shockwave": {"gesture": "overhead", "shape": "ring", "at": "self", "inner": 3.4, "radius": 8.0, "windup": 1.5,
			"recover": 1.7, "cooldown": 9.0, "near": 0.0, "far": 8.0, "cause": "troll_stomp", "sight": true},
	"troll_backhand": {"gesture": "backhand", "shape": "cone", "at": "self", "radius": 4.8, "angle": 75.0, "turn": 60.0,
			"windup": 0.85, "recover": 1.1, "cooldown": 4.0, "near": 0.0, "far": 5.0, "cause": "troll_sweep", "sight": true},
	"troll_charge": {"gesture": "rally", "shape": "line", "at": "self", "length": 13.0, "width": 2.8, "windup": 1.1,
			"recover": 1.9, "cooldown": 8.0, "near": 4.5, "far": 22.0, "effect": "dash", "cause": "troll_charge", "sight": true},
	"troll_jump": {"gesture": "leap", "shape": "circle", "at": "target", "radius": 3.8, "count": 1, "windup": 1.2,
			"recover": 1.6, "cooldown": 9.0, "near": 4.0, "far": 18.0, "effect": "leap", "cause": "troll_slam"},
	"troll_rockfall": {"gesture": "call", "shape": "circle", "at": "scatter", "radius": 2.2, "count": 6, "windup": 1.5,
			"recover": 1.2, "cooldown": 11.0, "near": 0.0, "far": 40.0, "cause": "troll_rock", "falls": "rock"},
	"troll_fissure": {"gesture": "overhead", "shape": "circle", "at": "path", "radius": 1.7, "count": 4, "offset": 3.0,
			"step": 3.0, "windup": 1.2, "recover": 1.4, "cooldown": 6.0, "near": 0.0, "far": 14.0, "cause": "troll_slam"},
	"troll_clap": {"gesture": "burst", "shape": "cone", "at": "self", "radius": 8.0, "angle": 24.0, "windup": 0.9,
			"recover": 1.0, "cooldown": 5.5, "near": 0.0, "far": 8.0, "cause": "troll_sweep", "sight": true},
	# --- Sorcier, suite -----------------------------------------------------
	"mage_fan": {"gesture": "point", "shape": "line", "at": "fan", "count": 3, "spread": 26.0, "length": 22.0,
			"width": 1.7, "windup": 1.2, "recover": 1.0, "cooldown": 6.0, "near": 0.0, "far": 22.0, "cause": "arcane", "sight": true},
	"mage_cross": {"gesture": "burst", "shape": "line", "at": "fan", "count": 4, "spread": 90.0, "turn": 45.0, "length": 16.0,
			"width": 2.0, "windup": 1.3, "recover": 1.2, "cooldown": 9.0, "near": 0.0, "far": 14.0, "cause": "arcane", "sight": true},
	"mage_cage": {"gesture": "call", "shape": "ring", "at": "target", "inner": 2.0, "radius": 6.0, "count": 1, "windup": 1.3,
			"recover": 1.1, "cooldown": 9.0, "near": 0.0, "far": 40.0, "cause": "ember"},
	"mage_comet": {"gesture": "call", "shape": "circle", "at": "target", "radius": 5.2, "count": 1, "windup": 1.9,
			"recover": 1.6, "cooldown": 10.0, "near": 0.0, "far": 40.0, "cause": "comet", "falls": "fire"},
	"mage_trail": {"gesture": "point", "shape": "circle", "at": "path", "radius": 1.8, "count": 6, "offset": 2.5, "step": 3.0,
			"windup": 1.2, "recover": 0.9, "cooldown": 6.0, "near": 0.0, "far": 18.0, "cause": "ember", "falls": "fire"},
	"mage_hail": {"gesture": "call", "shape": "circle", "at": "scatter", "radius": 2.0, "count": 8, "windup": 1.5,
			"recover": 1.3, "cooldown": 11.0, "near": 0.0, "far": 40.0, "cause": "hail", "falls": "frost"},
	"mage_burst": {"gesture": "burst", "shape": "circle", "at": "self", "radius": 3.6, "windup": 0.95, "recover": 1.1,
			"cooldown": 6.0, "near": 0.0, "far": 4.0, "cause": "arcane", "sight": true},
	"mage_flames": {"gesture": "point", "shape": "cone", "at": "self", "radius": 9.0, "angle": 30.0, "windup": 1.1,
			"recover": 1.2, "cooldown": 6.0, "near": 0.0, "far": 9.0, "cause": "ember", "sight": true},
	# --- Chevalier, suite ---------------------------------------------------
	"knight_thrust": {"gesture": "lunge", "shape": "line", "at": "self", "length": 7.0, "width": 1.8, "windup": 0.8,
			"recover": 1.0, "cooldown": 4.0, "near": 0.0, "far": 7.0, "cause": "cleave", "sight": true, "lunge": 2.0},
	"knight_backhand": {"gesture": "sweep", "shape": "cone", "at": "self", "radius": 5.0, "angle": 70.0, "turn": -65.0,
			"windup": 0.85, "recover": 1.1, "cooldown": 4.5, "near": 0.0, "far": 5.0, "cause": "cleave", "sight": true},
	"knight_leap": {"gesture": "leap", "shape": "circle", "at": "target", "radius": 3.6, "count": 1, "windup": 1.1,
			"recover": 1.6, "cooldown": 9.0, "near": 4.0, "far": 20.0, "effect": "leap", "cause": "charge"},
	"knight_ward": {"gesture": "stomp", "shape": "ring", "at": "self", "inner": 2.6, "radius": 7.0, "windup": 1.3,
			"recover": 1.6, "cooldown": 9.0, "near": 0.0, "far": 7.0, "cause": "whirl", "sight": true},
	"knight_cross": {"gesture": "cleave", "shape": "line", "at": "fan", "count": 4, "spread": 90.0, "turn": 45.0, "length": 10.0,
			"width": 2.0, "windup": 1.2, "recover": 1.4, "cooldown": 8.0, "near": 0.0, "far": 9.0, "cause": "cursed_blade", "sight": true},
	"knight_blades": {"gesture": "call", "shape": "circle", "at": "scatter", "radius": 1.9, "count": 7, "windup": 1.4,
			"recover": 1.2, "cooldown": 11.0, "near": 0.0, "far": 40.0, "cause": "cursed_blade", "falls": "spear"},
	"knight_vault": {"gesture": "sweep", "shape": "cone", "at": "self", "radius": 4.6, "angle": 70.0, "windup": 0.8,
			"recover": 0.3, "cooldown": 9.0, "near": 0.0, "far": 4.5, "effect": "retreat", "back": 7.0,
			"then": {"knight_javelin": 0.7, "knight_charge": 0.3}, "cause": "cleave", "sight": true},
	# --- Seigneur, suite ----------------------------------------------------
	"lord_thrust": {"shape": "line", "at": "self", "length": 7.0, "width": 1.7, "windup": 0.65, "recover": 1.0,
			"cooldown": 4.0, "near": 0.0, "far": 7.0, "cause": "lord_slash", "sight": true, "lunge": 2.5},
	"lord_spin": {"shape": "circle", "at": "self", "radius": 3.6, "windup": 0.75, "recover": 1.1, "cooldown": 5.0,
			"near": 0.0, "far": 3.8, "cause": "lord_slash", "sight": true},
	"lord_crown": {"shape": "ring", "at": "self", "inner": 2.8, "radius": 7.5, "windup": 1.2, "recover": 1.4,
			"cooldown": 9.0, "near": 0.0, "far": 7.0, "cause": "lord_finisher", "sight": true},
	"lord_flank": {"shape": "cone", "at": "self", "radius": 4.4, "angle": 70.0, "turn": 60.0, "windup": 0.7,
			"recover": 0.9, "cooldown": 4.0, "near": 0.0, "far": 4.5, "cause": "lord_slash", "sight": true,
			"then": {"lord_backflank": 0.7}},
	"lord_backflank": {"shape": "cone", "at": "self", "radius": 4.4, "angle": 70.0, "turn": -60.0, "windup": 0.6,
			"recover": 1.2, "cooldown": 4.0, "near": 0.0, "far": 4.5, "cause": "lord_slash", "sight": true},
	"lord_cross": {"shape": "line", "at": "fan", "count": 4, "spread": 90.0, "turn": 45.0, "length": 12.0, "width": 2.0,
			"windup": 1.0, "recover": 1.3, "cooldown": 8.0, "near": 0.0, "far": 11.0, "cause": "lord_charge", "sight": true},
	"lord_swords": {"shape": "circle", "at": "scatter", "radius": 1.9, "count": 7, "windup": 1.3, "recover": 1.1,
			"cooldown": 11.0, "near": 0.0, "far": 40.0, "cause": "lord_leap", "falls": "spear"},
	"lord_rift": {"shape": "circle", "at": "path", "radius": 1.7, "count": 5, "offset": 2.5, "step": 2.8, "windup": 1.0,
			"recover": 1.1, "cooldown": 6.0, "near": 0.0, "far": 14.0, "cause": "lord_finisher"},
	"lord_feint": {"shape": "cone", "at": "self", "radius": 3.8, "angle": 55.0, "windup": 0.6, "recover": 0.2,
			"cooldown": 9.0, "near": 0.0, "far": 4.0, "effect": "retreat", "back": 6.0,
			"then": {"lord_leap": 0.5, "lord_charge": 0.5}, "cause": "lord_slash", "sight": true},
	# --- Dragon de brume, suite ---------------------------------------------
	"dragon_claw": {"gesture": "bite", "shape": "cone", "at": "self", "radius": 7.5, "angle": 55.0, "turn": 40.0,
			"windup": 0.9, "recover": 1.4, "cooldown": 4.5, "near": 0.0, "far": 7.5, "cause": "dragon_bite", "sight": true},
	"dragon_backclaw": {"gesture": "tail", "shape": "cone", "at": "self", "radius": 7.5, "angle": 55.0, "turn": -40.0,
			"windup": 0.9, "recover": 1.4, "cooldown": 4.5, "near": 0.0, "far": 7.5, "cause": "dragon_tail", "sight": true},
	"dragon_wings": {"gesture": "rear", "shape": "ring", "at": "self", "inner": 5.0, "radius": 13.0, "windup": 1.5,
			"recover": 2.0, "cooldown": 10.0, "near": 0.0, "far": 12.0, "cause": "dragon_wings", "sight": true},
	"dragon_fork": {"gesture": "breath", "shape": "cone", "at": "fan", "count": 2, "spread": 70.0, "radius": 17.0,
			"angle": 20.0, "windup": 1.5, "recover": 2.2, "cooldown": 9.0, "near": 0.0, "far": 20.0, "cause": "frost_breath", "sight": true},
	"dragon_stomp": {"gesture": "rear", "shape": "circle", "at": "self", "radius": 4.8, "windup": 1.0, "recover": 1.3,
			"cooldown": 6.0, "near": 0.0, "far": 4.8, "cause": "dragon_tail", "sight": true},
	"dragon_rift": {"gesture": "bite", "shape": "circle", "at": "path", "radius": 2.0, "count": 5, "offset": 5.0, "step": 3.6,
			"windup": 1.3, "recover": 1.8, "cooldown": 8.0, "near": 3.0, "far": 21.0, "cause": "frost_shard", "falls": "frost"},
	"dragon_cage": {"gesture": "rear", "shape": "ring", "at": "target", "inner": 2.2, "radius": 6.5, "count": 1,
			"windup": 1.3, "recover": 1.6, "cooldown": 10.0, "near": 0.0, "far": 40.0, "cause": "frost_shard", "falls": "frost"},
	"dragon_hail": {"gesture": "rear", "shape": "circle", "at": "scatter", "radius": 2.4, "count": 8, "windup": 1.6,
			"recover": 1.8, "cooldown": 12.0, "near": 0.0, "far": 40.0, "cause": "frost_shard", "falls": "frost"},
	# --- Golem de magma (game/meteor.gd) --------------------------------------
	"magma_fist": {"gesture": "overhead", "shape": "circle", "at": "front", "offset": 3.0, "radius": 3.8, "windup": 1.05,
			"recover": 1.4, "cooldown": 4.0, "near": 0.0, "far": 7.0, "cause": "magma_fist", "sight": true},
	"magma_sweep": {"gesture": "sweep", "shape": "cone", "at": "self", "radius": 5.0, "angle": 80.0, "windup": 0.9,
			"recover": 1.2, "cooldown": 3.2, "near": 0.0, "far": 6.0, "cause": "magma_sweep", "sight": true,
			"then": {"magma_backhand": 0.4}},
	"magma_backhand": {"gesture": "backhand", "shape": "cone", "at": "self", "radius": 5.0, "angle": 75.0, "turn": 60.0,
			"windup": 0.8, "recover": 1.3, "cooldown": 4.0, "near": 0.0, "far": 5.5, "cause": "magma_sweep", "sight": true},
	"magma_stomp": {"gesture": "stomp", "shape": "circle", "at": "self", "radius": 4.0, "windup": 0.95,
			"recover": 1.1, "cooldown": 5.0, "near": 0.0, "far": 4.2, "cause": "magma_quake", "sight": true},
	"magma_shockwave": {"gesture": "overhead", "shape": "ring", "at": "self", "inner": 3.8, "radius": 9.5, "windup": 1.5,
			"recover": 1.8, "cooldown": 9.0, "near": 0.0, "far": 9.0, "cause": "magma_quake", "sight": true},
	"magma_charge": {"gesture": "rally", "shape": "line", "at": "self", "length": 18.0, "width": 3.2, "windup": 1.1,
			"recover": 1.9, "cooldown": 7.0, "near": 5.0, "far": 30.0, "effect": "dash", "cause": "magma_charge", "sight": true},
	"magma_leap": {"gesture": "leap", "shape": "circle", "at": "target", "radius": 4.4, "count": 1, "windup": 1.2,
			"recover": 1.6, "cooldown": 8.0, "near": 6.0, "far": 30.0, "effect": "leap", "cause": "magma_fist"},
	"magma_boulder": {"gesture": "hurl", "shape": "circle", "at": "target", "radius": 3.4, "count": 2, "windup": 1.2,
			"recover": 0.9, "cooldown": 6.0, "near": 7.0, "far": 60.0, "cause": "magma_rock", "falls": "rock"},
	"magma_eruption": {"gesture": "call", "shape": "circle", "at": "scatter", "radius": 2.2, "count": 8, "windup": 1.6,
			"recover": 1.4, "cooldown": 10.0, "near": 0.0, "far": 45.0, "cause": "magma_fire", "falls": "fire"},
	"magma_fissure": {"gesture": "overhead", "shape": "circle", "at": "path", "radius": 1.8, "count": 6, "offset": 3.0,
			"step": 3.0, "windup": 1.2, "recover": 1.4, "cooldown": 6.0, "near": 0.0, "far": 20.0, "cause": "magma_fire",
			"falls": "fire"},
	"magma_fan": {"gesture": "burst", "shape": "line", "at": "fan", "count": 5, "spread": 30.0, "length": 16.0,
			"width": 1.8, "windup": 1.3, "recover": 1.3, "cooldown": 9.0, "near": 0.0, "far": 16.0, "cause": "magma_fire", "sight": true},
	"magma_breath": {"gesture": "point", "shape": "cone", "at": "self", "radius": 11.0, "angle": 26.0, "windup": 1.2,
			"recover": 1.6, "cooldown": 7.0, "near": 0.0, "far": 11.0, "cause": "magma_fire", "sight": true},
	"magma_burst": {"gesture": "burst", "shape": "circle", "at": "self", "radius": 5.0, "windup": 1.0, "recover": 1.5,
			"cooldown": 8.0, "near": 0.0, "far": 4.0, "cling": 2.0, "cause": "magma_fire", "sight": true},
}

const MEMORY := 4            ## attaques récentes qu'il évite de reprendre
const STALE := 16             ## après tant d'attaques sans servir, ses chances ne montent plus
const WINDUP_JITTER := 0.2   ## l'annonce dure jusqu'à tant de plus : on ne la connaît pas par cœur
## Fatigue : après tant à tant d'attaques (boss_brain.gd) il s'essouffle, et s'arrête tant à
## tant de secondes, penché et haletant : le moment de frapper.
const TIRED_AFTER := [5, 8]
const TIRED_SECONDS := [2.4, 3.4]
const PANT_FROM := 1.5       ## après une attaque, un répit au moins aussi long se voit haleter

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
