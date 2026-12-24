extends Node3D
## Ce qui bouge sur les repères : les ailes des moulins (vitesse selon le temps) et, la nuit,
## le feu et le faisceau tournant des phares. Affichage seul : ni collision, ni lumière
## dynamique. Interface : setup puis update à chaque image.

const IslandData := preload("res://src/world/island_data.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const Weather := preload("res://src/world/weather.gd")
const Settings := preload("res://src/view/landmark_settings.gd")
const LightSettings := preload("res://src/view/light_settings.gd")
const LightPlan := preload("res://src/view/light_plan.gd")
const BeamShader := preload("res://shaders/beam.gdshader")

var sails: Array[Node3D] = []
var beacons: Array[Node3D] = []
var speed := 0.0      ## vitesse actuelle des ailes (radians par seconde)

var _rotors: Array[Node3D] = []
var _clock := 0.0


func setup(data: IslandData) -> void:
	for b: Dictionary in data.buildings:
		var style: Dictionary = HomeCatalog.HOMES.get(b.kind, {})
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		if style.has("sails"):
			_add_sails(xf, b, style)
		if style.has("beacon"):
			_add_beacon(xf, float(style.beacon), float(b.tint))


## sky : état de weather.gd (heure, pluie, nuages, brouillard).
func update(delta: float, sky: Dictionary) -> void:
	_clock += delta
	speed = wind(sky, _clock)
	for rotor in _rotors:
		rotor.rotate_object_local(Vector3.BACK, speed * delta)
	var hours := Vector2(LightSettings.NIGHTFIRE.on[0], LightSettings.NIGHTFIRE.off[0])
	var lit := LightPlan.power(hours, LightPlan.evening(sky.hour)) > 0.0
	for beacon in beacons:
		beacon.visible = lit
		if lit:
			(beacon.get_node("Faisceau") as Node3D).rotate_y(float(Settings.BEACON.turn) * delta)


static func wind(sky: Dictionary, clock: float) -> float:
	var set_up := Settings.WIND
	var out := float(set_up.base)
	for key: String in ["rain", "cloud", "fog"]:
		out += float(set_up[key]) * float(sky.get(key, 0.0))
	out += float(set_up.gust) * sin(clock * TAU / float(set_up.gust_period))
	return maxf(out, float(set_up.least))


## Le moyeu dépasse le pignon de façade ; le rotor tourne autour de z, le repère du moulin.
func _add_sails(xf: Transform3D, b: Dictionary, style: Dictionary) -> void:
	var at: Dictionary = style.sails
	var front: float = b.size.z * 0.5 + float(style.overhang) + float(at.out)
	var holder := Node3D.new()
	holder.transform = xf * Transform3D(Basis.IDENTITY, Vector3(0, at.height, front))
	add_child(holder)
	var set_up := Settings.SAIL
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	material.roughness = 1.0
	# L'arbre, fixe, jusqu'au mur.
	var shaft := MeshBuilder.new()
	var deep: float = float(style.overhang) + float(at.out)
	shaft.box(Transform3D.IDENTITY, Vector3(-0.16, -0.16, -deep - 0.1), Vector3(0.16, 0.16, 0.0), set_up.wood)
	holder.add_child(_instance(shaft.mesh(material), set_up.reach))
	var mb := MeshBuilder.new()
	mb.box(Transform3D.IDENTITY, Vector3(-0.32, -0.32, -0.05), Vector3(0.32, 0.32, 0.3), set_up.wood)
	var radius: float = at.radius
	var width: float = set_up.width
	for k in int(set_up.arms):
		var arm := Transform3D(Basis(Vector3.BACK, k * TAU / int(set_up.arms)), Vector3.ZERO)
		mb.box(arm, Vector3(-0.09, 0.0, 0.08), Vector3(0.09, radius, 0.2), set_up.wood)
		# La toile sur un côté du bras, tendue sur ses barreaux.
		mb.box(arm, Vector3(0.09, set_up.from, 0.11), Vector3(width, radius, 0.14), set_up.cloth)
		var bars := int((radius - float(set_up.from)) / 0.6)
		for n in bars + 1:
			var y := lerpf(set_up.from, radius - 0.07, n / float(bars))
			mb.box(arm, Vector3(0.09, y, 0.14), Vector3(width + 0.04, y + 0.07, 0.19), set_up.wood)
		mb.box(arm, Vector3(width, set_up.from, 0.1), Vector3(width + 0.07, radius, 0.18), set_up.wood)
	var rotor := _instance(mb.mesh(material), set_up.reach)
	rotor.rotation.z = fposmod(float(b.tint) * 7.0, TAU)
	holder.add_child(rotor)
	sails.append(holder)
	_rotors.append(rotor)


func _add_beacon(xf: Transform3D, height: float, tint: float) -> void:
	var set_up := Settings.BEACON
	var holder := Node3D.new()
	holder.transform = xf * Transform3D(Basis.IDENTITY, Vector3(0, height, 0))
	holder.visible = false
	add_child(holder)
	var glass := StandardMaterial3D.new()
	glass.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glass.albedo_color = set_up.lamp
	glass.disable_fog = true
	var lamp := BoxMesh.new()
	lamp.size = Vector3.ONE * float(set_up.lamp_size)
	lamp.material = glass
	holder.add_child(_instance(lamp, 0.0))
	var halo := StandardMaterial3D.new()
	halo.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	halo.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	halo.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	halo.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	halo.disable_fog = true
	halo.albedo_color = set_up.halo
	halo.albedo_texture = _soft_disc()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * float(set_up.halo_radius) * 2.0
	quad.material = halo
	holder.add_child(_instance(quad, 0.0))
	var beam := ShaderMaterial.new()
	beam.shader = BeamShader
	beam.set_shader_parameter("tone", set_up.color)
	var turning := Node3D.new()
	turning.name = "Faisceau"
	turning.rotation.y = fposmod(tint * 11.0, TAU)
	holder.add_child(turning)
	var cone := _beam_mesh()
	cone.surface_set_material(0, beam)
	for side: float in [0.0, PI]:
		var node := _instance(cone, 0.0)
		node.rotation = Vector3(-float(set_up.dip), side, 0.0)
		turning.add_child(node)
	beacons.append(holder)


## Cône ouvert le long de +z ; UV.x va de la lanterne (0) au bout (1).
static func _beam_mesh() -> ArrayMesh:
	var set_up := Settings.BEACON
	const SIDES := 10
	var verts := PackedVector3Array()
	var uv := PackedVector2Array()
	for k in SIDES:
		var a := Vector2.from_angle(k * TAU / SIDES)
		var b := Vector2.from_angle((k + 1) * TAU / SIDES)
		var near := float(set_up.near)
		var far := float(set_up.far)
		var length := float(set_up.length)
		var quad := [[a * near, 0.0], [b * near, 0.0], [b * far, 1.0], [a * near, 0.0], [b * far, 1.0], [a * far, 1.0]]
		for corner: Array in quad:
			var p: Vector2 = corner[0]
			verts.append(Vector3(p.x, p.y, float(corner[1]) * length))
			uv.append(Vector2(corner[1], 0.0))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_TEX_UV] = uv
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func _soft_disc() -> Texture2D:
	var gradient := Gradient.new()
	gradient.set_color(0, Color.WHITE)
	gradient.set_color(1, Color(1, 1, 1, 0))
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(1.0, 0.5)
	return texture


## reach : au-delà, on ne le dessine plus (0 : jamais).
static func _instance(mesh: Mesh, reach: float) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.visibility_range_end = reach
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node
