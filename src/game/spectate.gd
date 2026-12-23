extends RefCounted
## Qui un joueur mort a le droit de regarder, et qui il regarde. C'est le serveur qui
## décide : un joueur vivant n'obtient jamais la vue d'un autre. Aucun nœud.
##
## Tant qu'un coéquipier est debout, on le suit sans rien demander et l'on ne peut suivre
## que les coéquipiers. Équipe éliminée : il faut demander (join), puis on suit celui qui
## nous a abattu, à défaut le survivant le plus proche.

const Fighter := preload("res://src/game/fighter.gd")

var _joined := {}  ## numéro du spectateur -> il a demandé à regarder la partie
var _target := {}  ## numéro du spectateur -> numéro du combattant suivi


func clear() -> void:
	_joined.clear()
	_target.clear()


## Le joueur quitte la partie.
func forget(id: int) -> void:
	_joined.erase(id)
	_target.erase(id)


## Combattants suivis en ce moment (numéro -> true) : le monde doit vivre autour d'eux.
func targets() -> Dictionary:
	var out := {}
	for id: int in _target.values():
		out[id] = true
	return out


## Demande d'un joueur : 0 regarder la partie, 1 suivant, -1 précédent. Refusée aux vivants.
func request(sim: RefCounted, viewer: Fighter, step: int) -> void:
	if viewer.alive or step < -1 or step > 1:
		return
	if step == 0:
		if _mates(sim, viewer).is_empty(): # sinon il suit déjà son allié
			_joined[viewer.id] = true
		return
	var current := watched(sim, viewer)
	if current == null:
		return
	var ids := _allowed(sim, viewer).map(func(f: Fighter) -> int: return f.id)
	_target[viewer.id] = ids[posmod(ids.find(current.id) + step, ids.size())]


## Le combattant que ce joueur regarde, ou null (vivant, ou rien demandé). Si le suivi
## tombe, on passe à son tueur, sinon au plus proche.
func watched(sim: RefCounted, viewer: Fighter) -> Fighter:
	if viewer.alive:
		forget(viewer.id)
		return null
	var last: Fighter = sim.fighters[_target[viewer.id] - 1] if _target.has(viewer.id) else null
	if last != null and last.alive and (Fighter.allied(viewer, last)
			or (_joined.has(viewer.id) and _mates(sim, viewer).is_empty())):
		return last
	var allowed := _allowed(sim, viewer)
	if allowed.is_empty():
		_target.erase(viewer.id)
		return null
	var from := last if last != null else viewer
	var next: Fighter = null
	for f: Fighter in allowed:
		if f.id == from.killed_by:
			next = f
			break
	if next == null:
		var best := INF
		for f: Fighter in allowed:
			var gap := f.pos.distance_squared_to(from.pos)
			if gap < best:
				best = gap
				next = f
	_target[viewer.id] = next.id
	return next


## Ceux qu'on peut suivre, par numéro croissant.
func _allowed(sim: RefCounted, viewer: Fighter) -> Array:
	var mates := _mates(sim, viewer)
	if not mates.is_empty():
		return mates
	if not _joined.has(viewer.id):
		return []
	return sim.fighters.filter(func(f: Fighter) -> bool: return f.alive)


static func _mates(sim: RefCounted, viewer: Fighter) -> Array:
	return sim.members(viewer.team).filter(func(f: Fighter) -> bool:
		return f.alive and f != viewer)
