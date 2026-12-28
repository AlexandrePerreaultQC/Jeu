extends Node3D
## Les zones d'attaque annoncées au sol (boss_moves.zones_for), pour tout boss : la vue du boss
## appelle show_zones, le reste se fait tout seul. Une zone se remplit jusqu'à l'impact, éclate,
## puis disparaît ; celle qui dure (« linger ») garde son bord rouge, qui bat, tant qu'elle blesse.
## Ce qui y tombe, y pousse ou y file : zone_things.gd.

const Moves := preload("res://src/creatures/boss_catalog.gd")
const ZoneThings := preload("res://src/view/zone_things.gd")
const ZoneShader := preload("res://shaders/zone.gdshader")
const BossCatalog := preload("res://src/creatures/boss_catalog.gd")
const BeamShader := preload("res://shaders/ritual_beam.gdshader")

const WARN := Color(1.0, 0.16, 0.08, 0.22)
const FILL := Color(1.0, 0.24, 0.08, 0.36)
const EDGE := Color(1.0, 0.20, 0.08, 0.72)
const FLASH := Color(1.0, 0.78, 0.35, 0.7)
const FLASH_SECONDS := 0.3
const BURN := Color(1.0, 0.16, 0.05, 0.34) ## une zone qui dure
const BEAT := 5.0            ## son bord bat (rad/s)
const LIFT := 0.12           ## au-dessus du sol (m)
const RELIEF := 3.0          ## un sol à plus que cela n'est pas le sien (grotte, étage) : elle reste plate
const FLAT := 0.05           ## un sol qui ne varie pas plus que cela passe pour plat (m)
## Une marée : abris éclairés à la couleur du boss, et l'onde de lumière qui la suit.
const SHELTER_ALPHA := 0.62
const SAFE := Color(0.50, 0.86, 1.0) ## … sauf si elle est rouge comme le danger : celle-ci
const REDNESS := 0.45        ## rouge : ses autres couleurs font au plus cette part de son rouge
const SHELTER_BEAM := {"height": 5.0, "power": 0.55, "edge": 1.2, "streaks": 0.7, "foot": 0.2}
const BURST_SPEED := 34.0    ## m/s
const BURST_SECONDS := 1.1
## Découpe d'une nappe, assez fine pour suivre le relief : une case tous les CELL mètres, entre deux
## bornes, en travers (ou en tournant) puis le long. Une petite zone coûte ainsi bien moins cher.
const CELL := Vector2(0.65, 1.0)
const LANE_STEPS := [Vector2i(2, 4), Vector2i(2, 14)]
const ROUND_STEPS := [Vector2i(16, 2), Vector2i(48, 6)]

## (x, z) -> hauteur du sol ; donné par creatures_view.gd. Sans lui, tout est plat.
static var ground := Callable()
static var _sheets := {}     ## découpe -> maille plate
static var _grids := {}      ## découpe -> [UV, triangles], communs à toutes ses mailles

## Couleur des lumières du boss : ses abris et ses ondes.
var accent := Color(0.6, 0.85, 1.0):
	set(color):
		accent = SAFE if maxf(color.g, color.b) < color.r * REDNESS else color

var _zones: Array[Dictionary] = [] ## {root, paint, thing, left, total, last, tide}


func busy() -> bool:
	return _zones.any(func(zone: Dictionary) -> bool: return zone.left > -zone.last)


func clear() -> void:
	for zone in _zones:
		zone.root.queue_free()
	_zones.clear()


func show_zones(move: String, zones: Array, seconds: float) -> void:
	var data: Dictionary = Moves.MOVES[move]
	for zone: Dictionary in zones:
		var root := Node3D.new()
		root.top_level = true
		add_child(root)
		var dir: Vector2 = zone.dir
		root.transform = Transform3D(Basis(Vector3.UP, atan2(-dir.x, -dir.y)), zone.pos)
		var paint := _paint(zone, accent)
		root.add_child(_sheet(zone, root.transform, paint))
		if zone.shape == "cone" and float(zone.angle) < 179.0: # tout près, il touche de tous côtés
			root.add_child(_near(zone, root.transform, accent))
		var thing: ZoneThings = null
		if ZoneThings.way_of(data) != "":
			thing = ZoneThings.new()
			root.add_child(thing)
			thing.setup(data, zone, func(x: float, z: float) -> float: return _rise(root.transform, Vector3(x, 0, z)))
		var tide: bool = zone.shape == "flood"
		if tide:
			for hole: Vector3 in zone.holes:
				root.add_child(_beam(root.transform.affine_inverse() * hole, float(zone.hole)))
		var due := seconds + float(zone.get("delay", 0.0)) # les vagues se remplissent à leur tour
		_zones.append({"root": root, "paint": paint, "thing": thing, "left": due, "total": due, "tide": tide,
				"last": BURST_SECONDS if tide else maxf(float(zone.get("linger", 0.0)), FLASH_SECONDS), "struck": false})


