extends Node3D
## Poules, chiens, chats et linge dans les cours des villages. Affichage seul : ni collision, ni
## cible, ni message. Les places sortent du numéro de l'île, donc les mêmes chez tous ;
## les promenades sont propres à chaque écran. Valeurs : village_life_catalog.gd.

const IslandData := preload("res://src/world/island_data.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Obstacles := preload("res://src/game/obstacles.gd")
const Data := preload("res://src/view/village_life_catalog.gd")

const WIND := """shader_type spatial;
render_mode cull_disabled;
void vertex() {
	// COLOR.a : 0 à la corde, 1 au bas du linge.
	float sway = (1.0 - COLOR.a) * sin(TIME * 2.1 + VERTEX.x * 1.7 + NODE_POSITION_WORLD.x);
	VERTEX.z += sway * 0.22;
}
void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 1.0;
}
"""

const FOOT_HASH := 32.0     ## côté des cases où l'on range les bâtiments
const FOOT_REACH := 30.0    ## au-delà, un bâtiment ne gêne pas

var yards := PackedVector2Array()  ## places des basses-cours
var lines: Array[Vector3] = []     ## (x, z, angle) des cordes à linge
var animals: Array[Dictionary] = [] ## {node, kind (« hen », « dog », « cat »), home, at, goal, wait}

var _data: IslandData
var _client: RefCounted
var _player: Node3D
var _footprints := {} ## case (FOOT_HASH) -> Array des bâtiments qui peuvent la toucher
var _obstacles := Obstacles.new()
var _rng := RandomNumberGenerator.new()
var _walk := RandomNumberGenerator.new()


func setup(data: IslandData, client: RefCounted, player: Node3D, display: Dictionary) -> void:
	_data = data
	_obstacles.setup(data)
	_client = client
	_player = player
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_rng.seed = hash([data.seed_value, "cours"])
	for b in data.buildings:
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		var foot := {"at": Vector2(b.pos.x, b.pos.z), "inv": xf.affine_inverse(),
				"half": Vector2(b.size.x, b.size.z) * 0.5}
		for cx in range(floori((b.pos.x - FOOT_REACH) / FOOT_HASH), floori((b.pos.x + FOOT_REACH) / FOOT_HASH) + 1):
			for cz in range(floori((b.pos.z - FOOT_REACH) / FOOT_HASH), floori((b.pos.z + FOOT_REACH) / FOOT_HASH) + 1):
				_footprints.get_or_add(Vector2i(cx, cz), []).append(foot)
	# Les places sont tirées même si le profil ne les dessine pas.
	for index in data.villages.size():
		var houses := data.buildings.filter(func(b: Dictionary) -> bool: return b.get("village", -1) == index)
		if houses.is_empty():
			continue
		var tier: int = data.villages[index].tier
		var first := yards.size()
		for k in int(Data.HEN_YARDS[tier]):
			var p := _beside(houses, 1.5)
			if p != Vector2.INF:
				yards.append(p)
				for n in _rng.randi_range(Data.HENS[0], Data.HENS[1]):
					_add_animal(p, "hen", _rng.randi(), display.yard_animals)
		for k in int(Data.DOGS[tier]):
			var p := _beside(houses, 1.0)
			if p != Vector2.INF:
				_add_animal(p, "dog", _rng.randi(), display.yard_animals)
		for k in int(Data.LINES[tier]):
			# D'abord une par basse-cour, juste à côté ; les autres près d'une maison.
			var p := _near(yards[first + k]) if first + k < yards.size() else Vector2.INF
			if p == Vector2.INF:
				p = _beside(houses, Data.SPAN * 0.6)
			if p != Vector2.INF:
				lines.append(Vector3(p.x, p.y, _rng.randf() * TAU))
		for k in int(Data.CATS[tier]):
			var p := _beside(houses, 0.4)
			if p != Vector2.INF:
				_add_animal(p, "cat", _rng.randi(), display.yard_animals)
	if display.laundry:
		_hang_lines()


## Un point dégagé à côté d'une de ces maisons, Vector2.INF sinon.
func _beside(houses: Array, clear: float) -> Vector2:
	for attempt in 30:
		var b: Dictionary = houses[_rng.randi_range(0, houses.size() - 1)]
		var p := Vector2(b.pos.x, b.pos.z) + Vector2.from_angle(_rng.randf() * TAU) \
				* (maxf(b.size.x, b.size.z) * 0.5 + clear + _rng.randf_range(0.3, 2.5))
		if _free(p, clear) and _data.road_dist[_data.index_at(p.x, p.y)] > 2.0 \
				and _data.slope_at(p.x, p.y) < 0.15:
			return p
	return Vector2.INF


## Un point dégagé pour une corde à quelques pas de cette basse-cour, Vector2.INF sinon.
func _near(yard: Vector2) -> Vector2:
	for attempt in 16:
		var p := yard + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(2.0, 4.5)
		if _free(p, Data.SPAN * 0.6) and _data.road_dist[_data.index_at(p.x, p.y)] > 2.0:
			return p
	return Vector2.INF


func _free(p: Vector2, clear: float) -> bool:
	for f: Dictionary in _footprints.get(Vector2i((p / FOOT_HASH).floor()), []):
		if p.distance_squared_to(f.at) > FOOT_REACH * FOOT_REACH:
			continue
		var local: Vector3 = f.inv * Vector3(p.x, 0.0, p.y)
		if absf(local.x) < f.half.x + clear and absf(local.z) < f.half.y + clear:
			return false
	return true


func _ground(p: Vector2) -> Vector3:
	return Vector3(p.x, _data.height_at(p.x, p.y), p.y)


func _add_animal(home: Vector2, kind: String, pick: int, shown: bool) -> void:
	# Tiré même sans dessin : le profil ne doit pas déplacer les places suivantes.
	var at := home + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.0, 1.5)
	var turn := _rng.randf() * TAU
	if not shown:
		return
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	if kind == "cat":
		var coat: Color = Data.CAT_COLORS[pick % Data.CAT_COLORS.size()]
		mb.box(id, Vector3(-0.09, 0.14, -0.2), Vector3(0.09, 0.32, 0.2), coat)
		mb.box(id, Vector3(-0.08, 0.26, -0.34), Vector3(0.08, 0.41, -0.18), coat.lightened(0.08))
		for x: float in [-0.07, 0.03]:
			mb.box(id, Vector3(x, 0.41, -0.29), Vector3(x + 0.04, 0.48, -0.25), coat.darkened(0.2))
		mb.box(id, Vector3(-0.025, 0.28, 0.2), Vector3(0.025, 0.52, 0.25), coat)
		for x: float in [-0.085, 0.045]:
			for z: float in [-0.18, 0.13]:
				mb.box(id, Vector3(x, 0.0, z), Vector3(x + 0.04, 0.15, z + 0.04), coat.darkened(0.15))
	elif kind == "dog":
		var coat: Color = Data.DOG_COLORS[pick % Data.DOG_COLORS.size()]
		mb.box(id, Vector3(-0.15, 0.3, -0.35), Vector3(0.15, 0.6, 0.35), coat)
		mb.box(id, Vector3(-0.13, 0.5, -0.62), Vector3(0.13, 0.78, -0.32), coat.lightened(0.1))
		mb.box(id, Vector3(-0.07, 0.52, -0.76), Vector3(0.07, 0.62, -0.6), coat.darkened(0.5))
		mb.box(id, Vector3(-0.04, 0.5, 0.34), Vector3(0.04, 0.82, 0.42), coat)
		for x: float in [-0.14, 0.06]:
			for z: float in [-0.32, 0.24]:
				mb.box(id, Vector3(x, 0.0, z), Vector3(x + 0.08, 0.32, z + 0.08), coat.darkened(0.2))
	else:
		var coat: Color = Data.HEN_COLORS[pick % Data.HEN_COLORS.size()]
		mb.box(id, Vector3(-0.1, 0.14, -0.14), Vector3(0.1, 0.34, 0.16), coat)
		mb.box(id, Vector3(-0.06, 0.3, -0.22), Vector3(0.06, 0.48, -0.1), coat)
		mb.box(id, Vector3(-0.025, 0.36, -0.28), Vector3(0.025, 0.4, -0.22), Color(0.95, 0.66, 0.1))
		mb.box(id, Vector3(-0.015, 0.48, -0.2), Vector3(0.015, 0.54, -0.12), Color(0.8, 0.12, 0.1))
		mb.box(id, Vector3(-0.07, 0.26, 0.14), Vector3(0.07, 0.44, 0.22), coat.darkened(0.2))
		for x: float in [-0.06, 0.03]:
			mb.box(id, Vector3(x, 0.0, -0.02), Vector3(x + 0.03, 0.15, 0.02), Color(0.9, 0.6, 0.1))
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.roughness = 1.0
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(material)
	node.position = _ground(at)
	node.rotation.y = turn
	node.visibility_range_end = Data.SEEN
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	animals.append({"node": node, "kind": kind, "home": home, "at": at, "goal": at, "wait": 0.0})


