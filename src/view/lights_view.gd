extends Node3D
## Les lumières du soir à l'écran (light_plan.gd) : vitres éclairées, halos, taches au sol,
## torches, réverbères et feux des repaires, plus quelques vraies lumières près de la caméra. Affichage seul :
## ni collision ni effet sur le jeu. Interface : setup puis update à chaque image.

const IslandData := preload("res://src/world/island_data.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Settings := preload("res://src/view/light_settings.gd")
const LightPlan := preload("res://src/view/light_plan.gd")
const HaloShader := preload("res://shaders/light_halo.gdshader")
const SurfaceShader := preload("res://shaders/light_surface.gdshader")
const FireShader := preload("res://shaders/fire.gdshader")
const Flames := preload("res://src/view/flames.gd")
const PropField := preload("res://src/view/prop_field.gd")

const CHUNK := 128.0
const NEAR_EVERY := 0.25 ## secondes entre deux recherches des feux proches
const WOOD := Color(0.35, 0.22, 0.12)
const STONE := Color(0.50, 0.47, 0.45)

var plan: Dictionary

var _display: Dictionary
var _materials: Array[ShaderMaterial] = []
var _glows: Array[Node3D] = []  ## tout ce qui n'existe que allumé : caché le jour
var _lamps: Array[OmniLight3D] = []
var _first := 100.0
var _last := -100.0
var _wait := 0.0
var _clock := 0.0
var _near: Array[Dictionary] = []


## display : un profil de display_settings.gd.
func setup(data: IslandData, display: Dictionary) -> void:
	_display = display
	plan = LightPlan.make(data)
	var halo := _material(HaloShader)
	var pane := _material(SurfaceShader)
	pane.set_shader_parameter("cross", 1.0)
	pane.set_shader_parameter("near_strength", Settings.WINDOWS.near[0])
	pane.set_shader_parameter("near_from", Settings.WINDOWS.near[1])
	pane.set_shader_parameter("near_to", Settings.WINDOWS.near[2])
	var pool := _material(SurfaceShader)
	var flame := _material(FireShader)
	var solid := StandardMaterial3D.new()
	solid.vertex_color_use_as_albedo = true
	solid.vertex_color_is_srgb = true
	solid.roughness = 1.0
	var reach: float = display.light_range

	var panes := []
	for p: Dictionary in plan.panes:
		var z: Vector3 = p.out
		var basis := Basis(Vector3.UP.cross(z) * p.size.x, Vector3.UP * p.size.y, z)
		var color: Color = p.color
		color.a = Settings.WINDOWS.strength
		panes.append([Transform3D(basis, p.pos), color, p.at, 0.0, 0.0])
	_scatter("Vitres", panes, _quad(1.0), pane, reach, true)

	var halos := []
	for h: Dictionary in plan.halos:
		var set_up: Dictionary = Settings.HALOS[h.kind]
		halos.append([Transform3D(Basis.from_scale(Vector3.ONE * h.get("radius", set_up.radius)), h.pos),
				h.get("color", set_up.color), h.at, h.phase, set_up.flicker])
	_scatter("Halos", halos, _quad(2.0), halo, reach, true)

	var pools := []
	for p: Dictionary in plan.pools:
		var set_up: Dictionary = Settings.POOLS[p.kind]
		var flat := Basis(Quaternion(Vector3.BACK, p.get("normal", Vector3.UP)))
		pools.append([Transform3D(flat.scaled(Vector3.ONE * p.get("radius", set_up.radius)), p.pos),
				p.get("color", set_up.color), p.at, p.phase, set_up.flicker])
	_scatter("Taches", pools, _quad(2.0), pool, reach, true)

	var posts := PropField.new()
	posts.name = "Torches"
	posts.reach = reach
	add_child(posts)
	var flames := []
	var braziers := []
	for t: Dictionary in plan.torches:
		posts.add(t.model, t.xf)
		flames.append([Flames.place(t.pos, t.size), Color.WHITE, t.at, t.phase, 0.0])
	for lamp: Dictionary in plan.lamps:
		posts.add(lamp.model, lamp.xf)
	posts.finish()
	for f: Dictionary in plan.fires:
		braziers.append([Transform3D(Basis.IDENTITY, f.pos), Color.WHITE, Vector2.ZERO, 0.0, 0.0])
		flames.append([Flames.place(f.pos + Vector3.UP * 0.2, Settings.LAIR_FIRES.flame), Color.WHITE, f.at, f.phase, 0.0])
	_scatter("Braseros", braziers, _brazier_mesh(solid), null, reach, false)
	_scatter("Flammes", flames, Flames.mesh(), flame, reach, true)

	for k in int(display.outdoor_lights):
		var lamp := OmniLight3D.new()
		lamp.omni_range = Settings.OMNI.range
		lamp.light_specular = 0.0
		lamp.visible = false
		add_child(lamp)
		_lamps.append(lamp)
	for list: String in ["panes", "halos", "torches", "fires"]:
		for e: Dictionary in plan[list]:
			if e.at != LightPlan.ALWAYS:
				_first = minf(_first, e.at.x)
				_last = maxf(_last, e.at.y + Settings.FADE)


## sky : état de weather.gd (au moins « hour ») ; eye : caméra ; fog : densité du brouillard.
func update(delta: float, eye: Vector3, sky: Dictionary, fog := 0.0) -> void:
	_clock += delta
	var late := LightPlan.evening(sky.hour)
	for m in _materials:
		m.set_shader_parameter("hour", late)
		m.set_shader_parameter("fog", fog)
	# Les âtres brûlent à toute heure ; leur halo, lui, ne se montre qu'à la veillée.
	var evening := late > _first and late < _last
	for node in _glows:
		node.visible = evening
	_wait -= delta
	if _wait <= 0.0:
		_wait = NEAR_EVERY
		_find(eye, late)
	for k in _lamps.size():
		_lamps[k].visible = k < _near.size() and LightPlan.power(_near[k].at, late) > 0.0
		if not _lamps[k].visible:
			continue
		var spot := _near[k]
		_lamps[k].position = spot.pos
		_lamps[k].light_color = spot.color
		var wave := 0.6 * sin(_clock * 9.0 + spot.phase) + 0.4 * sin(_clock * 23.0 + spot.phase * 2.3)
		_lamps[k].light_energy = Settings.OMNI.energy * LightPlan.power(spot.at, late) \
				* (1.0 + Settings.OMNI.flicker * wave)


func _find(eye: Vector3, late: float) -> void:
	_near.clear()
	if _lamps.is_empty():
		return
	var found: Array[Vector2] = [] # (distance, numéro)
	var reach: float = _display.outdoor_light_range
	for k in plan.spots.size():
		if LightPlan.power(plan.spots[k].at, late) <= 0.0:
			continue
		var d: float = (plan.spots[k].pos as Vector3).distance_to(eye)
		if d < reach:
			found.append(Vector2(d, k))
	found.sort()
	for k in mini(found.size(), _lamps.size()):
		_near.append(plan.spots[int(found[k].y)])


func _material(shader: Shader) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("fade", Settings.FADE)
	_materials.append(m)
	return m


static func _quad(side: float) -> QuadMesh:
	var mesh := QuadMesh.new()
	mesh.size = Vector2(side, side)
	return mesh


## Un MultiMesh par case de CHUNK mètres : items = [transform, couleur, heures, phase, flicker].
func _scatter(label: String, items: Array, mesh: Mesh, material: Material, reach: float, glow: bool) -> void:
	var cells := {}
	for item: Array in items:
		var p: Vector3 = (item[0] as Transform3D).origin
		cells.get_or_add(Vector2i(floori(p.x / CHUNK), floori(p.z / CHUNK)), []).append(item)
	for key: Vector2i in cells:
		var list: Array = cells[key]
		var centre := Vector3((key.x + 0.5) * CHUNK, (list[0][0] as Transform3D).origin.y, (key.y + 0.5) * CHUNK)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = glow
		mm.use_custom_data = glow
		mm.mesh = mesh
		mm.instance_count = list.size()
		for k in list.size():
			var xf: Transform3D = list[k][0]
			xf.origin -= centre
			mm.set_instance_transform(k, xf)
			if glow:
				var at: Vector2 = list[k][2]
				mm.set_instance_color(k, list[k][1])
				mm.set_instance_custom_data(k, Color(at.x, at.y, list[k][3], list[k][4]))
		var node := MultiMeshInstance3D.new()
		node.name = "%s_%d_%d" % [label, key.x, key.y]
		node.multimesh = mm
		node.material_override = material
		node.position = centre
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Mesurée du centre de la case : on ajoute sa demi-diagonale.
		node.visibility_range_end = reach + CHUNK * sqrt(0.5)
		add_child(node)
		if glow:
			_glows.append(node)


## Les braseros au sol des repaires : des pierres en rond et des bûches.
static func _brazier_mesh(material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var xf := Transform3D.IDENTITY
	for k in 7:
		var a := k * TAU / 7.0
		var p := Vector3(cos(a) * 0.6, 0.06, sin(a) * 0.6)
		mb.blob(p, Vector3(0.2, 0.15, 0.2), STONE.darkened(0.1 * (k % 3)), 0.2, k)
	for k in 3:
		var lie := Transform3D(Basis(Vector3.UP, k * PI / 3.0), Vector3(0, 0.08, 0))
		mb.box(lie, Vector3(-0.48, 0, -0.07), Vector3(0.48, 0.13, 0.07), WOOD)
	return mb.mesh(material)
