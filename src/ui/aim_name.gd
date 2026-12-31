extends RefCounted
## Le nom du combattant sous le réticule. Jamais celui d'un combattant caché (buisson, hautes herbes, cultures) ni trop
## loin : le nom ne doit rien apprendre de plus que ce qu'on voit déjà.

const Rules := preload("res://src/game/rules.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const SimGround := preload("res://src/game/sim_ground.gd")

const REACH := 45.0         ## m
const LINGER := 0.25        ## s : reste affiché un peu, le réticule glisse souvent à côté

var _shown := 0
var _left := 0.0


## Le numéro à nommer maintenant, 0 pour personne. aimed : celui sous le réticule (player.gd) ; eye : la caméra.
func follow(delta: float, aimed: int, client: MatchClient, ground: SimGround, eye: Vector3) -> int:
	_left -= delta
	if aimed != 0 and may_name(aimed, client, ground, eye):
		_shown = aimed
		_left = LINGER
	elif _left <= 0.0 or not may_name(_shown, client, ground, eye):
		_shown = 0
	return _shown


static func may_name(id: int, client: MatchClient, ground: SimGround, eye: Vector3) -> bool:
	if not client.fighters.has(id):
		return false
	if client.is_ally(id):
		return true
	var info: Dictionary = client.fighters[id]
	var low: bool = info.get("crouch", false)
	var still: bool = low or float(info.get("speed", 0.0)) <= Rules.HIDE_SPEED
	return ground != null and not (still and ground.in_cover(info.pos, low)) \
			and not ground.crops_between(eye, info.pos + Vector3.UP * Rules.SHOT_HEIGHT)
