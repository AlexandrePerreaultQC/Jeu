extends RefCounted
## Les repères posés par les joueurs, un par joueur, pour son équipe seule. Aucun nœud.
## La place est celle que le joueur a visée, bornée : rien n'est tiré des autres êtres.
##
## Interface : clear, place, of_team, latest.

const Rules := preload("res://src/game/ping_rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const IslandData := preload("res://src/world/island_data.gd")

var _marks := {} ## numéro -> {by, team, pos, at}


func clear() -> void:
	_marks.clear()


## Pose le repère d'un joueur ; faux s'il est refusé (solo, mort, trop loin, trop tôt).
func place(sim: RefCounted, f: Fighter, pos: Vector3) -> bool:
	if sim.team_size <= 1 or not f.alive or not f.human or not pos.is_finite() \
			or maxf(absf(pos.x), absf(pos.z)) >= IslandData.HALF \
			or Vector2(pos.x - f.pos.x, pos.z - f.pos.z).length() > Rules.RANGE + Rules.SLACK \
			or (_marks.has(f.id) and sim.time - _marks[f.id].at < Rules.COOLDOWN):
		return false
	var floor_y: float = sim.data.height_at(pos.x, pos.z)
	pos.y = clampf(pos.y, floor_y, maxf(floor_y, 0.0) + Rules.HEIGHT)
	_marks[f.id] = {"by": f.id, "team": f.team, "pos": pos, "at": sim.time}
	return true


## Les repères encore visibles d'une équipe.
func of_team(sim: RefCounted, team: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for mark: Dictionary in _marks.values():
		if mark.team == team and sim.time - mark.at < Rules.SECONDS:
			out.append({"by": mark.by, "pos": mark.pos, "at": mark.at})
	return out


## Le plus récent d'une équipe, ou {}.
func latest(sim: RefCounted, team: int) -> Dictionary:
	var found := {}
	for mark: Dictionary in of_team(sim, team):
		if found.is_empty() or mark.at > found.at:
			found = mark
	return found
