extends SceneTree
## Vérifie les grottes : données, passage à pied de part en part, roche pleine pour le
## serveur, voûte fermée, butin et monstres selon le secteur, bots qui en ressortent.
## godot --headless --path . -s tests/caves_test.gd

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Catalog := preload("res://src/world/cave_catalog.gd")
const Massif := preload("res://src/world/massif.gd")
const CaveMesh := preload("res://src/world/cave_mesh.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const CaveLoot := preload("res://src/game/cave_loot.gd")
const Rules := preload("res://src/game/rules.gd")
const Creatures := preload("res://src/creatures/creature_catalog.gd")
const Population := preload("res://src/creatures/population.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const CaveBeastView := preload("res://src/view/cave_beast_view.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SEEDS: Array[int] = [1, 2, 4, 7]
const SHORTCUT := 20.0  ## m gagnés au moins en traversant, au lieu de contourner

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0
var _started := false


func _process(_delta: float) -> bool:
	if _started:
		quit(1)
		return true
	_started = true
	OS.add_logger(_errors)
	_test_loot()
	for seed_value in SEEDS:
		var data := IslandGenerator.generate(seed_value)
		var server := MatchServer.new()
		server.start(data, 1, 1)
		_check(data.caves.size() >= 2, "île %d : %d grottes" % [seed_value, data.caves.size()])
		for k in data.caves.size():
			_name = "île %d, %s" % [seed_value, data.caves[k].kind]
			_test_guard(server, k)
			_test_rock(server, data.caves[k])
			_test_roof(data, data.caves[k])
			if data.caves[k].spec.massif.get("through", false):
				_test_through(server, data.caves[k])
	_name = ""
	_test_bots()
	_test_views()
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)
	return false


var _name := ""


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s %s" % [_name, message])


## Valeur grossière d'un objet : rang de l'arme, niveau d'une pièce.
static func _worth(item: Array) -> float:
	if item[0] == "weapon":
		return Rules.WEAPONS[item[1]].tier
	return float(item[2]) if item[0] in ["armor", "shield", "boots"] else 0.0


## Le butin s'améliore vers le centre, sans rejoindre les pièces uniques des boss.
func _test_loot() -> void:
	var rng := RandomNumberGenerator.new()
	var last := 0.0
	for tier in [1, 2, 3]:
		var total := 0.0
		for k in 300:
			for item: Array in CaveLoot.draw(rng, tier):
				total += _worth(item) / 300.0
				if item[0] == "weapon":
					_check(int(Rules.WEAPONS[item[1]].tier) <= tier, "niveau %d : %s" % [tier, item[1]])
					_check(not item[1] in ["troll_club", "leech_blade", "lordblade"], "arme de boss dans une grotte")
		print("butin d'une grotte de niveau %d : %.1f" % [tier, total])
		_check(total > last + 1.0, "niveau %d : butin pas meilleur (%.1f)" % [tier, total])
		last = total
	for kind: String in Catalog.CAVES:
		var strength := 0.0
		for tier in [1, 2, 3]:
			var sum := 0.0
			for line: Array in Catalog.CAVES[kind].crew[tier]:
				var stats: Dictionary = Creatures.KINDS[line[0]]
				sum += int(line[1]) * float(stats.hp) * float(stats.strength) * float(Rules.WEAPONS[stats.weapon].damage)
			_check(sum > strength, "%s : pas plus dangereuse au niveau %d" % [kind, tier])
			strength = sum


## Monstres et butin dans la salle, au niveau du secteur, à des places libres.
func _test_guard(server: MatchServer, index: int) -> void:
	var sim := server.sim
	var cave: Dictionary = sim.data.caves[index]
	_check(cave.tier == sim.data.zone_tier(cave.pos.x, cave.pos.y), "niveau faux")
	var wanted := 0
	for line: Array in cave.spec.crew[cave.tier]:
		wanted += int(line[1])
	var found := 0
	for c in sim.population.list:
		if c.group == Population.CAVE_GROUP + index:
			found += 1
			_check(sim.ground.is_free(c.pos.x, c.pos.z) and Vector2(c.pos.x, c.pos.z).distance_to(cave.pos) <= cave.spec.nest,
					"%s mal placé" % c.kind)
	_check(found == wanted, "%d monstres sur %d" % [found, wanted])
	var items := 0
	for item: Dictionary in sim.loot_near(Vector3(cave.pos.x, cave.y, cave.pos.y), 13.0):
		items += 1
		_check(sim.ground.is_free(item.pos.x, item.pos.z), "butin dans la pierre")
		_check(not server.nav.path(cave.pos, Vector2(item.pos.x, item.pos.z)).is_empty(), "butin inaccessible")
	_check(items == Catalog.LOOT[cave.tier].each.size() + int(Catalog.LOOT[cave.tier].random), "%d objets" % items)


func _claim(server: MatchServer, p: Vector2) -> bool:
	var sim := server.sim
	var f := sim.fighters[0]
	sim._budget.erase(f.id)
	return sim._apply_claim(f, Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y))


