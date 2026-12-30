extends "res://tests/stairs_test.gd"
## Caisses contre les maisons et toits praticables : le vrai joueur monte, marche sur le
## toit, redescend et saute, le serveur l'accepte ; rien ne se traverse, les flèches
## s'arrêtent aux toits, les bots montent et contournent les piles.
## godot --headless --fixed-fps 60 --path . -s tests/crates_test.gd -- --seed=1

const CratePlan := preload("res://src/world/crate_plan.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const DeckMesh := preload("res://src/world/deck_mesh.gd")
const Surface := preload("res://src/audio/surface.gd")
const NavGrid := preload("res://src/bots/nav_grid.gd")


func _tests() -> void:
	_test_places()
	_test_ground()
	_test_server_roof()
	_test_arrows()
	_test_chimneys()
	_test_roof_edge()
	_test_step_sounds()
	_test_path_end()
	_test_clear_of_decor()
	_test_climbing_bots()
	_test_every_pile()
	_test_detour()
	_test_hit_on_pile()
	_test_down_from_side()
	await _test_player()
	await _test_wings()


## Mesures du toit du corps principal (celui des caisses) : mid, place du faîte ; hx, hz,
## demi-longueur et demi-portée débords compris ; wx, wz, les mêmes entre les murs.
static func _pane(b: Dictionary) -> Dictionary:
	var home := BuildingPlan.make(b)
	var back := RoofPlan.slope(home, 0, -1.0)
	var walls: Rect2 = home.wings[0].rect
	return {"pan": back, "mid": back.mid, "ridge": back.ridge, "hx": back.to, "hz": back.reach,
			"wx": walls.end.x, "wz": walls.size.y * 0.5}


## Hauteur du toit à cette distance du faîte.
static func _h(pane: Dictionary, q: float) -> float:
	return float(pane.ridge) - float((pane.pan as Dictionary).pitch) * absf(q)


## La première maison à caisses de chaque sorte.
func _houses() -> Array:
	var out := {}
	for b in _data.buildings:
		if b.has("crates") and not out.has(b.kind):
			out[b.kind] = b
	return out.values()


## Parcours d'une pile : approche, pied, haut, débord, pan, milieu du pan, faîte.
static func _way(b: Dictionary) -> Array[Vector3]:
	var plan := DeckPlan.make(b)
	var first: int = plan.entries[0]
	var out: Array[Vector3] = []
	for k in [0, 1, 2, 3, 4, 5, 7]:
		out.append(_xf(b) * plan.nodes[first + k])
	return out


## Des caisses dans chaque village, sur un terrain libre, au pied accessible à pied.
func _test_places() -> void:
	for s in [_seed, 5, 8]:
		var d := _data if s == _seed else IslandGenerator.generate(s)
		var reach := d.walk_field()
		var villages := {}
		var sim := MatchSim.new()
		sim.setup(d, 1, 1)
		for b in d.buildings:
			if not b.has("crates"):
				continue
			villages[b.village] = true
			var way := _way(b)
			_check(sim.ground.homes.open_cell(d, Vector2(way[0].x, way[0].z), reach) >= 0 and sim.ground.is_free(way[0].x, way[0].z),
					"île %d : pied des caisses inaccessible en %s" % [s, way[0]])
			var s2 := CratePlan.shape(b)
			for x in 9:
				var p := _xf(b) * Vector3(lerpf(s2.foot, s2.end, x / 8.0), 0, lerpf(s2.z0, s2.z1, 0.5))
				for o in d.buildings:
					if o == b or o.kind == "field":
						continue
					var local: Vector3 = _xf(o).affine_inverse() * p
					_check(absf(local.x) > o.size.x * 0.5 or absf(local.z) > o.size.z * 0.5,
							"île %d : caisses dans %s en %s" % [s, o.kind, p])
		var able := {}
		for b in d.buildings:
			# Sans place derrière aucune maison (contre un rempart), un village s'en passe.
			if b.has("village") and CratePlan.CRATES.kinds.has(b.kind) \
					and (CratePlan._fits(d, b, 1) or CratePlan._fits(d, b, -1)):
				able[b.village] = true
		_check(villages.size() == able.size(),
				"île %d : caisses dans %d villages sur %d" % [s, villages.size(), able.size()])


## Sol continu du pied au faîte, sans case bloquée ; le flanc de la pile arrête la marche.
func _test_ground() -> void:
	var sim := _arena_sim()
	_check(_houses().size() >= 4, "sortes à caisses : %d" % _houses().size())
	for b: Dictionary in _data.buildings:
		if not b.has("crates"):
			continue
		var way := _way(b)
		var y := way[0].y
		for k in way.size() - 1:
			var count := ceili(way[k].distance_to(way[k + 1]) / 0.15)
			for i in count + 1:
				var p := way[k].lerp(way[k + 1], float(i) / count)
				var h := sim.ground.ground_y(p.x, p.z, y)
				if absf(h - y) >= 0.45 or not sim.ground.is_free(p.x, p.z, h):
					_check(false, "montée coupée en %s (%.2f -> %.2f)" % [p, y, h])
					return
				y = h
		_check(absf(y - way[-1].y) < 0.2, "arrivée à %.2f, faîte %.2f" % [y, way[-1].y])
		_check_roof_links(sim, b)
		var s := CratePlan.shape(b)
		var x: float = (float(s.head) + float(s.end)) * 0.5
		var from := _xf(b) * Vector3(x, 0, float(s.z0) - 1.0)
		var into := _xf(b) * Vector3(x, 0, float(s.z0) + 0.5)
		_check(not sim.ground.can_move(from, into), "on entre dans la pile en %s" % into)


## Sur chaque maison à caisses, chaque trajet des bots sur le toit, jusqu'au bout des
## autres ailes : le sol reste le toit (on ne tombe pas à travers) et sans marche.
func _check_roof_links(sim: MatchSim, b: Dictionary) -> void:
	var plan := DeckPlan.make(b)
	var first: int = plan.entries[0]
	for link: Vector2i in plan.links:
		if link.x < first + 2 or link.y < first + 2: # la volée est vue plus haut
			continue
		var from: Vector3 = _xf(b) * plan.nodes[link.x]
		var to: Vector3 = _xf(b) * plan.nodes[link.y]
		var y := from.y
		var count := ceili(from.distance_to(to) / 0.15)
		for i in count + 1:
			var p := from.lerp(to, float(i) / count)
			var h := sim.ground.ground_y(p.x, p.z, y)
			if absf(h - y) >= 0.45 or h < _xf(b).origin.y + 1.5:
				_check(false, "%s : toit troué ou en marche en %s (%.2f -> %.2f)"
						% [b.kind, _xf(b).affine_inverse() * p, y, h])
				return
			y = h


## Le serveur ne laisse ni voler, ni tomber dans la maison, ni en sortir par le toit.
func _test_server_roof() -> void:
	var sim := _arena_sim()
	var f := sim.fighters[0]
	var b: Dictionary = _houses()[0]
	var xf := _xf(b)
	var pane := _pane(b)
	var z: float = float(pane.mid) - 1.0
	var on_roof := xf * Vector3(0.5, _h(pane, 1.0), z)
	var inside := xf * Vector3(0.5, BuildingPlan.FLOOR, z)
	var beyond := xf * Vector3(float(pane.hx) + 0.4, 0, z)
	beyond.y = sim.ground.ground_y(beyond.x, beyond.z)
	var cases := [
		["tomber dans la maison", on_roof, inside, false],
		["sortir par le toit", inside, on_roof, false],
		["voler au-dessus du toit", on_roof, on_roof + Vector3.UP * 3.0, false],
		["tomber du toit", on_roof, beyond, true],
		["marcher sur le toit", on_roof, xf * Vector3(1.0, _h(pane, 1.0), z), true],
	]
	for case: Array in cases:
		f.pos = case[1]
		sim._footing.erase(f.id)
		sim._budget[f.id] = 100.0
		var ok: bool = sim._apply_claim(f, case[2])
		_check(ok == case[3], "%s : %s" % [case[0], "accepté" if ok else "refusé"])


func _test_arrows() -> void:
	var sim := _arena_sim()
	var b: Dictionary = _houses()[0]
	var xf := _xf(b)
	var pane := _pane(b)
	var mid: float = pane.mid
	var over := xf * Vector3(0.5, float(pane.ridge) + 2.0, mid - 1.0)
	_check(not sim.ground.line_clear(over, xf * Vector3(0.5, 1.0, mid - 1.0)), "on tire à travers le toit")
	var z: float = mid - (float(pane.wz) + float(pane.hz)) * 0.5 # le débord
	var low := xf * Vector3(0.5, RoofPlan.eave_edge(pane.pan) - 0.4, z)
	_check(not sim.ground.line_clear(low, low + Vector3.UP * 1.5), "on tire à travers le débord")


## Une cheminée arrête la marche sur le toit, les flèches, et se heurte en jeu.
func _test_chimneys() -> void:
	var sim := _arena_sim()
	var count := 0
	for b: Dictionary in _data.buildings:
		if not BuildingPlan.enterable(b.kind):
			continue
		var parts := RoofPlan.chimney(BuildingPlan.make(b), b.size.y)
		if parts.is_empty():
			continue
		count += 1
		var xf := _xf(b)
		var top := parts[0].end.y
		var mid := parts[0].get_center()
		var at := xf * Vector3(mid.x, top - 0.6, mid.z)
		_check(not sim.ground.decks.is_free(at.x, at.z, at.y - 0.4), "%s : on traverse la cheminée" % b.kind)
		var side := xf.basis.x * 2.0
		_check(not sim.ground.line_clear(at - side, at + side), "%s : on tire à travers la cheminée" % b.kind)
		var solid := DeckMesh.solids(DeckPlan.make(b)).any(func(piece: Array) -> bool:
				return (piece[1] as Transform3D).origin.distance_to(mid) < 0.1)
		_check(solid, "%s : cheminée sans collision en jeu" % b.kind)
		if count >= 40:
			break
	_check(count > 10, "cheminées essayées : %d" % count)


## Venu de juste hors du débord, on ne passe pas d'un côté à l'autre du toit.
func _test_roof_edge() -> void:
	var sim := _arena_sim()
	var b: Dictionary = _data.buildings.filter(func(o: Dictionary) -> bool: # un toit qui déborde aussi au pignon
			return o.has("crates") and BuildingPlan.make(o).verge > 0.4)[0]
	var xf := _xf(b)
	var pane := _pane(b)
	var decks := sim.ground.decks
	var out: float = float(pane.hx) + 0.1
	var high := _h(pane, 1.0)
	var z: float = float(pane.mid) - 1.0
	var under := Vector3(out, BuildingPlan.FLOOR, z)
	var on_top := Vector3(float(pane.hx) - 0.4, high, z)
	var indoors := Vector3(float(pane.wx) - 0.5, BuildingPlan.FLOOR, z)
	var beside := Vector3(out, high, z)
	for case: Array in [["monter par la tranche", under, on_top, true],
			["tomber dedans par la tranche", beside, indoors, true],
			["sortir vers le haut", indoors, beside, true],
			["passer sous le débord", under, Vector3(float(pane.wx) + 0.2, BuildingPlan.FLOOR, z), false],
			["tomber du bord", on_top, under, false],
			["revenir sur le toit d'à côté", beside, on_top, false]]:
		var got := decks.through_roof(xf * (case[1] as Vector3), xf * (case[2] as Vector3))
		_check(got == case[3], "%s : %s" % [case[0], "refusé" if got else "accepté"])


func _test_step_sounds() -> void:
	var surface := Surface.new()
	surface.setup(_data)
	for b: Dictionary in _houses():
		var way := _way(b)
		# Bas et haut des caisses, pan, faîte.
		for p: Vector3 in [way[1].lerp(way[2], 0.2), way[2], way[4], way[6]]:
			p.y = surface.ground.ground_y(p.x, p.z, p.y)
			var got: String = surface.at(p)
			_check(got == "wood", "%s : pas « %s » en %s" % [b.kind, got, p])


## Quand la case du point demandé n'est pas praticable, le chemin finit tout de même dessus.
func _test_path_end() -> void:
	var nav := NavGrid.new()
	nav.setup(_data)
	var reached := _data.walk_field() # un départ relié au reste de l'île : au pied d'un arbre, une case libre peut n'avoir aucune issue
	for b: Dictionary in _data.buildings:
		if not b.has("crates"):
			continue
		var way := _way(b)
		var to := Vector2(way[0].x, way[0].z)
		var from := nav.data.cell_pos(nav.nearest_walkable(to + (to - Vector2(b.pos.x, b.pos.z)) * 2.0, reached))
		var path := nav.path(from, to)
		_check(not path.is_empty() and path[-1].distance_to(to) < 0.1,
				"chemin fini à côté de %s : %s" % [to, path.slice(-1)])


## Aucun décor dans les caisses ni devant leur pied.
func _test_clear_of_decor() -> void:
	for b: Dictionary in _data.buildings:
		if not b.has("crates"):
			continue
		for o: Dictionary in _data.buildings:
			if not BuildingPlan.is_prop(o.kind) or o.pos.distance_to(b.pos) > 20.0:
				continue
			var p: Vector3 = _xf(b).affine_inverse() * o.pos
			_check(not CratePlan.ground(b).has_point(Vector2(p.x, p.z)), "%s dans les caisses en %s" % [o.kind, o.pos])


## Un bot monte au faîte rejoindre un joueur, puis redescend ; il le poursuit de lui-même.
func _test_climbing_bots() -> void:
	for b: Dictionary in _houses():
		var sim := _clear_sim(1)
		var man := sim.fighters[0]
		var bot := sim.fighters[1]
		man.hp = 100000.0
		bot.weapons = ["sword", ""]
		var way := _way(b)
		var start := way[0] + _xf(b).basis * Vector3(0, 0, -5.0)
		start.y = sim.ground.ground_y(start.x, start.z)
		var goal := way[-1]
		bot.pos = start
		man.pos = goal
		# Il reste dans les parages, sans occuper la place : loin de tous, le bot dormirait.
		man.pos = start + Vector3(20.0, 0, 0)
		var reached := _drive(bot, goal, 30.0)
		_check(reached, "%s : le bot ne monte pas (%s, but %s)" % [b.kind, bot.pos, goal])
		if not reached:
			continue
		_check(_drive(bot, start, 30.0), "%s : le bot ne redescend pas (%s)" % [b.kind, bot.pos])
		bot.pos = start
		var closest := INF
		for k in 600:
			bot.last_hurt_by = man.id
			bot.last_hurt_time = sim.time
			man.pos = goal
			man.hp = 100000.0
			_server.tick()
			closest = minf(closest, bot.pos.distance_to(goal))
		_check(closest < 3.0, "%s : le bot ne poursuit pas sur le toit (%.1f m)" % [b.kind, closest])


## Toutes les piles de trois îles : un bot venu de quelques mètres atteint le faîte.
func _test_every_pile() -> void:
	var first := _data
	for s in [1, 2, 3]:
		_data = first if s == _seed else IslandGenerator.generate(s)
		var sim := _clear_sim(1)
		var bot := sim.fighters[1]
		var tried := 0
		var failed := []
		for b: Dictionary in _data.buildings:
			if not b.has("crates"):
				continue
			var way := _way(b)
			var start := _start_near(sim, way[0])
			if start == Vector3.INF:
				failed.append("sans départ %s" % way[0])
				continue
			tried += 1
			sim.fighters[0].pos = start + Vector3(40.0, 0, 0)
			bot.pos = start
			bot.hp = 100000.0
			bot.stamina = 100.0
			if not _drive(bot, way[-1], 30.0):
				failed.append("%s arrêté en %s" % [_xf(b).affine_inverse() * way[0],
						_xf(b).affine_inverse() * bot.pos])
		_check(tried > 20 and failed.is_empty(), "île %d : %d piles sur %d non montées %s" % [
				s, failed.size(), tried, failed.slice(0, 4)])
	_data = first


## Un point libre à quelques mètres de l'approche, d'où un chemin existe ; INF sinon.
func _start_near(sim: MatchSim, approach: Vector3) -> Vector3:
	var to := Vector2(approach.x, approach.z)
	for reach: float in [7.0, 5.0, 10.0]:
		for k in 8:
			var at := to + Vector2.from_angle(k * TAU / 8.0) * reach
			if sim.ground.is_free(at.x, at.y) and _server.nav.homes.at(at.x, at.y).is_empty() \
					and not _server.nav.path(at, to).is_empty():
				return Vector3(at.x, sim.ground.ground_y(at.x, at.y), at.y)
	return Vector3.INF


## D'un côté à l'autre de chaque pile, les bots passent sans se coincer.
func _test_detour() -> void:
	var sim := _clear_sim(1)
	var man := sim.fighters[0]
	var bot := sim.fighters[1]
	var tried := 0
	var stuck := []
	for b: Dictionary in _data.buildings:
		if not b.has("crates"):
			continue
		var s := CratePlan.shape(b)
		var mid: float = (float(s.z0) + float(s.z1)) * 0.5
		var from := _xf(b) * Vector3(float(s.foot) - float(s.way) * 2.5, 0, mid)
		var to := _xf(b) * Vector3(float(s.end) + float(s.way) * 2.5, 0, mid)
		if not sim.ground.is_free(from.x, from.z) or not sim.ground.is_free(to.x, to.z):
			continue
		tried += 1
		from.y = sim.ground.ground_y(from.x, from.z)
		to.y = sim.ground.ground_y(to.x, to.z)
		man.pos = from + Vector3(0, 0, 25.0) # à portée de vue : le bot reste éveillé
		for way: Array in [[from, to], [to, from]]:
			# La grille mène à la case praticable la plus proche du but.
			var path := _server.nav.path(Vector2(way[0].x, way[0].z), Vector2(way[1].x, way[1].z))
			if path.is_empty():
				continue
			var goal := Vector3(path[-1].x, 0, path[-1].y)
			goal.y = sim.ground.ground_y(goal.x, goal.z)
			bot.pos = way[0]
			if not _drive(bot, goal, 30.0):
				stuck.append([_xf(b).affine_inverse() * way[0], _xf(b).affine_inverse() * goal,
						_xf(b).affine_inverse() * bot.pos, s.way])
	_check(tried > 5 and stuck.is_empty(), "%d piles, bots coincés : %s" % [tried, stuck.slice(0, 3)])


## Un joueur immobile sur les premières caisses (0,3 et 0,6 m) est touché par un bot à l'épée.
func _test_hit_on_pile() -> void:
	var first := _data
	for s in [1, 4]:
		_data = first if s == _seed else IslandGenerator.generate(s)
		var sim := _clear_sim(1)
		var man := sim.fighters[0]
		var bot := sim.fighters[1]
		var tried := 0
		var missed := []
		for b: Dictionary in _data.buildings:
			if not b.has("crates"):
				continue
			var way := _way(b)
			var start := _start_near(sim, way[0])
			if start == Vector3.INF:
				continue
			for high: float in [0.3, 0.6]:
				tried += 1
				var at := way[1].lerp(way[2], high / float(CratePlan.shape(b).top))
				at.y = sim.ground.ground_y(at.x, at.z, at.y)
				_server.bots.brains.erase(bot.id) # sans le chemin de l'essai précédent
				bot.pos = start
				bot.hp = 100000.0
				bot.stamina = 100.0
				bot.weapons = ["sword", ""]
				man.hp = 100000.0
				for k in 500:
					bot.last_hurt_by = man.id
					bot.last_hurt_time = sim.time
					man.pos = at
					_server.tick()
					if man.hp < 100000.0:
						break
				if man.hp >= 100000.0:
					missed.append("%.1f m en %s, bot en %s" % [high, b.pos, bot.pos])
		_check(tried > 40 and missed.is_empty(), "île %d : %d coups sur %d jamais portés %s" % [
				s, missed.size(), tried, missed.slice(0, 4)])
	_data = first


## Sur les premières caisses, au ras d'un flanc (à 1 cm près), un bot redescend et repart.
func _test_down_from_side() -> void:
	var first := _data
	_data = first if _seed == 4 else IslandGenerator.generate(4)
	var sim := _clear_sim(1)
	var man := sim.fighters[0]
	var bot := sim.fighters[1]
	var tried := 0
	var stuck := []
	for b: Dictionary in _data.buildings:
		if not b.has("crates") or Vector2(b.pos.x - 556.0, b.pos.z - 14.0).length() > 60.0:
			continue
		var s := CratePlan.shape(b)
		var way := _way(b)
		var goal := _start_near(sim, way[0])
		if goal == Vector3.INF:
			continue
		for z: float in [float(s.z0) - 0.01, float(s.z1) + 0.01, float(s.z0) + 0.01]:
			var from := _xf(b) * Vector3(float(s.foot) + float(s.way) * 0.7, 0, z)
			if not sim.ground.is_free(from.x, from.z):
				continue
			from.y = sim.ground.ground_y(from.x, from.z, way[1].y + 0.6)
			tried += 1
			man.pos = goal + Vector3(20.0, 0, 0)
			bot.pos = from
			if not _drive(bot, goal, 20.0):
				stuck.append("%s -> bloqué en %s" % [_xf(b).affine_inverse() * from,
						_xf(b).affine_inverse() * bot.pos])
	_check(tried > 0 and stuck.is_empty(), "%d descentes, bots coincés %s" % [tried, stuck.slice(0, 3)])
	_data = first


## Le vrai personnage : monte sans sauter, marche sur le toit, redescend ; monte en
## sautant ; saute du toit ; court et saute contre les piles sans rien traverser.
func _test_player() -> void:
	var view := IslandView.new()
	root.add_child(view)
	view.build(_data)
	for b: Dictionary in _houses():
		var sim := _arena_sim()
		var f := sim.fighters[0]
		var player := Player.new()
		player.local_control = false
		player.data = _data
		root.add_child(player)
		var way := _way(b)
		player.place(way[0] + Vector3.UP * 0.2, way[1])
		f.pos = player.global_position
		for i in 3:
			await physics_frame
		for leg: String in ["monte", "descend", "monte en sautant"]:
			var refused := await _follow(sim, player, way, leg.ends_with("sautant"))
			var want: Vector3 = way[-1]
			_check(player.global_position.distance_to(want) < 0.6,
					"%s : le joueur ne %s pas (%s, voulu %s)" % [b.kind, leg, player.global_position, want])
			_check(refused == 0, "%s : %d refus quand il %s" % [b.kind, refused, leg])
			way.reverse()
		# Il est au faîte : il court vers le pignon puis vers l'avant, et saute dans le vide.
		way.reverse()
		var basis := _xf(b).basis
		for aim: Vector3 in [basis.x, basis.z]:
			player.place(way[0] + Vector3.UP * 0.2, way[0] + aim)
			f.pos = player.global_position
			sim._footing.erase(f.id)
			var refused := await _sprint(sim, player, aim, 150, true)
			var ground := _data.height_at(player.global_position.x, player.global_position.z)
			_check(refused == 0, "%s : %d refus en sautant du toit" % [b.kind, refused])
			_check(player.global_position.y < ground + 1.0,
					"%s : la chute ne finit pas au sol (%s)" % [b.kind, player.global_position])
		way.reverse()
		# Contre la pile et la maison, de tous les côtés, en sautant.
		var s := CratePlan.shape(b)
		var centre := _xf(b) * Vector3((float(s.foot) + float(s.end)) * 0.5, 0, (float(s.z0) + float(s.z1)) * 0.5)
		for k in 8:
			var at := centre + Vector3(cos(k * TAU / 8.0), 0, sin(k * TAU / 8.0)) * 6.0
			if not sim.ground.is_free(at.x, at.z):
				continue
			at.y = sim.ground.ground_y(at.x, at.z) + 0.2
			player.place(at, Vector3(centre.x, at.y, centre.z))
			for i in 10:
				await physics_frame
			f.pos = player.global_position
			sim._footing.erase(f.id)
			sim._budget.erase(f.id)
			var refused := await _sprint(sim, player,
					Vector3(centre.x - at.x, 0, centre.z - at.z).normalized(), 150, true)
			_check(refused == 0, "%s : %d refus contre la pile (côté %d)" % [b.kind, refused, k])
		player.queue_free()
		await physics_frame
	view.queue_free()


func _follow(sim: MatchSim, player: Player, way: Array[Vector3], jumping: bool) -> int:
	var k := 1
	var idle := 0
	var refused := 0
	while k < way.size() and idle < 900:
		var to: Vector3 = way[k] - player.global_position
		if Vector2(to.x, to.z).length() < 0.25:
			k += 1
			continue
		var dir := Vector3(to.x, 0, to.z).normalized()
		player.set_intent(dir, jumping and idle % 30 == 0, false)
		await physics_frame
		idle += 1
		if idle % 3 == 0:
			refused += _claim(sim, player)
	player.set_intent(Vector3.ZERO, false, false)
	for i in 40:
		await physics_frame
		if i % 3 == 0:
			refused += _claim(sim, player)
	return refused


func _sprint(sim: MatchSim, player: Player, dir: Vector3, frames: int, jumping: bool) -> int:
	var refused := 0
	for i in frames:
		player.set_intent(dir, jumping and i % 40 == 20, true)
		await physics_frame
		if i % 3 == 2:
			refused += _claim(sim, player)
	return refused


func _claim(sim: MatchSim, player: Player) -> int:
	var f := sim.fighters[0]
	f.intent.has_claim = true
	f.intent.claim = player.global_position
	f.intent.run = true
	f.hp = 100.0
	sim.refused.clear()
	sim.step()
	if f.id in sim.refused:
		f.pos = player.global_position
		return 1
	return 0


## Toits à plusieurs ailes : sans fente ni marche infranchissable, et l'on passe d'une aile
## à l'autre par la noue, à pied (serveur d'accord) comme en bot, depuis les caisses.
func _test_wings() -> void:
	var view := IslandView.new()
	root.add_child(view)
	view.build(_data)
	var shapes := 0
	for b: Dictionary in _houses():
		var home := BuildingPlan.make(b)
		if home.wings.size() < 2:
			continue
		shapes += 1
		var xf := _xf(b)
		var sim := _arena_sim()
		var f := sim.fighters[0]
		var main := RoofPlan.slope(home, 0, -1.0)
		var room: Rect2 = home.wings[1].rect
		var x := room.get_center().x
		var tip := Vector3(x, 0.0, room.end.y - 0.6)
		tip.y = RoofPlan.top(home.roof, tip.x, tip.z)
		# Sans trou : partout sur chaque aile, un toit à peu près continu.
		for wing: Dictionary in home.wings:
			var r: Rect2 = (wing.rect as Rect2).grow(-0.05)
			for i in 30:
				for j in 30:
					var p := r.position + r.size * Vector2(i / 29.0, j / 29.0)
					var here := RoofPlan.top(home.roof, p.x, p.y)
					_check(not is_nan(here), "%s : trou dans le toit en %s" % [b.kind, p])
					var next := RoofPlan.top(home.roof, p.x + 0.1, p.y + 0.1)
					_check(is_nan(next) or absf(next - here) < 0.3,
							"%s : marche dans le toit en %s" % [b.kind, p])
		# Le vrai personnage : faîte principal, noue, bout de l'autre aile, puis retour.
		var way: Array[Vector3] = [xf * Vector3(0, main.ridge, main.mid),
				xf * Vector3(x, RoofPlan.top(home.roof, x, main.mid), main.mid), xf * tip]
		var player := Player.new()
		player.local_control = false
		player.data = _data
		root.add_child(player)
		player.place(way[0] + Vector3.UP * 0.2, way[1])
		f.pos = player.global_position
		for i in 3:
			await physics_frame
		for leg: String in ["aller", "retour"]:
			var refused := await _follow(sim, player, way, false)
			_check(player.global_position.distance_to(way[-1]) < 0.6, "%s : %s coincé en %s, voulu %s"
					% [b.kind, leg, xf.affine_inverse() * player.global_position, xf.affine_inverse() * way[-1]])
			_check(refused == 0, "%s : %d refus à l'%s" % [b.kind, refused, leg])
			way.reverse()
		player.queue_free()
		await physics_frame
		# Un bot, du sol au bout de l'autre aile, et retour.
		var arena := _clear_sim(1)
		var man := arena.fighters[0]
		var bot := arena.fighters[1]
		var start := _start_near(arena, _way(b)[0])
		_check(start != Vector3.INF, "%s : pas de départ pour le bot" % b.kind)
		if start == Vector3.INF:
			continue
		man.pos = start + Vector3(20.0, 0, 0)
		bot.pos = start
		_check(_drive(bot, xf * tip, 40.0), "%s : le bot n'atteint pas l'autre aile (%s)"
				% [b.kind, xf.affine_inverse() * bot.pos])
		_check(_drive(bot, start, 40.0), "%s : le bot ne redescend pas de l'autre aile (%s)"
				% [b.kind, xf.affine_inverse() * bot.pos])
	_check(shapes >= 2, "formes en L à caisses : %d" % shapes)
	view.queue_free()