func _hang_lines() -> void:
	var wind := Shader.new()
	wind.code = WIND
	var cloth := ShaderMaterial.new()
	cloth.shader = wind
	var wood := StandardMaterial3D.new()
	wood.vertex_color_use_as_albedo = true
	wood.roughness = 1.0
	var half := Data.SPAN * 0.5
	for k in lines.size():
		var line := lines[k]
		var origin := _ground(Vector2(line.x, line.y))
		var posts := MeshBuilder.new()
		var id := Transform3D.IDENTITY
		for x: float in [-half, half]:
			posts.box(id, Vector3(x - 0.05, -0.5, -0.05), Vector3(x + 0.05, Data.ROPE + 0.05, 0.05), Color(0.36, 0.25, 0.15))
		posts.box(id, Vector3(-half, Data.ROPE - 0.012, -0.012), Vector3(half, Data.ROPE + 0.012, 0.012), Color(0.75, 0.68, 0.5))
		var washing := MeshBuilder.new()
		var x := -half + 0.3
		var n := 0
		while x < half - 0.75:
			var color: Color = Data.CLOTHS[(k + n) % Data.CLOTHS.size()]
			var low := Data.ROPE - Data.DROP + 0.12 * (n % 2)
			var top_color := Color(color, 1.0)
			var low_color := Color(color, 0.0)
			washing.quad(Vector3(x, low, 0), Vector3(x + 0.5, low, 0), Vector3(x + 0.5, Data.ROPE, 0),
					Vector3(x, Data.ROPE, 0), top_color)
			# Le bas du linge (alpha 0) est celui que le vent pousse.
			for i in range(washing.colors.size() - 6, washing.colors.size()):
				if washing.verts[i].y < Data.ROPE - 0.01:
					washing.colors[i] = low_color
			x += 0.72
			n += 1
		for pair: Array in [[posts, wood], [washing, cloth]]:
			var node := MeshInstance3D.new()
			node.mesh = (pair[0] as MeshBuilder).mesh(pair[1])
			node.position = origin
			node.rotation.y = line.z
			node.visibility_range_end = Data.SEEN
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(node)


