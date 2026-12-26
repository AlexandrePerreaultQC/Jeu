extends RefCounted
## La couronne : le gagnant d'une partie commence la suivante couronné. Aucun nœud, aucun
## avantage au combat. Tout se règle ici (docs/traces.md).
##
## Interface : reset, give (un serveur en ligne fournit les porteurs), inherit (d'après le
## souvenir de la partie précédente), has, fallen, marks ; load_memory et save_memory.

const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")

const MARK_RANGE := 350.0     ## les autres voient un porteur aussi loin sur la boussole et la carte
const MARK_ROUND := 10.0      ## précision de ce repère, en mètres
const MARK_EXACT := 60.0      ## plus près, position exacte : arrondie, la boussole se tromperait
const PATH := "user://couronne.txt" ## hors ligne : « player » ou « bot », rien d'autre
const PLAYER := "player"      ## le joueur a gagné la dernière partie
const BOT := "bot"            ## un bot l'a gagnée
const MY_CROWN := "Vous portez la couronne : tous vous voient"

var bearers: Array[int] = []  ## numéros des porteurs encore en vie


func reset() -> void:
	bearers.clear()


func has(id: int) -> bool:
	return id in bearers


## Couronne ces combattants (numéros inconnus ignorés).
func give(sim: RefCounted, ids: Array) -> void:
	bearers.clear()
	for id: int in ids:
		if id >= 1 and id <= sim.fighters.size() and not id in bearers:
			bearers.append(id)


## D'après le souvenir : le ou les humains de l'équipe du joueur, ou un seul bot d'une
## équipe tirée du numéro de partie (sans toucher au hasard de la partie). Les alliés
## du gagnant ne sont pas couronnés d'office.
func inherit(sim: RefCounted, memory: String, match_seed: int) -> void:
	var teams := {}
	for f: Fighter in sim.fighters:
		teams[f.team] = bool(teams.get(f.team, false)) or f.human
	var wanted: Array = teams.keys().filter(func(t: int) -> bool: return teams[t] == (memory == PLAYER))
	if (memory != PLAYER and memory != BOT) or wanted.is_empty():
		return
	var pick := RandomNumberGenerator.new()
	pick.seed = hash([match_seed, "couronne"])
	var team: int = wanted[0] if memory == PLAYER else wanted[pick.randi_range(0, wanted.size() - 1)]
	var winners: Array = sim.members(team)
	if memory == PLAYER:
		winners = winners.filter(func(f: Fighter) -> bool: return f.human)
	else:
		winners = winners.slice(0, 1)
	give(sim, winners.map(func(f: Fighter) -> int: return f.id))


## Un combattant est mort : sa couronne passe à celui qui l'a éliminé, s'il est un
## combattant vivant et sans couronne ; sinon elle disparaît.
func fallen(sim: RefCounted, dead: Fighter, by: int) -> void:
	if not has(dead.id):
		return
	bearers.erase(dead.id)
	var heir := 0
	if by >= 1 and by <= sim.fighters.size() and by != dead.id and sim.fighters[by - 1].alive \
			and not has(by):
		heir = by
		bearers.append(heir)
	sim.events.append({"t": "crown", "id": heir, "from": dead.id})


## Les porteurs adverses à portée de repère : [{id, pos}], position arrondie de loin.
func marks(sim: RefCounted, viewer: int, eye: Vector3) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for id in bearers:
		var f: Fighter = sim.fighters[id - 1]
		var gap := Vector2(f.pos.x - eye.x, f.pos.z - eye.z).length()
		if f.alive and f.team != sim.fighters[viewer - 1].team and gap <= MARK_RANGE:
			out.append({"id": id, "pos": f.pos if gap <= MARK_EXACT else f.pos.snappedf(MARK_ROUND)})
	return out


## Fichier absent, abîmé ou illisible : personne n'est couronné.
static func load_memory(path := PATH) -> String:
	if not FileAccess.file_exists(path):
		return ""
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return ""
	var bytes := file.get_buffer(mini(file.get_length(), 16))
	for memory: String in [PLAYER, BOT]:
		if bytes == memory.to_utf8_buffer():
			return memory
	return ""


static func save_memory(memory: String, path := PATH) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file != null:
		file.store_buffer(memory.to_utf8_buffer())
