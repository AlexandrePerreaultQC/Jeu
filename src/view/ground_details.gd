extends Node3D
## Petits objets du sol (cailloux, coquillages, touffes, fleurs) autour du joueur, pour
## donner de l'échelle. Affichage seul : faits au fil de la marche, sans collision. Le même
## morceau d'île donne toujours les mêmes objets. Réglages : ground_style.gd.

const IslandData := preload("res://src/world/island_data.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Style := preload("res://src/world/ground_style.gd")

const MOVE_STEP := 6.0 ## mètres marchés avant de chercher les morceaux à faire

var _data: IslandData
var _material: Material
var _extras := true           ## entrées « extra » de Style.DETAILS
var _ground_at: Callable     ## case de la grille -> couleur du sol, sa sorte dans l'alpha (Style.KIND_*)
var _lawn: ArrayMesh         ## une touffe d'herbe rase, ou null
var _patches := FastNoiseLite.new()
var _chunks := {}            ## Vector2i -> Node3D, ou null s'il n'y a rien
var _wanted: Array[Vector2i] = []
var _last := Vector3.INF


## lawn : matière de l'herbe rase ; null, il n'y en a pas.
func setup(data: IslandData, material: Material, ground_at: Callable, extras := true,
		lawn: Material = null) -> void:
	_extras = extras
	_data = data
	_material = material
	_ground_at = ground_at
	_lawn = _lawn_mesh(lawn) if lawn != null else null
	_patches.seed = data.seed_value
	_patches.frequency = 1.0 / (float(Style.LAWN.patch) * 2.0)


## À chaque image ; un seul morceau est fait à la fois, pour éviter les à-coups.
func update(viewer: Vector3) -> void:
	if viewer.distance_squared_to(_last) > MOVE_STEP * MOVE_STEP:
		_last = viewer
		_plan(Vector2(viewer.x, viewer.z))
	if not _wanted.is_empty():
		var key: Vector2i = _wanted.pop_back()
		_chunks[key] = _make(key)


## Les morceaux à portée, les plus proches en fin de liste ; les lointains sont retirés.
func _plan(at: Vector2) -> void:
	var half := Style.DETAIL_CHUNK * 0.5
	var reach := Style.DETAIL_RANGE + Style.DETAIL_CHUNK
	_wanted.clear()
	var centre := Vector2i((at / Style.DETAIL_CHUNK).floor())
	var span := ceili(reach / Style.DETAIL_CHUNK)
	for dz in range(-span, span + 1):
		for dx in range(-span, span + 1):
			var key := centre + Vector2i(dx, dz)
			if not _chunks.has(key) and _centre(key).distance_to(at) < Style.DETAIL_RANGE + half:
				_wanted.append(key)
	_wanted.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
			return _centre(a).distance_squared_to(at) > _centre(b).distance_squared_to(at))
	for key: Vector2i in _chunks.keys():
		if _centre(key).distance_to(at) > reach + half:
			if _chunks[key] != null:
				_chunks[key].queue_free()
			_chunks.erase(key)


static func _centre(key: Vector2i) -> Vector2:
	return (Vector2(key) + Vector2(0.5, 0.5)) * Style.DETAIL_CHUNK


func _make(key: Vector2i) -> Node3D:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector3i(_data.seed_value, key.x, key.y))
	var side := Style.DETAIL_CHUNK
	var corner := Vector2(key) * side
	var middle := _centre(key)
	var origin := Vector3(middle.x, _data.height_at(middle.x, middle.y), middle.y)
	var mb := MeshBuilder.new()
	for entry: Dictionary in Style.DETAILS:
		if entry.get("extra", false) and not _extras:
			continue
		for n in int(side * side / float(entry.every)):
			var heart := corner + Vector2(rng.randf(), rng.randf()) * side
			for k in int(entry.get("cluster", 1)):
				var p := heart
				if entry.has("cluster"):
					p += Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * float(entry.spread)
				_place(mb, entry, p, origin, rng)
	var lawn := _sow(corner, origin, rng) if _lawn != null else null
	if mb.is_empty():
		if lawn != null:
			lawn.position = origin
			add_child(lawn)
		return lawn
	var node := MeshInstance3D.new()
	if lawn != null:
		node.add_child(lawn)
	node.mesh = mb.mesh(_material)
	node.position = origin
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = Style.DETAIL_RANGE + side * 0.5
	add_child(node)
	return node


## L'herbe rase d'un morceau, null s'il n'y pousse rien.
func _sow(corner: Vector2, origin: Vector3, rng: RandomNumberGenerator) -> MultiMeshInstance3D:
	var side := Style.DETAIL_CHUNK
	var spots: Array[Transform3D] = []
	var tints: Array[Color] = []
	var grounds := {} # case -> couleur : une vingtaine de touffes par case
	var step := sqrt(float(Style.LAWN.every))
	var count := int(side / step)
	for iz in count:
		for ix in count:
			var p := corner + Vector2(ix + rng.randf(), iz + rng.randf()) * step
			var turn := rng.randf() * TAU
			var size := rng.randf_range(0.75, 1.25)
			var thick := _patches.get_noise_2d(p.x, p.y) * 0.5 + 0.5 - float(Style.LAWN.bare)
			if thick < rng.randf() * 0.15 or maxf(absf(p.x), absf(p.y)) > IslandData.HALF - 4.0:
				continue
			var i := _data.index_at(p.x, p.y)
			if not grounds.has(i):
				grounds[i] = _ground_at.call(i) if _data.blocked[i] == 0 and _data.road_dist[i] > Style.ROAD_HALF + 1.5 \
						else Color(0, 0, 0, 0)
			var ground: Color = grounds[i]
			if ground.a != Style.KIND_GRASS:
				continue
			spots.append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size * (0.8 + thick)),
					Vector3(p.x, _data.height_at(p.x, p.y), p.y) - origin))
			tints.append(Color(ground.r, ground.g, ground.b))
	if spots.is_empty():
		return null
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = true
	multi.mesh = _lawn
	multi.instance_count = spots.size()
	for k in spots.size():
		multi.set_instance_transform(k, spots[k])
		multi.set_instance_color(k, tints[k])
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = float(Style.LAWN.range) + side * 0.75
	return node


