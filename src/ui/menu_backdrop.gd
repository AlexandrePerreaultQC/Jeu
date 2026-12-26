extends SubViewportContainer
## Fond vivant de l'écran de départ : une petite île à château, construite par le code et
## vue par une caméra qui tourne lentement. Rien à voir avec l'île de la partie : quelques
## milliers de triangles, prêts tout de suite. Le profil d'affichage allège le rendu.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

const SEED := 7          ## toujours la même île
const TURN := 0.035      ## caméra, radians par seconde
const CLOUD_TURN := 0.012
const CAMERA_AT := Vector3(0, 30, 92)
const CAMERA_AIM := Vector3(0, 6, 0)
const SHIFT := -20.0     ## l'île à droite de la colonne des boutons
const RADIUS := 36.0
const RINGS := 14
const SIDES := 40
const CASTLE := Vector2(2, 2)
const CASTLE_Y := 6.0
const CASTLE_HALF := 7.0  ## demi-côté de l'enceinte
const CASTLE_FLAT := Vector2(14.0, 19.0) ## terrain plat jusque-là, puis la pente ; plus large que les tours d'angle
const CASTLE_ROOT := 4.0  ## fondations sous le sol : jamais de jour sous un mur
const GRASS_FROM := 2.4  ## altitude sous laquelle le sol est (ou touche) le sable
const PEAKS := [[Vector2(-17, -10), 19.0, 14.0], [Vector2(-7, -20), 13.0, 11.0]] ## lieu, hauteur, rayon

const SEA := Color(0.13, 0.42, 0.62)
const SAND := Color(0.91, 0.80, 0.52)
const GRASS := Color(0.40, 0.66, 0.27)
const ROCK := Color(0.47, 0.46, 0.49)
const SNOW := Color(0.95, 0.97, 1.0)
const STONE := Color(0.74, 0.70, 0.64)
const ROOF := Color(0.72, 0.23, 0.17)
const WOOD := Color(0.45, 0.29, 0.17)
const LEAF := Color(0.16, 0.43, 0.24)

var _land: Array[PackedVector3Array] = [] ## les triangles du sol, pour y poser le décor
var _viewport := SubViewport.new()
var _orbit := Node3D.new()
var _clouds := Node3D.new()
var _sun := DirectionalLight3D.new()
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_viewport.own_world_3d = true
	_viewport.gui_disable_input = true
	add_child(_viewport)
	_rng.seed = SEED
	_build_sky()
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	material.roughness = 1.0
	material.metallic_specular = 0.0
	var land := MeshBuilder.new()
	_build_sea(land)
	_build_land(land)
	_build_castle(land)
	_build_scenery(land)
	_add(_viewport, land, material)
	var clouds := MeshBuilder.new()
	for k in 7:
		var angle := TAU * k / 7.0 + _rng.randf()
		var at := Vector3(cos(angle), 0, sin(angle)) * _rng.randf_range(34, 70)
		at.y = _rng.randf_range(23, 33)
		for p in 3:
			_cone(clouds, at + Vector3(p * 3.0 - 3.0, _rng.randf(), _rng.randf()), 2.6 - absf(p - 1.0),
					1.6, 0.6, 9, Color(0.97, 0.97, 0.99))
	var flat: StandardMaterial3D = material.duplicate()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_add(_clouds, clouds, flat)
	_viewport.add_child(_clouds)
	var camera := Camera3D.new()
	camera.fov = 42.0
	camera.far = 900.0
	camera.h_offset = SHIFT
	camera.transform = Transform3D(Basis.looking_at(CAMERA_AIM - CAMERA_AT), CAMERA_AT)
	_orbit.rotation.y = 0.5
	_orbit.add_child(camera)
	_viewport.add_child(_orbit)


## quality : clé de DisplaySettings.PRESETS.
func apply_quality(quality: String) -> void:
	var preset: Dictionary = DisplaySettings.PRESETS[quality]
	_viewport.msaa_3d = preset.msaa
	_viewport.scaling_3d_scale = preset.scale
	_sun.shadow_enabled = preset.fill_light # les ombres du fond : profil complet seulement


func _process(delta: float) -> void:
	_orbit.rotation.y += TURN * delta
	_clouds.rotation.y += CLOUD_TURN * delta


func _add(parent: Node, mb: MeshBuilder, material: Material) -> void:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = mb.verts
	arrays[Mesh.ARRAY_NORMAL] = mb.normals
	arrays[Mesh.ARRAY_COLOR] = mb.colors
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, material)
	var node := MeshInstance3D.new()
	node.mesh = mesh
	parent.add_child(node)


