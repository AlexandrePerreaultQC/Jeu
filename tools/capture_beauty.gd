extends SceneTree
## Tournée de beauté : images prises dans le vrai jeu (scène principale, HUD et caméra
## du joueur), aux mêmes endroits d'une version à l'autre, avec le coût de chaque vue.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --fixed-fps 30 --path . -s tools/capture_beauty.gd -- \
##     --seed=1 --out=captures/beaute [--only=plage,foret] [--mesure=60]

const Homes := preload("res://src/world/homes.gd")
const Weather := preload("res://src/world/weather.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const CreatureDirector := preload("res://src/creatures/creature_director.gd")

const CLEAR := {"rain": 0.0, "fog": 0.0, "cloud": 0.25, "kind": "clair"}

var _out := "captures/beaute"
var _seed := 1
var _only := PackedStringArray()
var _measure := 0 ## images chronométrées par vue (0 : pas de mesure)
var _main: Node
var _sim: RefCounted
var _data: RefCounted
var _me: RefCounted


func _initialize() -> void:
	_run()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--seed="):
			_seed = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",")
		elif arg.begins_with("--mesure="):
			_measure = arg.get_slice("=", 1).to_int()
	DirAccess.make_dir_recursive_absolute(_out)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_main = load("res://src/main.tscn").instantiate()
	_main.match_mode = "solo"
	root.add_child(_main)
	await _loaded()
	_main._rng.seed = 100 + _seed # même départ et même partie à chaque lancement
	_main.new_island(_seed)
	await _loaded()
	_sim = _main.server.sim
	_data = _main.data
	_me = _sim.fighters[0]
	_sim.tick = 2000
	_sim.time = 100.0
	# Les bots et les bêtes attendent : personne ne traverse l'image par hasard.
	_main.server.bots = _StillBots.new()
	_main.server.creatures = _StillBeasts.new()
	for f in _sim.fighters:
		if f != _me:
			f.pos = Vector3(900.0, maxf(_data.height_at(900.0, 900.0), 0.0), 900.0)

	await _tour()
	quit()


class _StillBots extends BotDirector:
	func update() -> void:
		pass


class _StillBeasts extends CreatureDirector:
	func update() -> void:
		pass


func _tour() -> void:
	var spawn: Vector3 = _data.spawns[7]
	var inward := Vector3(-spawn.x, 0, -spawn.z).normalized()
	await _view("plage", spawn, inward)
	await _view("plage_cote", spawn, inward.rotated(Vector3.UP, 1.35))

	if not _data.bridges.is_empty():
		var bridge: Dictionary = _data.bridges[0]
		var along := Basis(Vector3.UP, bridge.rot) * Vector3.RIGHT
		var from: Vector3 = bridge.pos - along * (bridge.length * 0.5 + 9.0)
		from += along.rotated(Vector3.UP, PI * 0.5) * 4.0
		await _view("riviere_pont", _ground(from), (bridge.pos - from), -0.2)

	await _view("foret", _forest(), Vector3(0.7, 0, -0.7))

	var peak := _peak()
	var toward := Vector3(peak.x, 0, peak.z).normalized()
	var foot := peak + toward * 130.0
	await _view("montagne", _ground(foot), peak - foot, 0.02)
	var slope := peak + toward * 40.0
	await _view("montagne_haut", _ground(slope), peak - slope, -0.08)

	for tier in [1, 2, 3]:
		var v: Dictionary = _data.villages.filter(func(x: Dictionary) -> bool: return x.tier == tier)[0]
		var centre := Vector3(v.pos.x, v.y, v.pos.y)
		var out := Vector3(v.pos.x, 0, v.pos.y).normalized()
		var from: Vector3 = centre + out * (v.radius * 0.85)
		await _view("village%d" % tier, _free_near(from), centre - from, -0.12)

	var homes := Homes.new()
	homes.setup(_data)
	for home: Dictionary in homes.list:
		if _data.buildings[home.index].kind != "house":
			continue
		var xf: Transform3D = home.xf
		var at: Vector3 = xf * Vector3(0.0, 0.35, home.half.y - 1.0)
		await _view("interieur", at, -xf.basis.z + xf.basis.x * 0.25, -0.35, {}, true)
		break

	await _combat()
	await _animals()
	await _horse()

	var tier2: Dictionary = _data.villages.filter(func(x: Dictionary) -> bool: return x.tier == 2)[0]
	var square := Vector3(tier2.pos.x, tier2.y, tier2.pos.y)
	var edge: Vector3 = square + Vector3(square.x, 0, square.z).normalized() * (tier2.radius + 14.0)
	var spot := _free_near(edge)
	await _view("crepuscule", spot, square - spot, -0.08, {"hour": Weather.DUSK})
	await _view("nuit", spot, square - spot, -0.12, {"hour": 0.5})
	await _view("pluie", spot, square - spot, -0.12, {"hour": 11.0, "rain": 1.0, "cloud": 1.0, "fog": 0.15})
	await _view("brouillard", spot, square - spot, -0.12, {"hour": 8.0, "fog": 0.8, "cloud": 0.6})
	# Le château en dernier : l'ouverture des portes fait avancer la brume.
	var y: float = _data.castle_y
	await _view("chateau", _ground(Vector3(14, 0, 95)), Vector3(-0.15, 0, -1), 0.12)
	_sim.gate_time = 0.0
	_main._view.open_gates()
	await _view("chateau_cour", Vector3(8, y + 0.1, 34), Vector3(-0.25, 0, -1), 0.05)

	# La brume de la zone : le joueur est dehors.
	_sim.mist.radius = Vector2(spot.x, spot.z).length() - 30.0
	await _view("brume_zone", spot, square - spot, -0.12)