func _process(delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		update(delta, camera.global_position)


## Une image : seules les bêtes proches de la caméra bougent.
func update(delta: float, eye: Vector3) -> void:
	var near := Vector2(eye.x, eye.z)
	var passers := PackedVector3Array()
	var gathered := false
	for a in animals:
		if near.distance_squared_to(a.home) > Data.ACTIVE * Data.ACTIVE:
			continue
		if not gathered:
			gathered = true
			if _player != null:
				passers.append(_player.global_position)
			if _client != null:
				passers.append_array(_client.bodies())
		var at: Vector2 = a.at
		# Les poules et les chats fuient qui approche ; les chiens restent.
		var speed := Data.DOG_WALK
		var flee := 0.0
		var run := 0.0
		if a.kind == "hen":
			speed = Data.HEN_WALK
			flee = Data.FLEE
			run = Data.HEN_RUN
		elif a.kind == "cat":
			speed = Data.CAT_WALK
			flee = Data.CAT_FLEE
			run = Data.CAT_RUN
		var scare := Vector2.INF
		if flee > 0.0:
			for p in passers:
				if at.distance_squared_to(Vector2(p.x, p.z)) < flee * flee:
					scare = Vector2(p.x, p.z)
		if scare != Vector2.INF:
			speed = run
			a.goal = at + scare.direction_to(at) * 2.0
			a.wait = 0.0
		else:
			a.wait -= delta
			# Après un long détour sans arriver (but dans un tronc), elle change d'idée.
			if (at.distance_to(a.goal) < 0.05 and a.wait <= 0.0) or a.wait < -Data.GIVE_UP:
				a.wait = _walk.randf_range(1.0, 6.0)
				a.goal = a.home + Vector2.from_angle(_walk.randf() * TAU) * _walk.randf() * Data.ROAM
		var next := at.move_toward(a.goal, speed * delta)
		if next != at: # elle contourne les troncs, les rochers et le décor
			next = _obstacles.deflect(at, next, -Obstacles.BODY * 0.5)
		if next.is_equal_approx(at):
			continue
		if not _free(next, 0.2): # un mur : elle s'arrête là
			a.goal = at
			continue
		a.at = next
		var node: MeshInstance3D = a.node
		node.position = _ground(next)
		node.rotation.y = atan2(at.x - next.x, at.y - next.y)
