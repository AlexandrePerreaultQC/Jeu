extends RefCounted
## Les attitudes d'un dragon, et l'ordre où ses gestes les enchaînent : il se ramasse, frappe, puis son élan
## l'emporte. Que des données et leur lecture ; dragon_motion.gd va de l'une à l'autre avec le poids d'un
## corps de quinze mètres, dragon_view.gd les applique.

## Une attitude ; ce qu'elle ne dit pas vient de « stand », ou de « fly » en vol. Angles en radians, + vers le
## haut, vers la gauche ; mètres à la taille 1.
##   neck, head    où pointent les trois tronçons du cou puis la tête, par rapport à l'horizon
##   look, tilt    il regarde de côté ; il penche la tête ; jaw : gueule ouverte
##   pitch, roll   corps cabré (autour des hanches), penché ; twist : tourné ; rise : hanches levées (m) ;
##                 ahead : corps en avant (m) ; swell : flancs gonflés (part)
##   tail, curl    pente de la racine de la queue ; de combien chaque tronçon se relève sur le précédent ; sway :
##                 part de son balancement
##   open          1 : les ailes quittent le sol. Alors lift, sweep, feather : levées, avancées, bord d'attaque
##                 levé ; elbow : coude plié ; hand : main relevée. shut : doigts refermés (part)
##   flap          il vole : part des battements d'ailes
##   legs          1 : les pattes quittent le sol. Alors thigh, knee, foot : cuisse, genou, cheville
const POSES := {
	"stand": {"neck": [0.42, 0.80, 0.42], "head": -0.02, "look": 0.0, "tilt": 0.0, "jaw": 0.05,
			"pitch": 0.0, "roll": 0.0, "twist": 0.0, "rise": -0.10, "ahead": 0.0, "swell": 0.0,
			"tail": -0.24, "curl": 0.10, "sway": 1.0,
			"open": 0.0, "lift": -0.1, "sweep": 0.0, "feather": 0.0, "elbow": 0.6, "hand": 0.0, "shut": 1.0, "flap": 0.0,
			"legs": 0.0, "thigh": 0.0, "knee": 0.0, "foot": 0.0},
	"fly": {"neck": [0.10, 0.08, 0.0], "head": -0.08, "pitch": 0.03, "rise": 0.0, "tail": -0.04, "curl": 0.015, "sway": 0.6,
			"open": 1.0, "lift": 0.10, "elbow": 0.10, "shut": 0.0, "flap": 1.0,
			"legs": 1.0, "thigh": -0.95, "knee": -0.35, "foot": -0.8},
	# Il freine avant de se poser : cabré, les ailes en coupe, les pattes tendues vers le sol.
	"flare": {"neck": [0.35, 0.30, 0.0], "head": -0.40, "pitch": 0.62, "rise": 0.0, "tail": -0.25, "curl": 0.05,
			"open": 1.0, "lift": 0.30, "sweep": 0.18, "feather": 0.40, "elbow": 0.12, "shut": 0.0, "flap": 1.0,
			"legs": 1.0, "thigh": -0.10, "knee": -0.30, "foot": 0.30},
	# Il plonge, ailes serrées contre lui, tout le corps dans sa chute ; et monte de même à la verticale, en battant.
	"dive": {"neck": [-0.72, -0.88, -0.99], "head": -0.85, "jaw": 0.25, "pitch": -0.62, "tail": 0.27, "curl": 0.17, "sway": 0.3,
			"open": 1.0, "lift": 0.30, "sweep": -0.80, "elbow": 0.45, "shut": 0.62, "flap": 0.3,
			"legs": 1.0, "thigh": -0.95, "knee": -0.35, "foot": -0.8},
	"soar": {"neck": [0.66, 0.80, 0.90], "head": 0.80, "pitch": 0.50, "tail": -0.22, "curl": -0.13, "sway": 0.3,
			"open": 1.0, "lift": 0.05, "sweep": -0.10, "elbow": 0.25, "shut": 0.15, "flap": 0.9,
			"legs": 1.0, "thigh": -0.95, "knee": -0.35, "foot": -0.8},
	# Avant de s'envoler, il se ramasse, les ailes déjà hautes.
	"crouch": {"neck": [0.15, 0.45, 0.35], "head": 0.10, "pitch": 0.10, "rise": -0.62, "tail": -0.10, "curl": 0.10,
			"open": 1.0, "lift": 0.85, "sweep": -0.15, "elbow": 0.35, "hand": 0.10, "shut": 0.1},
	# Souffle : le cou se dresse, les flancs se gonflent ; puis tout part vers l'avant, au ras du sol.
	"inhale": {"neck": [0.95, 1.25, 0.70], "head": 0.10, "jaw": 0.30, "pitch": 0.13, "rise": -0.22, "ahead": -0.30, "swell": 1.0, "tail": -0.32},
	"exhale": {"neck": [0.30, 0.16, 0.0], "head": -0.10, "jaw": 0.95, "pitch": -0.07, "rise": -0.18, "ahead": 0.35, "swell": -0.4, "tail": -0.12},
	# Morsure : le cou replié en S, puis détendu d'un coup ; il arrache sa prise.
	"coil": {"neck": [1.15, 1.30, 0.10], "head": -0.32, "jaw": 0.75, "pitch": 0.10, "rise": -0.28, "ahead": -0.40, "tail": -0.34},
	"snap": {"neck": [-0.10, -0.32, -0.40], "head": -0.28, "jaw": 0.0, "pitch": -0.12, "rise": -0.18, "ahead": 0.70, "tail": -0.08},
	"tear": {"neck": [0.30, 0.45, 0.10], "head": -0.45, "jaw": 0.0, "pitch": 0.03, "rise": -0.16, "ahead": 0.15},
	# Coup de queue : il s'arme à contresens, puis tout le corps pivote sur ses pattes, ailes à demi ouvertes.
	"wind": {"neck": [0.35, 0.55, 0.30], "head": -0.05, "pitch": 0.02, "rise": -0.28, "tail": -0.16, "curl": 0.05, "sway": 0.0},
	"lash": {"neck": [0.45, 0.60, 0.20], "head": -0.05, "jaw": 0.45, "pitch": 0.16, "rise": -0.34, "tail": -0.20, "curl": 0.02, "sway": 0.0,
			"open": 1.0, "lift": 0.05, "sweep": -0.30, "elbow": 0.55, "hand": 0.15, "shut": 0.55},
	# Cabré sur ses pattes, les ailes grandes ouvertes, puis tout son poids sur les poignets.
	"rear": {"neck": [1.05, 1.30, 0.45], "head": -0.25, "jaw": 0.80, "pitch": 0.62, "rise": -0.30, "ahead": -0.25, "swell": 0.6,
			"tail": -0.45, "curl": 0.12, "open": 1.0, "lift": 0.62, "sweep": -0.10, "elbow": 0.15, "hand": 0.12, "shut": 0.0},
	"crash": {"neck": [0.10, 0.05, -0.20], "head": -0.30, "jaw": 0.55, "pitch": -0.16, "rise": -0.42, "ahead": 0.25, "tail": -0.05, "curl": 0.12},
	# Rafale : cabré de même, mais les ailes s'abattent vers l'avant sans toucher le sol.
	"gust": {"neck": [0.75, 0.95, 0.35], "head": -0.15, "jaw": 0.70, "pitch": 0.38, "rise": -0.36, "ahead": 0.10, "tail": -0.35, "curl": 0.10,
			"open": 1.0, "lift": -0.42, "sweep": 0.55, "feather": -0.25, "elbow": 0.10, "hand": -0.15, "shut": 0.0},
	# S'ébrouer : ramassé sur ses pattes, puis le dos qui tremble et jette ce qu'il porte.
	"hunch": {"neck": [0.10, 0.10, -0.25], "head": -0.45, "jaw": 0.20, "pitch": -0.05, "rise": -0.42, "tail": -0.12, "curl": 0.02},
	"shrug": {"neck": [0.45, 0.65, 0.20], "head": -0.10, "jaw": 0.60, "pitch": 0.06, "rise": -0.02, "tail": -0.18, "curl": 0.10},
	# Rugir : la tête ramenée contre la poitrine, puis tout le cou dressé, les ailes ouvertes.
	"draw": {"neck": [1.05, 1.15, -0.10], "head": -1.10, "jaw": 0.05, "pitch": 0.08, "rise": -0.38, "ahead": -0.25, "swell": 1.0, "tail": -0.20},
	"bellow": {"neck": [0.85, 1.05, 0.75], "head": 0.42, "jaw": 1.05, "pitch": 0.24, "rise": -0.12, "ahead": 0.10, "swell": -0.3, "tail": -0.38, "curl": 0.16,
			"open": 1.0, "lift": 0.42, "sweep": -0.05, "elbow": 0.22, "hand": 0.15, "shut": 0.05},
	# Du ciel, il crache vers le sol.
	"scan": {"neck": [0.15, 0.05, -0.35], "head": -0.75, "jaw": 0.30, "swell": 0.8},
	"spew": {"neck": [-0.15, -0.35, -0.65], "head": -1.00, "jaw": 0.95, "swell": -0.3},
	# Essoufflé : la tête basse, la gueule ouverte, les flancs qui battent.
	"pant": {"neck": [0.02, -0.10, -0.30], "head": -0.35, "jaw": 0.45, "pitch": -0.05, "rise": -0.40, "tail": -0.12, "curl": 0.02, "sway": 0.3},
	# Mourir : un dernier sursaut, puis les ailes lâchent, et il s'affaisse sur le flanc.
	"agony": {"neck": [1.00, 1.35, 1.05], "head": 0.55, "jaw": 1.00, "pitch": 0.26, "rise": -0.35, "roll": -0.08, "swell": 0.8, "tail": -0.40, "sway": 0.0,
			"open": 0.6, "lift": 0.30, "elbow": 0.50, "hand": 0.10, "shut": 0.4},
	"dead": {"neck": [-1.2, -1.2, -1.2], "head": -1.0, "jaw": 0.40, "tilt": 0.45, "pitch": -0.03, "roll": 0.40, "rise": -1.22, "tail": -1.2, "curl": 0.0, "sway": 0.0,
			"open": 1.0, "lift": -1.1, "sweep": -0.25, "elbow": 0.20, "hand": -0.4, "shut": 0.45}, # les ailes tombent jusqu'au sol (dragon_limbs.laid)
	"plunge": {"neck": [0.55, 0.70, 0.75], "head": 0.60, "jaw": 0.80, "pitch": -0.45, "roll": 0.35, "tail": 0.45, "curl": 0.06, "sway": 0.0,
			"open": 1.0, "lift": 0.95, "sweep": -0.25, "elbow": 0.20, "hand": 0.45, "shut": 0.25, "flap": 0.0,
			"legs": 1.0, "thigh": 0.35, "knee": -0.55, "foot": -0.30},
}
## Geste d'une attaque : « wind » pendant l'annonce, « strike » qui part « swing » secondes avant l'impact, puis
## « after » dès « late » secondes après lui, jusqu'à « hold ». first : attitude des premiers instants (part de
## l'annonce « first_part »). quick : vivacité de l'élan et de la frappe (rad/s, spring.gd).
##   aimed     il vise ses zones, l'une après l'autre ; sweep : le souffle balaie en plus son cône (part)
##   mist      la gueule crache sa brume de la frappe à la fin ; lands : ses poignets s'abattent à l'impact ;
##   blows     … ou ses ailes chassent la poussière ; spins : il fait un tour sur lui-même
##   shudder   il tremble d'un flanc sur l'autre [rad, par seconde], de la fin de l'élan à la fin
##   worry     il secoue la tête de gauche à droite après l'impact [rad, par seconde]
const GESTURES := {
	"breath": {"wind": "inhale", "strike": "exhale", "swing": 0.24, "hold": 1.3, "quick": [4.5, 15.0], "aimed": true, "mist": true, "sweep": 0.55, "shudder": [0.012, 13.0]},
	"bite": {"wind": "coil", "strike": "snap", "swing": 0.17, "after": "tear", "late": 0.16, "hold": 0.75, "quick": [6.0, 24.0], "aimed": true, "worry": [0.30, 3.2]},
	"tail": {"wind": "wind", "strike": "lash", "swing": 0.55, "hold": 0.75, "quick": [6.0, 11.0], "spins": true},
	"rear": {"first": "hunch", "first_part": 0.24, "wind": "rear", "strike": "crash", "swing": 0.22, "hold": 0.6, "quick": [5.5, 19.0], "lands": true},
	"gust": {"first": "hunch", "first_part": 0.24, "wind": "rear", "strike": "gust", "swing": 0.20, "hold": 0.45, "quick": [5.5, 17.0], "blows": true},
	"shake": {"wind": "hunch", "strike": "shrug", "swing": 0.2, "hold": 0.8, "quick": [6.0, 10.0], "shudder": [0.20, 2.7]},
	"roar": {"wind": "draw", "strike": "bellow", "swing": 0.32, "hold": 1.4, "quick": [4.0, 9.0], "shudder": [0.018, 9.0]},
	"spew": {"wind": "scan", "strike": "spew", "swing": 0.2, "hold": 0.6, "quick": [6.0, 14.0], "mist": true},
}
## Ces attaques ont leur geste à elles, à l'écran seulement, plutôt que celui de boss_catalog.gd.
const OWN := {"dragon_wings": "gust", "dragon_waves": "gust", "dragon_rain": "spew"}
const CALM := 4.5            ## vivacité, hors d'un geste
const SETTLE := 8.0          ## … et après une frappe
const SHUDDER_FROM := 0.55   ## il commence à trembler à cette part de l'annonce
const SPIT := 0.06           ## s : sa brume sort juste avant l'impact