func _combat() -> void:
	if not _wanted("combat"):
		return
	var spot := _flat(0.3)
	var ahead := Vector3(-spot.x, 0, -spot.z).normalized()
	var side := ahead.cross(Vector3.UP)
	_put(spot, ahead)
	_me.weapons[0] = "sword"
	_me.weapons[1] = "bow"
	_me.arrows = 14
	_me.armor = 1
	_me.shield = 1
	_me.supplies = {"bandage": 2, "food": 1, "potion": 1}
	var kit := [["axe", 2, 2.6, -0.8], ["spear", 0, 4.5, 2.2], ["sword", 3, 8.0, -2.5]]
	for k in kit.size():
		var foe: RefCounted = _sim.fighters[k + 1]
		foe.weapons[0] = kit[k][0]
		foe.armor = kit[k][1]
		foe.pos = _ground(spot + ahead * kit[k][2] + side * kit[k][3])
		foe.heading = atan2(ahead.x, ahead.z)
	await _view("combat", spot, ahead, -0.16)
	for k in kit.size():
		_sim.fighters[k + 1].pos = Vector3(900.0, 0.0, 900.0)


func _animals() -> void:
	for kind: String in ["deer", "bear", "militia"]:
		var shot := "animal_" + kind
		if not _wanted(shot):
			continue
		var spot := _flat(0.35 if kind == "bear" else 0.18)
		var ahead := Vector3(-spot.x, 0, -spot.z).normalized()
		var side := ahead.cross(Vector3.UP)
		var made: Array = []
		for k in 3:
			var at := spot + ahead * (5.0 + k * 2.6) + side * (k - 1) * 2.6
			var c: RefCounted = _sim.population._add(_sim, kind, Vector2(at.x, at.z), 950 + k, -1)
			c.heading = 0.8 + k
			made.append(c)
		await _view(shot, spot, ahead, -0.18)
		for c in made:
			c.alive = false
			_sim.population._cells[c.cell].erase(c)


func _horse() -> void:
	if not _wanted("cheval"):
		return
	var spot := _flat(0.5)
	var ahead := Vector3(-spot.x, 0, -spot.z).normalized()
	_put(spot, ahead)
	var mine: RefCounted = _sim.population._add(_sim, "horse",
			Vector2(spot.x + 1.4, spot.z), 970, -1)
	mine.pos = _ground(spot + Vector3(1.4, 0, 0))
	await _frames(10)
	_main.client.send_action("mount", 0)
	await _frames(30)
	await _view("cheval", _me.pos, ahead, -0.16, {}, false, false)
	_main.client.send_action("mount", 0)
	await _frames(20)


# --- Lieux ------------------------------------------------------------------

func _ground(p: Vector3) -> Vector3:
	return Vector3(p.x, maxf(_sim.ground.ground_y(p.x, p.z), -1.0), p.z)


