extends SceneTree
## Vérifie les grottes : données, réseau praticable d'une entrée à l'autre, roche pleine pour le
## serveur, paroi fermée, butin et monstres selon le secteur, gobelins, bots qui en ressortent.
## godot --headless --path . -s tests/caves_test.gd

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Catalog := preload("res://src/world/cave_catalog.gd")
const Massif := preload("res://src/world/massif.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const CaveNetMesh := preload("res://src/world/cave_net_mesh.gd")
const Archery := preload("res://src/creatures/archery.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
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
			_test_ways(server, data.caves[k])
			_test_through(server, data.caves[k])
	_name = ""
	_test_goblins()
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
					_check(not item[1] in Creatures.boss_weapons(), "arme de boss dans une grotte")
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


## Monstres et butin dans leurs salles, au niveau du secteur, à des places libres.
func _test_guard(server: MatchServer, index: int) -> void:
	var sim := server.sim
	var cave: Dictionary = sim.data.caves[index]
	_check(cave.tier == sim.data.zone_tier(cave.pos.x, cave.pos.y), "niveau faux")
	var wanted := 0
	var rounds := 0
	for line: Array in cave.spec.crew[cave.tier]:
		wanted += int(line[1])
		rounds += int(line[1]) if line[2] == "patrol" else 0
	var found := 0
	for c in sim.population.list:
		if c.group == Population.CAVE_GROUP + index:
			found += 1
			rounds -= int(not c.round.is_empty())
			_check(sim.ground.is_free(c.pos.x, c.pos.z) and _in_room(cave, c.pos), "%s mal placé" % c.kind)
	_check(found == wanted and rounds == 0, "%d monstres sur %d, %d en patrouille de moins" % [found, wanted, rounds])
	var items := 0
	for item: Dictionary in sim.loot_near(Vector3(cave.pos.x, cave.y, cave.pos.y), cave.radius):
		if not _in_room(cave, item.pos):
			continue
		items += 1
		_check(sim.ground.is_free(item.pos.x, item.pos.z), "butin dans la pierre")
		_check(not server.nav.path(cave.pos, Vector2(item.pos.x, item.pos.z)).is_empty(), "butin inaccessible")
	_check(items == Catalog.LOOT[cave.tier].each.size() + int(Catalog.LOOT[cave.tier].random), "%d objets" % items)
	_test_hidden_chest(server, cave)


## Un coffre au fond de chaque grotte : dans la salle la plus loin des entrées, on le rejoint et
## on l'ouvre ; son contenu tombe à côté.
func _test_hidden_chest(server: MatchServer, cave: Dictionary) -> void:
	var sim := server.sim
	var mine: Array = sim.chests.list.filter(func(c: Dictionary) -> bool:
		return c.home < 0 and _in_room(cave, c.pos))
	_check(mine.size() == 1, "%d coffres cachés" % mine.size())
	if mine.size() != 1:
		return
	var chest: Dictionary = mine[0]
	var room := CaveLoot.deepest(cave)
	var to := (Vector2(chest.pos.x, chest.pos.z) - CaveNet.spot(cave, Vector2(room.at))).abs() / CaveNet.CELL
	_check(to.x <= room.half.x and to.y <= room.half.y, "coffre hors de la salle du fond")
	_check(not server.nav.path(cave.pos, chest.stand).is_empty(), "coffre inaccessible")
	var f := sim.fighters[0]
	_put(server, chest.stand)
	var before: int = sim.loot.size()
	var holds: int = chest.items.size()
	_check(holds == Catalog.CHEST.each.size() + int(Catalog.CHEST.random), "coffre à %d objets" % holds)
	_check(sim.chests.open(sim, f, chest.id), "le coffre ne s'ouvre pas")
	_check(sim.loot.size() == before + holds, "le contenu ne tombe pas")


func _in_room(cave: Dictionary, p: Vector3) -> bool:
	return cave.net.rooms.any(func(room: Dictionary) -> bool:
		var to := (Vector2(p.x, p.z) - CaveNet.spot(cave, Vector2(room.at))).abs() / CaveNet.CELL
		return to.x <= room.half.x and to.y <= room.half.y)


func _claim(server: MatchServer, p: Vector2) -> bool:
	var sim := server.sim
	var f := sim.fighters[0]
	sim._budget.erase(f.id)
	return sim._apply_claim(f, Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y))


func _put(server: MatchServer, p: Vector2) -> void:
	var f := server.sim.fighters[0]
	f.pos = Vector3(p.x, server.sim.ground.ground_y(p.x, p.y), p.y)
	server.sim._footing.erase(f.id)


## Vers la roche, du dehors ou d'une galerie : le serveur refuse d'y entrer.
func _test_rock(server: MatchServer, cave: Dictionary) -> void:
	var data := server.sim.data
	var net: Dictionary = cave.net
	var entered := 0
	var walls := 0
	var starts: Array[Vector2] = []
	for k in 48: # de dehors, tout autour
		starts.append(cave.pos + Vector2.from_angle(k * TAU / 48.0) * (float(cave.radius) + float(CaveNet.SHAPE.foot)))
	for way: Array in net.ways: # de chaque galerie et de chaque salle
		starts.append(CaveNet.spot(cave, Vector2(way[0] + way[1]) * 0.5))
	for room: Dictionary in net.rooms:
		starts.append(CaveNet.spot(cave, Vector2(room.at)))
	for k in starts.size():
		for turn in (1 if k < 48 else 8):
			var at := starts[k]
			var dir := at.direction_to(cave.pos) if k < 48 else Vector2.from_angle(turn * TAU / 8.0 + 0.1)
			_put(server, at)
			for step in 400:
				at += dir * 0.25
				walls += int(Massif.is_wall(data, Vector3(at.x, 0, at.y)))
				if not _claim(server, at):
					break
				entered += int(Massif.is_wall(data, server.sim.fighters[0].pos))
	_check(walls > 40 and entered == 0, "%d positions acceptées dans la roche (%d murs)" % [entered, walls])
	_test_leaps(server, cave, starts)


## Un grand saut porte sur le flanc d'une paroi, jamais au travers ni en haut ; et qui y reste pris est rendu au sol.
func _test_leaps(server: MatchServer, cave: Dictionary, starts: Array[Vector2]) -> void:
	const FAR := IslandData.CELL * 0.75 ## m : moins qu'une case de roche
	const HIGH := 7.5 ## m : un grand saut, et la marge
	var sim := server.sim
	var data := sim.data
	var f := sim.fighters[0]
	var leaps := 0
	var far := 0.0
	var high := 0.0
	var crossed := 0
	var kept := 0
	var planted := 0 # reposés dans la roche : ils la traverseraient
	for k in starts.size():
		for turn in (1 if k < 48 else 8):
			var at := starts[k]
			var dir := at.direction_to(cave.pos) if k < 48 else Vector2.from_angle(turn * TAU / 8.0 + 0.1)
			_put(server, at)
			var foot := f.pos # d'où il a sauté
			var on_rock := false
			var side := CaveNet.kind_at(cave.net, data.index_at(at.x, at.y))
			for step in 400:
				at += dir * 0.25
				f.leap_left = 0.5
				if not _claim(server, at):
					break
				var walled := Massif.is_wall(data, f.pos)
				if walled or on_rock: # sur la roche, ou en la quittant
					leaps += 1
					far = maxf(far, Vector2(f.pos.x - foot.x, f.pos.z - foot.z).length())
					high = maxf(high, f.pos.y - foot.y)
				if not walled:
					foot = f.pos
				on_rock = walled
				var kind := CaveNet.kind_at(cave.net, data.index_at(at.x, at.y))
				if kind in [CaveNet.FLOOR, CaveNet.OUT, CaveNet.PORCH]: # par l'entrée, on change de côté ; pas par la roche
					crossed += int(CaveNet.PORCH not in [kind, side] and side in [CaveNet.FLOOR, CaveNet.OUT] and kind != side)
					side = kind
			f.leap_left = 0.0
			if on_rock: # tout lui est refusé pendant deux secondes, comme à qui la pente emporte trop loin
				for tick in 40:
					sim.time += 0.05
					_claim(server, at)
				kept += int(Massif.is_wall(data, f.pos) or f.pos.distance_to(foot) > 1.0)
				# Posé sur la roche, revenu en l'air au-dessus du sol, puis refusé exprès : jamais rendu à la roche.
				var rock := _leap_from(server, foot, dir)
				if rock != Vector3.INF:
					sim._budget.erase(f.id)
					f.leap_left = 0.5
					sim._apply_claim(f, Vector3(foot.x, maxf(foot.y, rock.y) + 1.0, foot.z))
					f.leap_left = 0.0
					for tick in 40:
						sim.time += 0.05
						sim._apply_claim(f, f.pos + Vector3.UP * 50.0)
					planted += int(Massif.is_wall(data, f.pos))
	_check(leaps > 0 and far <= FAR and high <= HIGH and crossed == 0,
			"un grand saut sur la roche : %d positions, jusqu'à %.1f m du bord et %.1f m de haut, %d traversées" % [leaps, far, high, crossed])
	_check(planted == 0, "%d joueurs reposés dans la roche après s'être fait refuser en l'air" % planted)
	_check(kept == 0, "%d joueurs restés pris sur la roche après un grand saut" % kept)


## De « foot », un grand saut vers la paroi : où il s'y pose, ou INF s'il n'y arrive pas.
func _leap_from(server: MatchServer, foot: Vector3, dir: Vector2) -> Vector3:
	var f := server.sim.fighters[0]
	_put(server, Vector2(foot.x, foot.z))
	var rock := Vector3.INF
	for step in range(1, 9):
		f.leap_left = 0.5
		if not _claim(server, Vector2(foot.x, foot.z) + dir * 0.25 * step):
			break
		if Massif.is_wall(server.sim.data, f.pos):
			rock = f.pos
	return rock


## Le long de chaque galerie : le serveur suit chaque pas, le sol est doux, le bot y a sa case,
## et de l'œil au plafond il n'y a que de l'air.
func _test_ways(server: MatchServer, cave: Dictionary) -> void:
	var data := server.sim.data
	var field := data.walk_field()
	var refused := 0
	var shut := 0
	var low := 0
	var steep := 0.0
	var seams := 0
	for way: Array in cave.net.ways:
		_put(server, CaveNet.spot(cave, Vector2(way[0])))
		for k in way.size() - 1:
			var a := CaveNet.spot(cave, Vector2(way[k]))
			var b := CaveNet.spot(cave, Vector2(way[k + 1]))
			var count := ceili(a.distance_to(b) / 0.25)
			for n in count:
				var p := a.lerp(b, float(n + 1) / count)
				refused += int(not _claim(server, p))
				if data.cell_pos(data.index_at(p.x, p.y)).distance_to(p) < 0.2: # une case de l'axe
					shut += int(field[data.index_at(p.x, p.y)] < 0)
				var y := data.height_at(p.x, p.y)
				steep = maxf(steep, absf(data.height_at(p.x + (b - a).normalized().x, p.y + (b - a).normalized().y) - y))
				var eye := Vector3(p.x, y + 1.7, p.y)
				low += int(not server.sim.ground.line_clear(eye, eye + Vector3.UP * 2.5))
				seams += int(server.sim.ground.line_clear(eye, eye + Vector3.UP * 60.0))
	_check(refused == 0, "%d pas refusés dans les galeries" % refused)
	_check(shut == 0, "%d points de galerie fermés aux bots" % shut)
	_check(low == 0, "%d points de galerie trop bas" % low)
	_check(seams == 0, "%d points où l'on tire à travers la montagne" % seams)
	_check(steep < 0.7, "galerie trop raide (%.2f)" % steep)


## Un vrai réseau : plusieurs salles, un embranchement, une boucle ; et l'on va d'une entrée à
## l'autre par le dedans, plus court que par le tour.
func _test_through(server: MatchServer, cave: Dictionary) -> void:
	var data := server.sim.data
	var net: Dictionary = cave.net
	_check(net.mouths.size() >= 2 and net.rooms.size() >= 3 and net.ways.size() >= 5, "pas un réseau")
	var doors: Array[Vector2] = []
	for mouth: Dictionary in net.mouths:
		doors.append(CaveNet.mouth_spot(cave, mouth, (int(CaveNet.SHAPE.approach) - 1) * CaveNet.CELL))
	var shut: Array[int] = [] # le même trajet, la grotte bouchée
	var best := 0.0
	for k in range(1, doors.size()):
		var start := PackedInt32Array([data.index_at(doors[0].x, doors[0].y)])
		var goal := data.index_at(doors[k].x, doors[k].y)
		var inner := data.walk_distances(start, 900.0)[goal]
		for room: Dictionary in net.mouths:
			var i := data.index_at(CaveNet.mouth_spot(cave, room).x, CaveNet.mouth_spot(cave, room).y)
			for dz in range(-2, 3):
				for dx in range(-2, 3):
					var j := i + dz * IslandData.N + dx
					if data.blocked[j] == 0:
						data.blocked[j] = 1
						shut.append(j)
		var outer := data.walk_distances(start, 900.0)[goal]
		for i in shut:
			data.blocked[i] = 0
		shut.clear()
		best = maxf(best, outer - inner)
		print("%s : %.0f m par la grotte, %.0f m autour" % [_name, inner, outer])
		var path := server.nav.path(doors[0], doors[k])
		_check(not path.is_empty() and path[-1].distance_to(doors[k]) < 8.0, "les bots n'ont pas de chemin de part en part")
		_check(server.nav.path(cave.pos, doors[k]).size() > 1, "les bots ne sortent pas par l'entrée %d" % k)
	if net.mouths.any(func(m: Dictionary) -> bool: # de part en part, et non d'un flanc à l'autre
			return net.mouths.any(func(o: Dictionary) -> bool: return o.dir == -m.dir)):
		_check(best > SHORTCUT, "aucun raccourci (%.0f m gagnés)" % best)


## La paroi dessinée est fermée : aucun rayon parti d'une galerie ou d'une salle, là où la
## caméra peut se trouver, ne sort par le haut ; et elle laisse le passage libre.
func _test_roof(data: IslandData, cave: Dictionary) -> void:
	var parts := CaveNetMesh.build(data, cave)
	var bins := {} # triangles rangés par carré de 4 m, sans la montagne qui couvre
	var linings := PackedVector3Array()
	for mb: MeshBuilder in parts.pieces:
		linings.append_array(mb.verts)
	for front: MeshBuilder in parts.fronts:
		linings.append_array(front.verts)
	for k in range(0, linings.size(), 3):
		var lo := linings[k].min(linings[k + 1]).min(linings[k + 2])
		var hi := linings[k].max(linings[k + 1]).max(linings[k + 2])
		for x in range(floori(lo.x / 4.0), floori(hi.x / 4.0) + 1):
			for z in range(floori(lo.z / 4.0), floori(hi.z / 4.0) + 1):
				if not bins.has(Vector2i(x, z)):
					bins[Vector2i(x, z)] = PackedInt32Array()
				bins[Vector2i(x, z)].append(k)
	var holes := 0
	var narrow := 0
	var dark := 0
	var spots: Array[Vector2] = []
	for way: Array in cave.net.ways:
		for k in way.size() - 1:
			for share: float in [0.1, 0.3, 0.5, 0.7, 0.9]:
				spots.append(CaveNet.spot(cave, Vector2(way[k]).lerp(Vector2(way[k + 1]), share)))
	var crossings := spots.size()
	for room: Dictionary in cave.net.rooms:
		for corner: Vector2 in [Vector2.ZERO, Vector2(0.6, 0.6), Vector2(-0.6, 0.6), Vector2(0.6, -0.6), Vector2(-0.6, -0.6)]:
			spots.append(CaveNet.spot(cave, Vector2(room.at) + corner * Vector2(room.half)))
	var where := ""
	for n in spots.size():
		var spot := spots[n]
		var deep := INF
		for mouth in Massif.mouths(cave):
			deep = minf(deep, spot.distance_to(mouth))
		if deep < 7.0:
			continue
		var eye := Vector3(spot.x, data.height_at(spot.x, spot.y) + 2.2, spot.y)
		dark += int(Massif.under_rock(data, eye) < 0.9)
		for k in 17:
			var way := Vector3.UP if k == 16 else Vector3(cos(k * TAU / 8.0), 0.8 if k < 8 else 1.8, sin(k * TAU / 8.0)).normalized()
			if not _stopped(bins, linings, eye, eye + way * 30.0):
				holes += 1
				where = "%s, case %s" % [eye, ((spot - cave.pos) / CaveNet.CELL)]
			if k < 8 and n < crossings: # la largeur d'un homme et de sa caméra, à hauteur d'épaule
				var side := Vector3(way.x, 0, way.z).normalized() * 1.8
				narrow += int(_stopped(bins, linings, eye + Vector3.DOWN * 0.8, eye + Vector3.DOWN * 0.8 + side))
	_check(holes == 0, "%d trous dans la voûte (%s)" % [holes, where])
	_check(narrow == 0, "%d gênes dans les galeries" % narrow) # ni étai ni torche en plein passage
	_check(dark == 0, "%d points au jour" % dark)


func _stopped(bins: Dictionary, faces: PackedVector3Array, a: Vector3, b: Vector3) -> bool:
	var seen := {}
	var steps := ceili(a.distance_to(b))
	for n in steps + 1:
		var p := a.lerp(b, float(n) / steps)
		for dx in range(-1, 2):
			for dz in range(-1, 2):
				var key := Vector2i(floori(p.x / 4.0) + dx, floori(p.z / 4.0) + dz)
				if seen.has(key):
					continue
				seen[key] = true
				for k: int in bins.get(key, PackedInt32Array()):
					if Geometry3D.segment_intersects_triangle(a, b, faces[k], faces[k + 1], faces[k + 2]) != null:
						return true
	return false


## La patrouille va de salle en salle ; qui entre dans une salle est attaqué par la bande, et
## seulement s'il est vu.
func _test_goblins() -> void:
	var data := IslandGenerator.generate(7)
	var server := MatchServer.new()
	server.start(data, 3, 1)
	var sim := server.sim
	var index := -1
	for k in data.caves.size():
		if index < 0 and data.caves[k].kind == "goblin_warren":
			index = k
	_check(index >= 0, "pas de terrier de gobelins")
	var cave: Dictionary = data.caves[index]
	var band: Array = sim.population.list.filter(func(c: Object) -> bool: return c.group == Population.CAVE_GROUP + index)
	var walkers: Array = band.filter(func(c: Object) -> bool: return not c.round.is_empty())
	_check(walkers.size() >= 2 and band.size() > walkers.size(), "ni bande ni patrouille")
	for f in sim.fighters:
		f.alive = f.id <= 9
		f.pos = Vector3(0, 0, 900) if f.id > 1 else f.pos
	sim.alive_count = 9
	# Un témoin caché dans la montagne même : les gobelins vivent, mais ne voient personne.
	var me := sim.fighters[0]
	sim.truce = INF
	var stops := {}
	var stray := 0.0
	me.pos = Vector3(cave.pos.x, float(cave.net.top) + 60.0, cave.pos.y)
	for k in roundi(150.0 / Rules.TICK):
		server.tick()
		me.pos = Vector3(cave.pos.x, float(cave.net.top) + 60.0, cave.pos.y)
		for f in sim.fighters: # la partie continue
			f.hp = Rules.MAX_HP
		stops[int(walkers[0].round.at)] = true
		if k > roundi(60.0 / Rules.TICK):
			for c in walkers:
				stray = maxf(stray, c.pos.distance_to(walkers[0].pos))
			for c in band:
				_check(CaveNet.kind_at(cave.net, data.index_at(c.pos.x, c.pos.z)) != CaveNet.OUT, "un gobelin hors du terrier")
	print("patrouille : %d étapes, bande étirée sur %.0f m" % [stops.size(), stray])
	_check(stops.size() >= 3, "la patrouille ne tourne pas (%d étapes)" % stops.size())
	_check(stray < 45.0, "la patrouille se disperse (%.0f m)" % stray)
	# Il entre dans la grande salle.
	sim.truce = 0.0
	_put(server, cave.pos)
	var foes := {}
	var hurt := false
	for k in roundi(14.0 / Rules.TICK):
		server.tick()
		hurt = hurt or me.hp < Rules.MAX_HP
		me.hp = Rules.MAX_HP
		me.pos = Vector3(cave.pos.x, sim.ground.ground_y(cave.pos.x, cave.pos.y), cave.pos.y)
		for c in band:
			if c.foe == me.id:
				foes[c.id] = true
	_check(foes.size() >= 2 and hurt, "les gobelins n'attaquent pas en bande (%d, blessé : %s)" % [foes.size(), hurt])
	# Leurs archers tirent sur un passant ; on ne devient pas hors-la-loi en les tuant.
	var archer := sim.population.add(sim, "goblin_archer", cave.pos, 7000, -1)
	Archery.arm(archer, archer.stats.archer)
	_check(Archery.may_hit(sim, archer, me, 6.0) and archer.weapons[0] == "bow", "un gobelin archer ne tire pas")
	sim.population.kill(walkers[0], me.id)
	_check(not me.wanted, "tuer un gobelin est un crime")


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
			if Vector2(f.pos.x, f.pos.z).distance_to(data.caves[n].pos) > float(data.caves[n].radius) + float(CaveNet.SHAPE.cliff):
				out[n] = true
		if out.size() == data.caves.size():
			break
	print("bots sortis : %d sur %d" % [out.size(), data.caves.size()])
	_check(out.size() == data.caves.size(), "bots coincés : %d sortis sur %d" % [out.size(), data.caves.size()])


func _test_views() -> void:
	for kind: String in ["goblin", "goblin_archer", "goblin_chief"]:
		var goblin: Node3D = CreaturesView.make(kind)
		root.add_child(goblin)
		goblin.setup({"id": 3, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "speed": 2.0, "weapon": "dagger", "armor": 0, "shield": 0})
		goblin._process(0.1)
		_check(goblin.head().y < 1.95 and goblin._torso.mesh != null, "%s : silhouette" % kind)
		goblin.free()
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