func _put(server: MatchServer, p: Vector2) -> void:
	var f := server.sim.fighters[0]
	f.pos = Vector3(p.x, server.sim.ground.ground_y(p.x, p.y), p.y)
	server.sim._footing.erase(f.id)


## Vers la roche, de dehors ou de la salle : le serveur refuse d'y entrer.
func _test_rock(server: MatchServer, cave: Dictionary) -> void:
	var massif: Dictionary = cave.spec.massif
	var data := server.sim.data
	var entered := 0
	var walls := 0
	for k in 48:
		var dir := Vector2.from_angle(k * TAU / 48.0)
		var inside: Vector2 = cave.pos + dir * (float(massif.rim) + 1.0)
		walls += int(Massif.is_wall(data, Vector3(inside.x, 0, inside.y)))
		for way: Array in [[float(massif.foot), -0.25], [float(massif.floor) - 5.0, 0.25]]:
			var r: float = way[0]
			_put(server, cave.pos + dir * r)
			while r >= float(massif.floor) - 5.0 and r <= float(massif.foot):
				r += float(way[1])
				if not _claim(server, cave.pos + dir * r):
					break
				entered += int(Massif.is_wall(data, server.sim.fighters[0].pos))
	_check(walls > 15 and entered == 0, "%d positions acceptées dans la roche (%d murs)" % [entered, walls])


## On traverse à pied, le serveur suit, et c'est plus court que le tour.
func _test_through(server: MatchServer, cave: Dictionary) -> void:
	var data := server.sim.data
	var massif: Dictionary = cave.spec.massif
	var end: float = massif.foot + massif.approach
	var dir := Vector2.from_angle(cave.rot)
	var a: Vector2 = cave.pos + dir * end
	var b: Vector2 = cave.pos - dir * end
	_put(server, cave.pos + dir * float(massif.mouth))
	var refused := 0
	for k in roundi(float(massif.mouth) * 2.0 / 0.25):
		refused += int(not _claim(server, cave.pos + dir * (float(massif.mouth) - 0.25 * (k + 1))))
	_check(refused == 0, "%d pas refusés dans le passage" % refused)
	var start := PackedInt32Array([data.index_at(a.x, a.y)])
	var goal := data.index_at(b.x, b.y)
	var inner := data.walk_distances(start, 900.0)[goal]
	var shut: Array[int] = [] # le même trajet, la salle bouchée
	for i in data.blocked.size():
		if data.blocked[i] == 0 and data.cell_pos(i).distance_to(cave.pos) < float(massif.floor):
			data.blocked[i] = 1
			shut.append(i)
	var outer := data.walk_distances(start, 900.0)[goal]
	for i in shut:
		data.blocked[i] = 0
	print("%s : %.0f m par la grotte, %.0f m autour" % [_name, inner, outer])
	_check(inner < end * 2.0 * 1.25 and outer > inner + SHORTCUT, "pas un raccourci (%.0f contre %.0f m)" % [inner, outer])
	var path := server.nav.path(a, b)
	_check(not path.is_empty() and path[-1].distance_to(b) < 8.0, "les bots n'ont pas de chemin de part en part")