func _process(delta: float) -> void:
	for zone: Dictionary in _zones.duplicate():
		zone.left -= delta
		var left: float = zone.left
		var thing: ZoneThings = zone.thing
		if left > 0.0:
			zone.paint.set_shader_parameter("part", clampf(1.0 - left / float(zone.total), 0.02, 1.0))
		else:
			_after(zone, -left)
		if thing != null:
			thing.run(left, delta)
		if -left > float(zone.last) and (thing == null or thing.finished(left)):
			zone.root.queue_free()
			_zones.erase(zone)


## Après l'impact : l'éclat, puis plus rien, ou le bord qui bat tant que la zone blesse.
func _after(zone: Dictionary, gone: float) -> void:
	var paint: ShaderMaterial = zone.paint
	if not zone.struck:
		zone.struck = true
		paint.set_shader_parameter("part", 1.0)
		paint.set_shader_parameter("fill", FLASH)
		paint.set_shader_parameter("edge", FLASH)
	if zone.tide:
		paint.set_shader_parameter("burst", gone * BURST_SPEED)
		paint.set_shader_parameter("fill", Color(FILL, FILL.a * maxf(1.0 - gone / BURST_SECONDS, 0.0)))
		paint.set_shader_parameter("edge", Color(EDGE, EDGE.a * maxf(1.0 - gone / BURST_SECONDS, 0.0)))
	elif gone > float(zone.last):
		paint.set_shader_parameter("fill", Color.TRANSPARENT)
		paint.set_shader_parameter("edge", Color.TRANSPARENT)
	elif gone > FLASH_SECONDS:
		var beat := 0.82 + 0.18 * sin(gone * BEAT)
		paint.set_shader_parameter("fill", Color(BURN, BURN.a * beat))
		paint.set_shader_parameter("edge", Color(EDGE, EDGE.a * beat))


## Le petit disque d'un cône : ce qu'il touche tout près du boss, hors de son secteur.
static func _near(zone: Dictionary, at: Transform3D, light: Color) -> MeshInstance3D:
	var disk := {"shape": "circle", "pos": zone.pos, "dir": zone.dir, "inner": 0.0, "angle": 180.0,
			"radius": minf(BossCatalog.CONE_NEAR, float(zone.radius)), "length": 0.0, "width": 0.0}
	var node := _sheet(disk, at, _paint(disk, light))
	node.name = "near_disk"
	node.set_meta("zone", disk)
	return node


## La matière d'une zone, à ses mesures.
static func _paint(zone: Dictionary, light: Color) -> ShaderMaterial:
	var paint := ShaderMaterial.new()
	paint.shader = ZoneShader
	var lane: bool = zone.shape == "line"
	paint.set_shader_parameter("lane", lane)
	paint.set_shader_parameter("size", Vector3(float(zone.width) * 0.5, zone.length, 0.0) if lane
			else Vector3(zone.radius, zone.inner, deg_to_rad(zone.angle) if zone.shape == "cone" else PI))
	paint.set_shader_parameter("warn", WARN)
	paint.set_shader_parameter("fill", FILL)
	paint.set_shader_parameter("edge", EDGE)
	if zone.has("holes"):
		var dir: Vector2 = zone.dir
		var into := Transform3D(Basis(Vector3.UP, atan2(-dir.x, -dir.y)), zone.pos).affine_inverse()
		var shelters := PackedVector3Array()
		for hole: Vector3 in zone.holes:
			var at := into * hole
			shelters.append(Vector3(at.x, at.z, zone.hole))
		paint.set_shader_parameter("shelter_count", shelters.size())
		shelters.resize(8)
		paint.set_shader_parameter("shelters", shelters)
		paint.set_shader_parameter("shelter", Color(light, SHELTER_ALPHA))
	return paint