## Des brins en rond, foncés au pied ; blancs à la couleur près, que donne chaque touffe.
static func _lawn_mesh(material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var draw := RandomNumberGenerator.new()
	draw.seed = 53
	for k in int(Style.LAWN.blades):
		var at := Vector2.from_angle(k * 2.4) * float(Style.LAWN.spread) * sqrt((k + 0.5) / float(Style.LAWN.blades))
		var foot := Vector3(at.x, -0.03, at.y)
		var wide := Vector3(float(Style.LAWN.width), 0, 0).rotated(Vector3.UP, draw.randf() * TAU)
		var top := foot + Vector3(draw.randf_range(-0.09, 0.09),
				draw.randf_range(Style.LAWN.height[0], Style.LAWN.height[1]) + 0.03, draw.randf_range(-0.09, 0.09))
		var low := Color.WHITE * float(Style.LAWN.foot)
		var tip: Color = Style.LAWN.tip
		mb.shaded_tri(foot - wide, foot + wide, top, low, low, tip)
		mb.shaded_tri(foot + wide, foot - wide, top, low, low, tip)
		for v in 2:
			mb.uvs.append_array([Vector2.ZERO, Vector2(1, 0), Vector2.ZERO]) # le bout vient en deuxième
	for i in mb.normals.size(): # éclairées comme le sol
		mb.normals[i] = Vector3.UP
	return mb.mesh(material)


## Un objet en p, si le sol s'y prête.
func _place(mb: MeshBuilder, entry: Dictionary, p: Vector2, origin: Vector3,
		rng: RandomNumberGenerator) -> void:
	var size := rng.randf_range(entry.size[0], entry.size[1])
	var turn := rng.randf() * TAU
	var color: Color = entry.colors[rng.randi() % entry.colors.size()]
	if maxf(absf(p.x), absf(p.y)) > IslandData.HALF - 4.0:
		return
	var i: int = _data.index_at(p.x, p.y)
	if _data.blocked[i] != 0 or _ground_at.call(i).a != float(entry.on):
		return
	var y: float = seat(_data, p, size)
	if y < 0.15:
		return
	var at := Vector3(p.x, y, p.y) - origin
	var from := mb.verts.size()
	_shape(mb, entry.shape, at, size, turn, color)
	# Au vent : les brins et les fleurs d'autant plus qu'ils sont hauts, pas les cailloux.
	var bends: bool = entry.shape in ["tuft", "flower"]
	for v in range(from, mb.verts.size()):
		mb.uvs.append(Vector2(clampf((mb.verts[v].y - at.y) / size, 0.0, 1.0) if bends else 0.0, 0.0))


## Hauteur où poser un petit objet de rayon « size » : sur une pente, au plus bas, pour que
## rien ne dépasse dans le vide.
static func seat(data: IslandData, p: Vector2, size: float) -> float:
	return data.low_ground(p.x, p.y, size)


static func _shape(mb: MeshBuilder, shape: String, at: Vector3, size: float, turn: float,
		color: Color) -> void:
	var xf := Transform3D(Basis(Vector3.UP, turn), at)
	match shape:
		"pebble": # pyramide écrasée à cinq pans, un peu enfoncée
			mb.cone(xf, Vector3(0, -size * 0.2, 0), size, size * 0.45, size * 0.7, 5, color)
		"shell": # éventail posé à plat, un peu relevé
			var tip := xf * Vector3(0, 0.02, size * 0.6)
			for k in 4:
				var a := -1.2 + k * 0.6
				mb.tri(tip, xf * Vector3(sin(a + 0.6) * size, 0.04, -cos(a + 0.6) * size * 0.7),
						xf * Vector3(sin(a) * size, 0.04, -cos(a) * size * 0.7),
						color.darkened(0.12 * (k % 2)))
		"tuft": # trois brins larges, visibles des deux côtés
			for k in 3:
				var lean := xf * Transform3D(Basis(Vector3.UP, k * TAU / 3.0), Vector3.ZERO)
				var a := lean * Vector3(-size * 0.16, -0.02, 0.02)
				var b := lean * Vector3(size * 0.16, -0.02, 0.02)
				var c := lean * Vector3(0, size, size * 0.45)
				mb.tri(a, b, c, color)
				mb.tri(b, a, c, color)
		"flower": # tige et tête en losange
			var top := Vector3(0, size, 0)
			var stem := Color(0.30, 0.46, 0.18)
			mb.tri(xf * Vector3(-0.012, 0, 0), xf * Vector3(0.012, 0, 0), xf * top, stem)
			mb.tri(xf * Vector3(0.012, 0, 0), xf * Vector3(-0.012, 0, 0), xf * top, stem)
			const R := 0.055
			for k in 4:
				var a := k * PI * 0.5
				var b := a + PI * 0.5
				mb.tri(xf * (top + Vector3(0, 0.02, 0)), xf * (top + Vector3(cos(b) * R, 0, sin(b) * R)),
						xf * (top + Vector3(cos(a) * R, 0, sin(a) * R)), color)