func _build_sky() -> void:
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color(0.20, 0.42, 0.75)
	sky_material.sky_horizon_color = Color(0.95, 0.78, 0.60)
	sky_material.ground_horizon_color = Color(0.95, 0.78, 0.60)
	sky_material.ground_bottom_color = SEA
	var sky := Sky.new()
	sky.sky_material = sky_material
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.66, 0.70, 0.88)
	env.ambient_light_energy = 0.52
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.fog_enabled = true
	env.fog_light_color = Color(0.90, 0.78, 0.66)
	env.fog_density = 0.0016
	env.fog_sky_affect = 0.0
	var world := WorldEnvironment.new()
	world.environment = env
	_viewport.add_child(world)
	_sun.rotation_degrees = Vector3(-32, 52, 0)
	_sun.light_color = Color(1.0, 0.88, 0.68)
	_sun.light_energy = 0.72
	_sun.shadow_bias = 0.15
	_sun.shadow_normal_bias = 2.0
	_sun.directional_shadow_max_distance = 190.0
	_viewport.add_child(_sun)


## Triangle tourné vers « out ».
func _face(mb: MeshBuilder, a: Vector3, b: Vector3, c: Vector3, out: Vector3, color: Color) -> void:
	if (b - a).cross(c - a).dot(out) < 0.0:
		mb.tri(a, c, b, color)
	else:
		mb.tri(a, b, c, color)


## Tronc de cône à pans (cône si top vaut 0, tour ronde si top = 1), posé sur « at ».
func _cone(mb: MeshBuilder, at: Vector3, radius: float, height: float, top: float, sides: int,
		color: Color) -> void:
	var high := at + Vector3.UP * height
	for k in sides:
		var u := Vector3(cos(TAU * k / sides), 0, sin(TAU * k / sides))
		var v := Vector3(cos(TAU * (k + 1) / sides), 0, sin(TAU * (k + 1) / sides))
		var a := at + u * radius
		var b := at + v * radius
		var c := high + v * radius * top
		var d := high + u * radius * top
		_face(mb, a, b, c, u + v, color)
		if top > 0.0:
			_face(mb, a, c, d, u + v, color)
			_face(mb, high, d, c, Vector3.UP, color.lightened(0.08))


func _build_sea(mb: MeshBuilder) -> void:
	var cells := 48
	var side := 12.0
	var points: Array[Vector3] = []
	for z in cells + 1:
		for x in cells + 1:
			points.append(Vector3((x - cells * 0.5) * side + _rng.randf_range(-3, 3),
					_rng.randf_range(-0.5, 0.2), (z - cells * 0.5) * side + _rng.randf_range(-3, 3)))
	for z in cells:
		for x in cells:
			var i := z * (cells + 1) + x
			for t: Array in [[i, i + 1, i + cells + 2], [i, i + cells + 2, i + cells + 1]]:
				_face(mb, points[t[0]], points[t[1]], points[t[2]], Vector3.UP,
						SEA.lightened(_rng.randf() * 0.07))


func _height(p: Vector2, share: float) -> float:
	var h := -1.2 + 4.2 * clampf((1.0 - share) * 3.2, 0.0, 1.0)
	for peak: Array in PEAKS:
		var near: float = 1.0 - p.distance_to(peak[0]) / peak[2]
		h += maxf(near, 0.0) * peak[1]
	return lerpf(CASTLE_Y, h, smoothstep(CASTLE_FLAT.x, CASTLE_FLAT.y, p.distance_to(CASTLE)))


func _build_land(mb: MeshBuilder) -> void:
	var rows: Array = []
	for r in RINGS + 1:
		var row: Array[Vector3] = []
		for s in SIDES:
			var angle := TAU * (s + (r % 2) * 0.5) / SIDES
			var coast := 1.0 + 0.14 * sin(angle * 3.0 + 1.0) + 0.08 * sin(angle * 7.0)
			var share := float(r) / RINGS
			var p := Vector2(cos(angle), sin(angle)) * RADIUS * share * coast
			var h := _height(p, share)
			if h > 4.0 and p.distance_to(CASTLE) > CASTLE_FLAT.x:
				h += _rng.randf_range(-0.9, 0.9)
			row.append(Vector3(p.x, h, p.y))
		rows.append(row)
	for r in RINGS:
		for s in SIDES:
			# Les rangs sont décalés d'un demi-pas : la diagonale suit le décalage.
			var n := (s + 1) % SIDES
			var a: Vector3 = rows[r][s]
			var b: Vector3 = rows[r][n]
			var c: Vector3 = rows[r + 1][s]
			var d: Vector3 = rows[r + 1][n]
			var faces: Array = [[a, b, d], [a, d, c]] if r % 2 == 0 else [[a, b, c], [b, d, c]]
			for t: Array in faces:
				var h: float = (t[0].y + t[1].y + t[2].y) / 3.0
				var color := SAND
				if h > 14.0:
					color = SNOW
				elif h > 8.0:
					color = ROCK
				elif h > 1.6:
					color = GRASS
				_land.append(PackedVector3Array(t))
				_face(mb, t[0], t[1], t[2], Vector3.UP, color.darkened(_rng.randf() * 0.09))


## Le sol tel qu'il est dessiné sous p (la formule _height ne suit pas les pans du maillage).
func _ground(p: Vector2) -> float:
	for t in _land:
		var hit: Variant = Geometry3D.ray_intersects_triangle(Vector3(p.x, 100.0, p.y), Vector3.DOWN,
				t[0], t[1], t[2])
		if hit == null:
			hit = Geometry3D.ray_intersects_triangle(Vector3(p.x, 100.0, p.y), Vector3.DOWN, t[0], t[2], t[1])
		if hit != null:
			return (hit as Vector3).y
	return -1.0


