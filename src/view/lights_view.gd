extends Node3D
## Les lumières du soir à l'écran (light_plan.gd) : vitres éclairées, halos, taches au sol,
## torches et braseros, plus quelques vraies lumières près de la caméra. Affichage seul :
## ni collision ni effet sur le jeu. Interface : setup puis update à chaque image.

const IslandData := preload("res://src/world/island_data.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Settings := preload("res://src/view/light_settings.gd")
const LightPlan := preload("res://src/view/light_plan.gd")
const HaloShader := preload("res://shaders/light_halo.gdshader")
const SurfaceShader := preload("res://shaders/light_surface.gdshader")
const FlameShader := preload("res://shaders/flame.gdshader")

const CHUNK := 128.0
const NEAR_EVERY := 0.25 ## secondes entre deux recherches des feux proches
const WOOD := Color(0.35, 0.22, 0.12)
const IRON := Color(0.24, 0.23, 0.25)
const STONE := Color(0.50, 0.47, 0.45)
const FLAME := Color(1.0, 0.45, 0.08)
const FLAME_HEART := Color(1.0, 0.82, 0.30)

var plan: Dictionary

var _display: Dictionary
var _materials: Array[ShaderMaterial] = []
var _glows: Array[Node3D] = []  ## tout ce qui n'existe que allumé : caché le jour
var _lamps: Array[OmniLight3D] = []
var _spots: Array[Dictionary] = [] ## torches et braseros, pour les vraies lumières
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
	var flame := _material(FlameShader)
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
	var flat := Basis(Vector3.RIGHT, -PI * 0.5)
	for p: Dictionary in plan.pools:
		var set_up: Dictionary = Settings.POOLS[p.kind]
		var lying := Basis(Quaternion(Vector3.UP, p.get("up", Vector3.UP))) * flat
		pools.append([Transform3D(lying.scaled(Vector3.ONE * p.get("radius", set_up.radius)), p.pos),
				p.get("color", set_up.color), p.at, p.phase, set_up.flicker])
	_scatter("Taches", pools, _quad(2.0), pool, reach, true)

	var torches := []
	var flames := []
	var braziers := []
	for t: Dictionary in plan.torches:
		torches.append([t.xf, Color.WHITE, Vector2.ZERO, 0.0, 0.0])
		flames.append([Transform3D(Basis.IDENTITY, t.pos), Color.WHITE, t.at, t.phase, 0.0])
		_spot(t.pos + (t.xf as Transform3D).basis.z * 0.3, t.at, t.phase)
	var size: float = Settings.LAIR_FIRES.flame
	for f: Dictionary in plan.fires:
		braziers.append([Transform3D(Basis.IDENTITY, f.pos), Color.WHITE, Vector2.ZERO, 0.0, 0.0])
		flames.append([Transform3D(Basis.from_scale(Vector3.ONE * size), f.pos + Vector3.UP * 0.2),
				Color.WHITE, f.at, f.phase, 0.0])
		_spot(f.pos + Vector3.UP * 1.2, f.at, f.phase)
	_scatter("Torches", torches, _torch_mesh(solid), null, reach, false)
	_scatter("Braseros", braziers, _brazier_mesh(solid), null, reach, false)
	_scatter("Flammes", flames, flame_mesh(), flame, reach, true)

	for k in int(display.outdoor_lights):
		var lamp := OmniLight3D.new()
		lamp.light_color = Settings.OMNI.color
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
		var wave := 0.6 * sin(_clock * 9.0 + spot.phase) + 0.4 * sin(_clock * 23.0 + spot.phase * 2.3)
		_lamps[k].light_energy = Settings.OMNI.energy * LightPlan.power(spot.at, late) \
				* (1.0 + Settings.OMNI.flicker * wave)


func _find(eye: Vector3, late: float) -> void:
	_near.clear()
	if _lamps.is_empty():
		return
	var found: Array[Vector2] = [] # (distance, numéro)
	var reach: float = _display.outdoor_light_range
	for k in _spots.size():
		if LightPlan.power(_spots[k].at, late) <= 0.0:
			continue
		var d: float = (_spots[k].pos as Vector3).distance_to(eye)
		if d < reach:
			found.append(Vector2(d, k))
	found.sort()
	for k in mini(found.size(), _lamps.size()):
		_near.append(_spots[int(found[k].y)])


func _spot(at: Vector3, hours: Vector2, phase: float) -> void:
	_spots.append({"pos": at, "at": hours, "phase": phase})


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


## Applique, ferrure et manche, contre un mur (repère : z vers le dehors).
static func _torch_mesh(material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var xf := Transform3D.IDENTITY
	mb.box(xf, Vector3(-0.1, -0.18, 0), Vector3(0.1, 0.16, 0.04), IRON)
	mb.box(xf, Vector3(-0.03, -0.04, 0), Vector3(0.03, 0.02, 0.26), IRON)
	mb.cone(xf, Vector3(0, -0.22, 0.26), 0.035, 0.06, 0.55, 6, WOOD)
	mb.cone(xf, Vector3(0, 0.28, 0.26), 0.08, 0.12, 0.12, 6, IRON)
	return mb.mesh(material)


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


static func flame_mesh() -> ArrayMesh:
	var mb := MeshBuilder.new()
	var xf := Transform3D.IDENTITY
	mb.cone(xf, Vector3.ZERO, 0.13, 0.0, 0.42, 5, FLAME)
	mb.cone(xf, Vector3(0.07, 0, 0.03), 0.08, 0.0, 0.28, 5, FLAME.lightened(0.15), 0.7)
	mb.cone(xf, Vector3(-0.05, 0.01, -0.04), 0.07, 0.0, 0.34, 4, FLAME_HEART, 1.9)
	return mb.mesh(null)
