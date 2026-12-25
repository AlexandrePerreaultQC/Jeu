extends RefCounted
## Résurrection d'un allié à l'église contre des jetons d'âmes (réglages : revive_rules.gd).
## Le serveur seul la conduit ; seulement dans les modes en équipes. Aucun nœud.

const Rules := preload("res://src/game/rules.gd")
const ReviveRules := preload("res://src/game/revive_rules.gd")
const Fighter := preload("res://src/game/fighter.gd")

var active := {} ## numéro de l'officiant -> {left, church, from: Vector3, target, bell}


func clear() -> void:
	active.clear()


## Les jetons de l'équipe : ceux de ses membres debout.
func souls(sim: RefCounted, f: Fighter) -> int:
	var total := 0
	for mate: Fighter in sim.members(f.team):
		if mate.alive:
			total += mate.souls
	return total


## Les églises ferment quand la brume finale commence (à l'ouverture du château).
func closed(sim: RefCounted) -> bool:
	return sim.gate_time >= 0.0


## Indice de l'église dont on occupe le parvis, -1 sinon.
func church_at(sim: RefCounted, pos: Vector3) -> int:
	var churches: Array = sim.data.churches
	for k in churches.size():
		var church: Dictionary = churches[k]
		if Vector2(pos.x, pos.z).distance_to(church.altar) <= ReviveRules.REACH \
				and absf(pos.y - float(church.y)) < 2.5:
			return k
	return -1


## L'allié tombé qu'on ferait revenir : un joueur d'abord. null s'il n'en manque aucun.
func fallen(sim: RefCounted, f: Fighter) -> Fighter:
	var found: Fighter = null
	for mate: Fighter in sim.members(f.team):
		if mate == f or mate.alive:
			continue
		if mate.human:
			return mate
		if found == null:
			found = mate
	return found


## « » : pas devant une église (ou en solo) ; « ready », « closed », « nobody » ou « souls ».
func state(sim: RefCounted, f: Fighter) -> String:
	if sim.team_size <= 1 or not f.alive or f.mount != null or church_at(sim, f.pos) < 0:
		return ""
	if closed(sim):
		return "closed"
	if fallen(sim, f) == null:
		return "nobody"
	return "ready" if souls(sim, f) >= ReviveRules.SOULS else "souls"


func start(sim: RefCounted, f: Fighter) -> bool:
	if active.has(f.id) or state(sim, f) != "ready":
		return false
	# Un seul rituel à la fois par équipe.
	for id: int in active:
		if sim.fighters[id - 1].team == f.team:
			return false
	sim.interrupt(f)
	f.draw = -1.0
	var church := church_at(sim, f.pos)
	active[f.id] = {"left": ReviveRules.SECONDS, "church": church, "from": f.pos,
			"target": fallen(sim, f).id, "bell": 0.0}
	sim.events.append({"t": "ritual_begin", "id": f.id})
	return true


## Le rituel s'arrête ; les jetons restent. « why » : « hit », « moved » ou « closed ».
func stop(sim: RefCounted, f: Fighter, why: String) -> void:
	if active.erase(f.id):
		sim.events.append({"t": "ritual_broken", "id": f.id, "why": why})


func step(sim: RefCounted) -> void:
	for id: int in active.keys():
		var f: Fighter = sim.fighters[id - 1]
		var rite: Dictionary = active[id]
		var target: Fighter = sim.fighters[rite.target - 1]
		if not f.alive or target.alive:
			active.erase(id)
			continue
		if closed(sim):
			stop(sim, f, "closed")
			continue
		if Vector2(f.pos.x - rite.from.x, f.pos.z - rite.from.z).length() > ReviveRules.MOVE_LIMIT \
				or f.swing != "" or f.draw >= 0.0 or f.roll_left > 0.0 or f.guard or f.heal_left > 0.0 \
				or f.mount != null:
			stop(sim, f, "moved")
			continue
		rite.bell -= Rules.TICK
		if rite.bell <= 0.0:
			rite.bell = ReviveRules.BELL_EVERY
			var altar: Vector2 = sim.data.churches[rite.church].altar
			sim.events.append({"t": "bell", "pos": Vector3(altar.x, f.pos.y, altar.y)})
		rite.left -= Rules.TICK
		if rite.left <= 0.001:
			active.erase(id)
			_spend(sim, f)
			sim.revive(target, f, rite.church)


func _spend(sim: RefCounted, f: Fighter) -> void:
	var owed := ReviveRules.SOULS
	var payers: Array = [f]
	payers.append_array(sim.members(f.team))
	for mate: Fighter in payers:
		if mate.alive:
			var taken := mini(owed, mate.souls)
			mate.souls -= taken
			owed -= taken


## Secondes restantes du rituel de ce combattant, -1 sinon.
func left(id: int) -> float:
	return active[id].left if active.has(id) else -1.0


## Les rituels en cours assez près de ce point, pour la colonne de lumière : {pos, left}.
func marks(sim: RefCounted, eye: Vector3) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for id: int in active:
		var f: Fighter = sim.fighters[id - 1]
		if Vector2(f.pos.x - eye.x, f.pos.z - eye.z).length() <= ReviveRules.SEEN:
			out.append({"pos": f.pos, "left": active[id].left})
	return out