## Le plus bas sous une assise ronde : rien ne reste en l'air.
func _low_ground(p: Vector2, radius: float) -> float:
	var low := _ground(p)
	for k in 8:
		low = minf(low, _ground(p + Vector2.from_angle(k * TAU / 8.0) * radius))
	return low


func _build_castle(mb: MeshBuilder) -> void:
	var base := Vector3(CASTLE.x, CASTLE_Y - 0.2, CASTLE.y)
	var at := Transform3D(Basis.IDENTITY, base)
	var half := CASTLE_HALF
	for k in 4: # remparts et créneaux
		var side := Transform3D(Basis(Vector3.UP, TAU * k / 4.0), base)
		mb.box(side, Vector3(-half, -CASTLE_ROOT, half - 0.5), Vector3(half, 3.0, half + 0.5), STONE.darkened(0.05 * k))
		for m in 7:
			var x := -half + 1.4 + m * 1.9
			mb.box(side, Vector3(x, 3.0, half - 0.5), Vector3(x + 0.9, 3.7, half + 0.5), STONE)
	mb.box(at, Vector3(-1.2, -CASTLE_ROOT, half + 0.4), Vector3(1.2, 2.2, half + 0.6), WOOD)
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		var p := base + Vector3(corner.x * half, 0, corner.y * half)
		_cone(mb, p + Vector3.DOWN * CASTLE_ROOT, 1.8, 5.6 + CASTLE_ROOT, 1.0, 8, STONE)
		_cone(mb, p + Vector3.UP * 5.6, 2.4, 3.4, 0.0, 8, ROOF)
	mb.box(at, Vector3(-3.2, -CASTLE_ROOT, -3.2), Vector3(3.2, 8.0, 3.2), STONE.lightened(0.05))
	_cone(mb, base + Vector3(0, 8, 0), 4.8, 5.0, 0.0, 4, ROOF.darkened(0.12))
	mb.box(at, Vector3(-0.1, 12.5, -0.1), Vector3(0.1, 16.0, 0.1), WOOD)
	mb.box(at, Vector3(0.1, 14.6, -0.05), Vector3(2.6, 16.0, 0.05), Color(1.0, 0.80, 0.28))


## Sapins, chaumières et un voilier au large.
func _build_scenery(mb: MeshBuilder) -> void:
	for k in 130:
		var angle := _rng.randf() * TAU
		var share := sqrt(_rng.randf_range(0.04, 0.6))
		var p := Vector2(cos(angle), sin(angle)) * RADIUS * share
		var size := _rng.randf_range(0.8, 1.3)
		# Que sur l'herbe, à l'écart du sable : tout autour du pied doit être au-dessus.
		if p.distance_to(CASTLE) < 12.0 or _low_ground(p, 2.5) < GRASS_FROM or _ground(p) > 9.0:
			continue
		var at := Vector3(p.x, _low_ground(p, 0.4 * size) - 0.1, p.y)
		_cone(mb, at, 0.3 * size, 1.2 * size, 1.0, 5, WOOD)
		var green := LEAF.lightened(_rng.randf() * 0.14)
		_cone(mb, at + Vector3.UP * size, 1.5 * size, 2.4 * size, 0.0, 6, green)
		_cone(mb, at + Vector3.UP * size * 2.2, 1.1 * size, 2.0 * size, 0.0, 6, green.lightened(0.06))
	for spot: Vector2 in [Vector2(16, 12), Vector2(21, 7), Vector2(18, 1), Vector2(10, 19)]:
		var xf := Transform3D(Basis(Vector3.UP, _rng.randf() * TAU),
				Vector3(spot.x, _low_ground(spot, 1.7) - 0.1, spot.y))
		mb.box(xf, Vector3(-1.4, 0, -1.0), Vector3(1.4, 1.7, 1.0), Color(0.93, 0.87, 0.72))
		mb.gable(xf, 1.4, 1.0, 1.7, 1.2, ROOF, Color(0.93, 0.87, 0.72))
	var boat := Transform3D(Basis(Vector3.UP, 0.6), Vector3(30, 0, 30))
	mb.hexa(boat, [Vector3(-2, 0, -0.6), Vector3(2, 0, -0.6), Vector3(2, 0, 0.6), Vector3(-2, 0, 0.6)],
			[Vector3(-3, 1.1, -1.1), Vector3(3.4, 1.1, -0.6), Vector3(3.4, 1.1, 0.6), Vector3(-3, 1.1, 1.1)], WOOD)
	mb.box(boat, Vector3(-0.1, 1.0, -0.1), Vector3(0.1, 6.5, 0.1), WOOD)
	var sail: Array[Vector3] = [boat * Vector3(0.2, 6.3, 0), boat * Vector3(0.2, 1.8, 0),
			boat * Vector3(2.8, 1.8, 0)]
	for out: Vector3 in [boat.basis.z, -boat.basis.z]:
		_face(mb, sail[0], sail[1], sail[2], out, SNOW)