## La voûte est fermée : aucun rayon parti de la salle ou de la galerie, là où la caméra
## peut se trouver, ne sort par le haut sans toucher la roche.
func _test_roof(data: IslandData, cave: Dictionary) -> void:
	var massif: Dictionary = cave.spec.massif
	var faces := CaveMesh.build(MeshBuilder.new(), data, cave, cave.spec)
	var holes := 0
	var spots: Array[Vector2] = [Vector2.ZERO]
	for way: Vector2 in Massif.entries(cave):
		for r: float in [8.0, 20.0, 27.0]:
			spots.append(way * r)
	for k in 8:
		spots.append(Vector2.from_angle(cave.rot + k * TAU / 8.0) * 11.0)
	for spot in spots:
		var eye := Vector3(cave.pos.x + spot.x, float(cave.y) + 2.2, cave.pos.y + spot.y)
		for k in 9:
			var way := Vector3.UP if k == 8 else Vector3(cos(k * TAU / 8.0), 1.6, sin(k * TAU / 8.0)).normalized()
			holes += int(not _stopped(data, faces, eye, eye + way * 90.0))
		_check(float(massif.ceiling) - float(massif.drop) > 6.0 and Massif.under_rock(data, eye) > 0.9, "pas sous la roche")
	_check(holes == 0, "%d trous dans la voûte" % holes)


func _stopped(data: IslandData, faces: PackedVector3Array, a: Vector3, b: Vector3) -> bool:
	for k in range(1, 90):
		var p := a.lerp(b, k / 90.0)
		if data.height_at(p.x, p.z) > p.y:
			return true
	for k in range(0, faces.size(), 3):
		if Geometry3D.segment_intersects_triangle(a, b, faces[k], faces[k + 1], faces[k + 2]) != null:
			return true
	return false


## Des bots posés dans chaque grotte ne s'y coincent pas : ils en sortent d'eux-mêmes.
func _test_bots() -> void:
	var data := IslandGenerator.generate(7) # quatre grottes, une par sorte et par zone
	var server := MatchServer.new()
	server.start(data, 3, 0)
	var sim := server.sim
	for c in sim.population.list: # la marche, pas le combat
		c.alive = false
		c.span_ticks = 0
	sim.population._cells.clear()
	for f in sim.fighters:
		f.alive = f.id <= data.caves.size() + 8 # quelques autres vivants, loin de là
		if f.id <= data.caves.size():
			var at: Vector2 = data.caves[f.id - 1].pos
			f.pos = Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y)
	sim.alive_count = data.caves.size() + 8
	var out := {}
	for k in roundi(120.0 / Rules.TICK):
		server.tick()
		for n in data.caves.size():
			var f := sim.fighters[n]
			f.hp = Rules.MAX_HP
			if Vector2(f.pos.x, f.pos.z).distance_to(data.caves[n].pos) > float(data.caves[n].spec.massif.foot):
				out[n] = true
		if out.size() == data.caves.size():
			break
	print("bots sortis : %d sur %d" % [out.size(), data.caves.size()])
	_check(out.size() == data.caves.size(), "bots coincés : %d sortis sur %d" % [out.size(), data.caves.size()])


func _test_views() -> void:
	for kind: String in AnimalView.SHAPES:
		if not AnimalView.SHAPES[kind].has("form"):
			continue
		var view := CaveBeastView.new()
		root.add_child(view)
		view.setup({"id": 1, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "speed": 3.0})
		view.play_attack("fangs")
		view.play_hurt()
		for k in 60:
			view._process(1.0 / 60.0)
		_check(view._bite < 0.0 and view._hurt <= 0.0, "%s : le geste ne finit pas" % kind)
		view.play_death()
		view._process(0.5)
		view.free()