## Le geste de cette attaque, « » sans.
static func of(move: String, given: String) -> String:
	return OWN.get(move, given)


## Durée du geste après l'impact.
static func follow(gesture: String) -> float:
	return GESTURES[gesture].hold


## Au temps « t » (secondes depuis l'annonce) : [attitude, vivacité].
static func at(gesture: String, t: float, windup: float) -> Array:
	var g: Dictionary = GESTURES[gesture]
	if t < windup * float(g.get("first_part", 0.0)):
		return [g.first, g.quick[0]]
	if t < windup - float(g.swing):
		return [g.wind, g.quick[0]]
	if t >= windup + float(g.get("late", INF)):
		return [g.after, SETTLE]
	return [g.strike, g.quick[1]]


## Vrai pendant que ce geste crache sa brume.
static func spits(gesture: String, t: float, windup: float) -> bool:
	return GESTURES[gesture].get("mist", false) and t >= windup - SPIT


## Tremblement et secousses de la tête à cet instant (rad).
static func shiver(gesture: String, t: float, windup: float) -> Vector2:
	var g: Dictionary = GESTURES[gesture]
	var out := Vector2.ZERO
	if g.has("shudder") and t > windup * SHUDDER_FROM:
		out.x = float(g.shudder[0]) * sin(t * TAU * float(g.shudder[1])) * clampf((windup + float(g.hold) - t) * 4.0, 0.0, 1.0)
	if g.has("worry") and t > windup:
		var since := (t - windup) / float(g.hold)
		out.y = float(g.worry[0]) * sin((t - windup) * TAU * float(g.worry[1])) * (1.0 - since)
	return out


## L'attitude nommée, entière. air : en vol.
static func pose(name: String, air: bool) -> Dictionary:
	var base: Dictionary = POSES.stand.merged(POSES.fly, true) if air else POSES.stand
	return base.merged(POSES[name], true)