func _free_near(p: Vector3) -> Vector3:
	for ring in 30:
		for step in 12:
			var q := p + Vector3(cos(step * TAU / 12.0), 0, sin(step * TAU / 12.0)) * ring
			if _data.blocked[_data.index_at(q.x, q.z)] == 0:
				return _ground(q)
	return _ground(p)


func _forest() -> Vector3:
	var cells := {}
	var best := Vector2i.ZERO
	for t in _data.trees:
		if t.kind == "oak" or t.kind == "pine":
			var key := Vector2i(floori(t.pos.x / 30.0), floori(t.pos.z / 30.0))
			cells[key] = int(cells.get(key, 0)) + 1
			if cells[key] > int(cells.get(best, 0)):
				best = key
	return _free_near(Vector3((best.x + 0.5) * 30.0, 0, (best.y + 0.5) * 30.0))


func _peak() -> Vector3:
	var best := 0
	for i in _data.heights.size():
		if _data.heights[i] > _data.heights[best]:
			best = i
	var at: Vector2 = _data.cell_pos(best)
	return Vector3(at.x, _data.heights[best], at.y)


## Un pré plat et dégagé ; depth : 0 près de la côte, 1 près du centre.
func _flat(depth: float) -> Vector3:
	for i in range(0, _data.N * _data.N, 13):
		var p: Vector2 = _data.cell_pos(i)
		if absf(_data.inland[i] - depth) > 0.06 or p.length() < 160.0 or _data.heights[i] < 4.0 \
				or _data.heights[i] > 45.0 or _data.river_dist[i] < 25.0 or _data.road_dist[i] < 8.0:
			continue
		var ok := true
		for k in 12:
			for d: float in [6.0, 14.0, 22.0]:
				var q := p + Vector2.from_angle(k * TAU / 12.0) * d
				ok = ok and _data.blocked[_data.index_at(q.x, q.y)] == 0 \
						and absf(_data.height_at(q.x, q.y) - _data.heights[i]) < 2.5
		for t in _data.trees:
			ok = ok and Vector2(t.pos.x - p.x, t.pos.z - p.y).length() > 13.0
		if ok:
			return _ground(Vector3(p.x, 0, p.y))
	return _data.spawns[0]


# --- Prise de vue -----------------------------------------------------------

func _put(spot: Vector3, ahead: Vector3) -> void:
	var player: Node3D = _main.player
	ahead.y = 0.0
	ahead = ahead.normalized()
	player.place(spot + Vector3.UP * 0.1, spot + ahead * 10.0)
	_me.pos = spot
	_me.heading = atan2(-ahead.x, -ahead.z)


func _view(shot: String, spot: Vector3, ahead: Vector3, pitch := -0.14, sky := {},
		indoors := false, move := true) -> void:
	if not _wanted(shot):
		return
	if move:
		_put(spot, ahead)
	var player: Node3D = _main.player
	ahead.y = 0.0
	ahead = ahead.normalized()
	player._yaw.rotation.y = atan2(-ahead.x, -ahead.z) - player.rotation.y
	player._pitch.rotation.x = pitch
	player._distance = 2.6 if indoors else 5.0
	player._arm.spring_length = player._distance
	var state := CLEAR.duplicate()
	state.hour = 11.0
	state.merge(sky, true)
	state.night = Weather.night_at_hour(state.hour)
	_main._ambience.freeze(state)
	for k in 24: # seules les dernières images sont dessinées (--fixed-fps obligatoire)
		RenderingServer.render_loop_enabled = k >= 18
		_me.hp = 100.0
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/ile%d_%s.png" % [_out, _seed, shot])
	var calls := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	var triangles := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	var line := "vue %s : appels %d, triangles %d" % [shot, calls, triangles]
	if _measure > 0:
		var times := PackedFloat64Array()
		var last := Time.get_ticks_usec()
		for k in _measure:
			_me.hp = 100.0
			await process_frame
			var now := Time.get_ticks_usec()
			times.append((now - last) / 1000.0)
			last = now
		times.sort()
		@warning_ignore("integer_division")
		line += ", image médiane %.1f ms" % times[times.size() / 2]
	print(line)


func _wanted(shot: String) -> bool:
	return _only.is_empty() or shot in _only


func _frames(count: int) -> void:
	for k in count:
		_me.hp = 100.0
		await process_frame


func _loaded() -> void:
	await process_frame
	while _main._thread != null or _main.player == null:
		await process_frame
	for k in 5:
		await process_frame
