extends SceneTree
## La zone rouge dit vrai : pour chaque attaque de boss, ce qui est dessiné au sol ne bouge
## plus, et les coups tombent exactement dedans.
## godot --headless --path . -s tests/zones_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Rules := preload("res://src/game/rules.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const Cast := preload("res://src/creatures/boss_moves.gd")
const ZoneMarks := preload("res://src/view/zone_marks.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const SLACK := 0.12  ## les cercles sont dessinés en 32 côtés
const STEP := 0.7    ## pas des points essayés (m)
const PERCH := 4.5   ## m : sur un toit

var _errors := ErrorCounter.new()
var _failures := 0
var _checks := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	var server := MatchServer.new()
	server.start(IslandGenerator.generate(1), 1, 2)
	_all(server)
	_leaps(server.sim)
	_check(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ zones_test : %d vérifications, %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : ", message)


func _all(server: MatchServer) -> void:
	var sim := server.sim
	ZoneMarks.ground = sim.data.height_at
	var victim := sim.fighters[0]
	var tried := {}
	for kind: String in Catalog.KINDS:
		var stats: Dictionary = Catalog.KINDS[kind]
		if not stats.has("moves"):
			continue
		# Un terrain en pente, hors des maisons, pour chaque boss.
		var at := _slope(sim)
		var boss: RefCounted = sim.population.add(sim, kind, at, 990000 + tried.size(), -1)
		for key: String in stats.moves:
			tried[key] = true
			_one(sim, boss, victim, key)
		boss.alive = false
	for key: String in Moves.MOVES: # et celles que rien ne liste (envol du dragon)
		if not tried.has(key):
			var boss: RefCounted = sim.population.add(sim, "troll", _slope(sim), 999000, -1)
			_one(sim, boss, victim, key)
			boss.alive = false


## Un bond vise sa cible jusque sur un toit. Celui d'un boss tenu dans son repaire part d'assez près pour servir encore.
func _leaps(sim: RefCounted) -> void:
	var victim: RefCounted = sim.fighters[0]
	var seen := 0
	for kind: String in Catalog.KINDS:
		var stats: Dictionary = Catalog.KINDS[kind]
		for key: String in Catalog.moves_of(stats):
			var move: Dictionary = Moves.MOVES[key]
			if move.get("effect", "") != "leap":
				continue
			seen += 1
			if stats.get("penned", false):
				_check(float(move.near) <= float(stats.arena) + float(move.radius) - 2.0, "%s : %s ne trouve jamais personne à portée" % [kind, key])
				continue
			var boss: RefCounted = sim.population.add(sim, kind, _slope(sim), 998000, -1)
			_put(sim, victim, Vector2(boss.pos.x + 8.0, boss.pos.z))
			victim.pos.y += PERCH
			_check(Cast.inside(Cast.zones_for(sim, boss, move, victim, Vector2.RIGHT)[0], victim.pos), "%s : %s n'atteint pas qui est perché" % [kind, key])
			boss.alive = false
	_check(seen > 5, "presque aucun bond essayé (%d)" % seen)


func _slope(sim: RefCounted) -> Vector2:
	for k in 4000:
		var p := Vector2.from_angle(k * 0.37) * (150.0 + k * 0.1)
		var slope: float = sim.data.slope_at(p.x, p.y)
		if slope > 0.12 and slope < 0.2 and sim.data.height_at(p.x, p.y) > 3.0 \
				and sim.ground.is_free(p.x, p.y) and sim.ground.homes.at(p.x, p.y).is_empty():
			return p
	return Vector2(150, 0)


func _one(sim: RefCounted, boss: RefCounted, victim: RefCounted, key: String) -> void:
	var move: Dictionary = Moves.MOVES[key]
	boss.boss.erase("cast")
	boss.boss.erase("asleep")
	boss.boss.erase("risen")
	victim.alive = true
	_put(sim, victim, Vector2(boss.pos.x + 4.0, boss.pos.z + 1.0))
	boss.foe = victim.id
	sim.events.clear()
	Cast._start(sim, boss, key)
	if not boss.boss.has("cast"):
		_check(false, key + " : pas lancée")
		return
	var cast: Dictionary = boss.boss.cast
	var shown: Array = []
	for e: Dictionary in sim.events:
		if e.t == "warn":
			shown = e.zones.duplicate(true) # ce que reçoit le client
	_check(shown.size() == cast.zones.size(), key + " : annonce incomplète")
	if move.shape == "":
		return
	_check(shown.size() > 0, key + " : sans zone")
	# Pendant l'élan, la cible file et le boss est bousculé : rien ne bouge.
	var view := ZoneMarks.new()
	root.add_child(view)
	view.show_zones(key, shown, 1.0)
	var roots: Array = view._zones.map(func(z: Dictionary) -> Transform3D: return z.root.transform)
	_put(sim, victim, Vector2(boss.pos.x - 9.0, boss.pos.z + 7.0))
	boss.pos += Vector3(0.6, 0, -0.6)
	boss.heading += 2.0
	view._process(0.5)
	_check(cast.zones == shown, key + " : la zone a bougé")
	for i in view._zones.size():
		_check(view._zones[i].root.transform == roots[i], key + " : le dessin a bougé")
	# Zone par zone : touché si et seulement si le dessin est sous les pieds.
	var tried := 0
	var wrong := ""
	for i in cast.zones.size():
		var zone: Dictionary = cast.zones[i]
		var painted := _painted(view._zones[i], zone)
		var reach: float = maxf(zone.radius, zone.length) + 1.5
		var alone := {"key": key, "at": sim.time - 100.0, "zones": [zone], "dir": cast.dir, "struck": {}, "done": {}}
		var x := -reach
		while x <= reach:
			var z := -reach
			while z <= reach:
				var p := Vector2(zone.pos.x + x, zone.pos.z + z)
				z += STEP
				var gap := _painted_gap(painted, zone, p)
				if gap > 0.001 and gap <= Cast.MARGIN + SLACK:
					continue # au bord : le corps dépasse dans la zone ou presque
				if gap <= 0.001 and [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN].any(
						func(way: Vector2) -> bool: return _painted_gap(painted, zone, p + way * 0.03) > 0.001):
					continue # sur le trait
				if move.get("sight", false) and not sim.ground.is_free(p.x, p.y):
					continue # dans un tronc ou un rocher : personne n'y est
				_put(sim, victim, p)
				if move.get("sight", false):
					alone["from"] = victim.pos # les murs sont jugés ailleurs
				victim.hp = 1e9
				victim.roll_left = 0.0
				alone.struck = {}
				alone.done = {}
				sim._damage.clear()
				Cast._strike(sim, boss, alone)
				var hit: bool = alone.struck.has(victim.id)
				tried += 1
				if hit != (gap <= 0.001) and wrong == "":
					wrong = "zone %d, en %s : touché %s, dessin à %.2f m" % [i, Vector2(x, z), hit, gap]
			x += STEP
	_check(wrong == "" and tried > 0, "%s : %s" % [key, wrong])
	view.free()


func _put(sim: RefCounted, f: RefCounted, p: Vector2) -> void:
	f.pos = Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)


## Les triangles rouges de cette zone, vus de dessus : la nappe place chaque sommet d'après son
## UV, comme shaders/zone.gdshader.
func _painted(entry: Dictionary, zone: Dictionary) -> PackedVector2Array:
	var found := PackedVector2Array()
	var xf: Transform3D = entry.root.transform
	var sheet: MeshInstance3D = entry.root.get_child(0)
	var arrays := sheet.mesh.surface_get_arrays(0)
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	for k: int in arrays[Mesh.ARRAY_INDEX]:
		var w := xf * ZoneMarks._spot(zone, zone.shape == "line", uvs[k])
		found.append(Vector2(w.x, w.z))
	var near: MeshInstance3D = entry.root.get_node_or_null("near_disk")
	if near != null: # le petit disque d'un cône
		var disk: Dictionary = near.get_meta("zone")
		var around := near.mesh.surface_get_arrays(0)
		var spots: PackedVector2Array = around[Mesh.ARRAY_TEX_UV]
		for k: int in around[Mesh.ARRAY_INDEX]:
			var w := xf * ZoneMarks._spot(disk, false, spots[k])
			found.append(Vector2(w.x, w.z))
	return found


## Comme _gap, moins les abris d'une marée, que le shader n'allume pas en rouge.
func _painted_gap(triangles: PackedVector2Array, zone: Dictionary, p: Vector2) -> float:
	var gap := _gap(triangles, p)
	for hole: Vector3 in zone.get("holes", []):
		gap = maxf(gap, float(zone.hole) - p.distance_to(Vector2(hole.x, hole.z)))
	return gap


## Distance au dessin, 0 dedans.
func _gap(triangles: PackedVector2Array, p: Vector2) -> float:
	var best := INF
	for k in range(0, triangles.size(), 3):
		var a := triangles[k]
		var b := triangles[k + 1]
		var c := triangles[k + 2]
		if a.distance_squared_to(p) > 36.0 and b.distance_squared_to(p) > 36.0:
			continue
		if absf((b - a).cross(c - a)) > 0.0001 and Geometry2D.point_is_inside_triangle(p, a, b, c):
			return 0.0
		for side: Array in [[a, b], [b, c], [c, a]]:
			best = minf(best, p.distance_to(Geometry2D.get_closest_point_to_segment(p, side[0], side[1])))
	return best
