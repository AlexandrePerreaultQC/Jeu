extends RefCounted
## Un bot suit des traces : celles de l'ennemi qu'il vient de perdre de vue, ou du sang
## frais quand il est en chasse. Usage borné : pas avant FOLLOW_AFTER, pas plus loin que
## la dernière trace, et seulement avec les chemins courts des bots.

const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")

const FOLLOW_AFTER := 120.0   ## avant, les bots restent prudents
const LOST_SECONDS := 15.0    ## temps passé à suivre un ennemi perdu
const REACH := 25.0           ## traces remarquées à cette distance
const FRESH := 20.0           ## usure au plus d'une trace suivie (sec : secondes)
const MIN_HP := 45.0          ## trop blessé, on ne piste plus
const ARRIVED := 2.5          ## assez près de la trace visée

var prey := 0                 ## numéro de l'ennemi perdu de vue, 0 : aucun
var _until := 0.0
var _since := 0.0             ## usure des traces déjà suivies : on ne revient pas en arrière


## L'ennemi est en vue.
func saw(sim: MatchSim, enemy: Fighter) -> void:
	if enemy.kind != "":
		return
	prey = enemy.id
	_until = sim.time + LOST_SECONDS
	_since = maxf(_since, sim.tracks.clock - FRESH)


func forget() -> void:
	prey = 0


## Vrai si le bot marche vers une trace.
func follow(sim: MatchSim, brain: RefCounted, nav: NavGrid, pos: Vector2, safe: float) -> bool:
	var f: Fighter = brain.f
	if sim.time < FOLLOW_AFTER or f.hp < MIN_HP:
		return false
	if prey != 0 and not sim.fighters[prey - 1].alive: # mort : ses pas ne mènent à rien
		forget()
	var since := maxf(_since, sim.tracks.clock - FRESH)
	var found: Dictionary = {}
	if prey != 0 and sim.time <= _until:
		found = sim.tracks.latest(f.pos, REACH, since, prey)
	if found.is_empty():
		var skip := sim.members(f.team).map(func(m: Fighter) -> int: return m.id) if sim.team_size > 1 \
				else [f.id]
		found = sim.tracks.latest(f.pos, REACH, since, 0, "blood", skip)
	if found.is_empty():
		return false
	var goal := Vector2(found.pos.x, found.pos.z)
	if pos.distance_to(goal) < ARRIVED:
		_since = float(found.born) + 0.01
		return false
	if goal.length() > safe or not brain.walk_trail(nav, pos, goal):
		_since = float(found.born) + 0.01
		return false
	return true
