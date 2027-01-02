extends "res://tests/team_test.gd"
## Butin : les objets ne se couvrent pas, les flèches se prennent en passant, on prend ce qu'on vise.
## godot --headless --path . -s tests/loot_test.gd -- --seed=1


func _tests() -> void:
	var server: MatchServer = MatchServer.new()
	server.start(_data, 1, 1, "solo")
	var sim: MatchSim = server.sim
	var f: RefCounted = sim.fighters[0]
	var at := Vector3(IslandData.CASTLE_HALF + 120.0, 0.0, 0.0)
	at.y = sim.ground.ground_y(at.x, at.z)
	for item: Dictionary in sim.loot_near(at, 6.0):
		sim.remove_loot(item.id)
	var ids: Array[int] = []
	for k in 5:
		ids.append(sim.add_loot("armor", "", 1, at))
	var closest := INF
	for a in ids:
		for b in ids:
			if a < b:
				closest = minf(closest, sim.loot[a].pos.distance_to(sim.loot[b].pos))
	_check(closest > 0.6, "objets empilés : %.2f m" % closest)
	_check(ids.all(func(id: int) -> bool: return sim.loot[id].pos.distance_to(at) < 2.5), "objet posé trop loin")
	var stall := sim.add_loot("armor", "", 1, at, 3)
	_check(sim.loot[stall].pos == at, "un objet à quelqu'un a été déplacé")

	f.arrows = 0
	var quiver := sim.add_loot("arrows", "", 5, at + Vector3(4, 0, 0))
	f.pos = sim.loot[quiver].pos
	sim._gather(f)
	_check(f.arrows == 5 and not sim.loot.has(quiver), "flèches non ramassées en passant")

	var eye := at + Vector3(0, 3, 4)
	var near := {"id": 1, "pos": at}
	var side := {"id": 2, "pos": at + Vector3(1.5, 0, 0)}
	var aim: Vector3 = (side.pos + Vector3.UP * float(Rules.AIM_PICK.up) - eye).normalized()
	_check(Rules.aimed_item([near, side], eye, aim, at).get("id", 0) == 2, "ce n'est pas l'objet visé")
	_check(Rules.aimed_item([near, side], eye, Vector3.UP, at).is_empty(), "un objet pris sans le viser")
	# La touche ne vise que ce qui servirait, à portée.
	var me := {"armor": 2, "arrows": 0, "supplies": {}, "shield": 0, "boots": 0}
	var worse := {"id": 3, "kind": "armor", "amount": 1, "pos": at}
	var down := (at + Vector3.UP * float(Rules.AIM_PICK.up) - eye).normalized()
	_check(Rules.aimed_pickup([worse], eye, down, at, me).is_empty(), "une armure inutile bloque la touche")
	worse.amount = 3
	_check(Rules.aimed_pickup([worse], eye, down, at, me).get("id", 0) == 3, "l'armure visée n'est pas prise")
	_check(Rules.aimed_pickup([worse], eye, down, at + Vector3(5, 0, 0), me).is_empty(), "prise hors de portée")
