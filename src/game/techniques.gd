extends RefCounted
## Techniques de corps à corps (docs/combat.md, « Techniques »). Entre combattants seulement :
## les bêtes, les habitants et les mini-boss gardent leurs réglages.
## Régler une technique = changer son entrée ; les bonus ne s'additionnent ni entre eux ni
## avec la charge, le plus fort compte (la tête s'y ajoute comme avant).

const Fighter := preload("res://src/game/fighter.gd")
const Rules := preload("res://src/game/rules.gd")

## damage : facteur des dégâts (une arme peut avoir le sien : « techniques » dans Rules.WEAPONS) ;
## label : texte à l'écran (celui qui frappe et la victime).
const TECHNIQUES := {
	# Après une parade : le coup suivant, dans les « window » secondes.
	"riposte": {"label": "Riposte !", "damage": 1.4, "window": 1.6},
	# Le corps de la victime est tourné à plus de « angle » degrés de l'attaquant.
	"back": {"label": "Dans le dos !", "damage": 1.3, "angle": 120.0},
	# Le coup qui suit « hits » coups passés sur la même victime, à « window » secondes près.
	# Un coup gardé rompt la série.
	"combo": {"label": "Enchaînement !", "damage": 1.35, "hits": 2, "window": 2.0},
	# Coup lancé en pleine course : plus fort, et « cost » fois plus essoufflant.
	"rush": {"label": "Coup d'élan !", "damage": 1.2, "cost": 1.25},
}
## Un coup de mêlée qui passe fait tomber l'arc bandé (la flèche reste au carquois).
const BREAKS_DRAW := true


static func _among_fighters(a: Fighter, b: Fighter) -> bool:
	return a.kind == "" and b.kind == ""


## Ce coup partirait-il en pleine course ?
static func rushing(f: Fighter) -> bool:
	return f.kind == "" and f.running and f.mount == null


static func cost(weapon_cost: float, rush: bool) -> float:
	return weapon_cost * (float(TECHNIQUES.rush.cost) if rush else 1.0)


## La technique la plus forte pour ce coup de mêlée de « f » sur « target » ; "" sinon.
## La riposte est consommée par le coup, qu'il passe ou non. weapon : l'arme du coup.
static func judge(time: float, f: Fighter, target: Fighter, weapon := "") -> String:
	if not _among_fighters(f, target):
		return ""
	var found: Array[String] = []
	if time <= f.riposte_until:
		found.append("riposte")
		f.riposte_until = -1.0
	if _behind(f, target):
		found.append("back")
	if f.chain_id == target.id and f.chain >= int(TECHNIQUES.combo.hits) and time <= f.chain_until:
		found.append("combo")
	if f.swing_rush:
		found.append("rush")
	var best := ""
	for key in found:
		if factor(key, weapon) > factor(best, weapon):
			best = key
	return best


static func factor(key: String, weapon := "") -> float:
	if key == "":
		return 1.0
	return float(Rules.cause(weapon).get("techniques", {}).get(key, TECHNIQUES[key].damage))


static func _behind(f: Fighter, target: Fighter) -> bool:
	var look := Vector2(0, -1).rotated(-target.heading) # le corps, pas la caméra
	var from := Vector2(f.pos.x - target.pos.x, f.pos.z - target.pos.z)
	return from.length_squared() > 0.0025 \
			and absf(look.angle_to(from)) > deg_to_rad(TECHNIQUES.back.angle)


## Suite d'un coup de mêlée reçu : la série avance s'il passe, se rompt s'il est gardé ou
## s'il était le coup d'enchaînement.
static func landed(time: float, f: Fighter, target: Fighter, key: String, blocked: bool) -> void:
	if not _among_fighters(f, target):
		return
	if blocked or key == "combo":
		f.chain = 0
		return
	if f.chain_id != target.id or time > f.chain_until:
		f.chain = 0
	f.chain_id = target.id
	f.chain += 1
	f.chain_until = time + float(TECHNIQUES.combo.window)


static func parried(time: float, defender: Fighter) -> void:
	if defender.kind == "":
		defender.riposte_until = time + float(TECHNIQUES.riposte.window)