## La nappe d'une zone : la maille commune, ou une à elle si le sol n'est pas plat.
static func _sheet(zone: Dictionary, at: Transform3D, paint: ShaderMaterial) -> MeshInstance3D:
	var lane: bool = zone.shape == "line"
	var steps := _steps(zone, lane)
	var reach := maxf(float(zone.length), float(zone.radius))
	var node := MeshInstance3D.new()
	if _even(zone, at, lane):
		if not _sheets.has(steps):
			_sheets[steps] = _cut(steps, func(_uv: Vector2) -> float: return LIFT)
		node.mesh = _sheets[steps]
	else:
		node.mesh = _cut(steps, func(uv: Vector2) -> float: return LIFT + _rise(at, _spot(zone, lane, uv)))
	node.material_override = paint
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3(-reach, -RELIEF, -reach), Vector3(reach, RELIEF, reach) * 2.0)
	return node


## En combien de cases couper cette zone (les nombres pairs seulement : peu de découpes différentes).
static func _steps(zone: Dictionary, lane: bool) -> Vector2i:
	var least: Vector2i = (LANE_STEPS if lane else ROUND_STEPS)[0]
	var most: Vector2i = (LANE_STEPS if lane else ROUND_STEPS)[1]
	var turn := deg_to_rad(float(zone.angle)) * 2.0 if zone.shape == "cone" else TAU
	var across := float(zone.width) if lane else turn * float(zone.radius)
	var along := float(zone.length) if lane else float(zone.radius) - float(zone.inner)
	return Vector2i(ceili(across / CELL.x * 0.5) * 2, ceili(along / CELL.y * 0.5) * 2).clamp(least, most)


## Une nappe de « steps » cases : la carte graphique y range chaque sommet selon son UV.
static func _cut(steps: Vector2i, height: Callable) -> ArrayMesh:
	if not _grids.has(steps):
		_grids[steps] = _grid(steps)
	var uvs: PackedVector2Array = _grids[steps][0]
	var points := PackedVector3Array()
	points.resize(uvs.size())
	for k in uvs.size():
		points[k] = Vector3(0, height.call(uvs[k]), 0)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = _grids[steps][1]
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func _grid(steps: Vector2i) -> Array:
	var uvs := PackedVector2Array()
	for j in steps.y + 1:
		for i in steps.x + 1:
			uvs.append(Vector2(i / float(steps.x), j / float(steps.y)))
	var faces := PackedInt32Array()
	for j in steps.y:
		for i in steps.x:
			var a := j * (steps.x + 1) + i
			faces.append_array([a, a + 1, a + steps.x + 2, a, a + steps.x + 2, a + steps.x + 1])
	return [uvs, faces]


## Le point de la zone à cet UV, comme shaders/zone.gdshader le place.
static func _spot(zone: Dictionary, lane: bool, uv: Vector2) -> Vector3:
	var across := uv.x * 2.0 - 1.0
	if lane:
		return Vector3(across * float(zone.width) * 0.5, 0, -uv.y * float(zone.length))
	var half := deg_to_rad(float(zone.angle)) if zone.shape == "cone" else PI
	return Vector3(sin(across * half), 0, -cos(across * half)) * lerpf(zone.inner, zone.radius, uv.y)


## De combien le sol est plus haut là qu'au départ de la zone (m).
static func _rise(at: Transform3D, local: Vector3) -> float:
	if not ground.is_valid():
		return 0.0
	var p := at * local
	var up := float(ground.call(p.x, p.z)) - at.origin.y
	return up if absf(up) <= RELIEF else 0.0


static func _even(zone: Dictionary, at: Transform3D, lane: bool) -> bool:
	if not ground.is_valid():
		return true
	for j: float in [0.0, 0.5, 1.0]:
		for i in 5:
			if absf(_rise(at, _spot(zone, lane, Vector2(i / 4.0, j)))) > FLAT:
				return false
	return true


## La lumière d'un abri, dressée pour qu'on la voie de loin.
func _beam(at: Vector3, radius: float) -> MeshInstance3D:
	var tube := CylinderMesh.new()
	tube.top_radius = radius * 0.8
	tube.bottom_radius = radius
	tube.height = SHELTER_BEAM.height
	tube.cap_top = false
	tube.cap_bottom = false
	var paint := ShaderMaterial.new()
	paint.shader = BeamShader
	paint.set_shader_parameter("tint", accent)
	for key: String in SHELTER_BEAM:
		paint.set_shader_parameter(key, SHELTER_BEAM[key])
	var node := MeshInstance3D.new()
	node.mesh = tube
	node.material_override = paint
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.position = at + Vector3.UP * float(SHELTER_BEAM.height) * 0.5
	return node
