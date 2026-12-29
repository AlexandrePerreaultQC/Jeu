extends Node3D
## Le vent de la montée du dragon, tel qu'on le voit venir : des traits et des flocons qui filent vers le bas et
## s'ouvrent devant chaque colonne, une nappe qui coule au ras du sentier et laisse nu son abri, et la nuée qui
## roule en tête de la rafale. Tout se place dans shaders/dragon_wind.gdshader, d'après la même heure que la
## règle (world/dragon_wind.gd) : ce qu'on voit est ce qui emporte. Réglages : wind_settings.gd.
##
## Interface : setup(data), update(clock, night) ; sample() la fait connaître à la carte graphique pendant le
## chargement (warmup.gd).

const IslandData := preload("res://src/world/island_data.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const DragonWind := preload("res://src/world/dragon_wind.gd")
const Layouts := preload("res://src/world/dragon_layouts.gd")
const Settings := preload("res://src/view/wind_settings.gd")
const MistPuffs := preload("res://src/view/mist_puffs.gd")
const WindShader := preload("res://shaders/dragon_wind.gdshader")
const DriftShader := preload("res://shaders/dragon_drift.gdshader")

const KINDS := ["streak", "flake", "idle", "cloud"] ## l'ordre des sortes dans le shader

var _materials: Array[ShaderMaterial] = []


func setup(data: IslandData) -> void:
	var site: Dictionary = data.dragon
	if site.is_empty():
		return
	position = Vector3(site.pos.x, site.y, site.pos.y)
	var tones: Dictionary = Settings.TONES[site.layout]
	var flying := _material(WindShader, site)
	for name: String in Settings.LOOK:
		flying.set_shader_parameter(name, Settings.LOOK[name])
	for name: String in tones:
		flying.set_shader_parameter(name, tones[name])
	var drift := _material(DriftShader, site)
	drift.set_shader_parameter("tone", tones.drift)
	drift.set_shader_parameter("glow", tones.glow)
	drift.set_shader_parameter("pace", Settings.DRIFT_PACE)
	drift.set_shader_parameter("half_way", Settings.LOOK.half_way)
	_show(_flying_mesh(site), flying, site)
	_show(_drift_mesh(data), drift, site)


static func sample(parent: Node3D, at: Vector3) -> void:
	for shader: Shader in [WindShader, DriftShader]:
		var node := MeshInstance3D.new()
		node.mesh = QuadMesh.new()
		node.material_override = ShaderMaterial.new()
		node.material_override.shader = shader
		parent.add_child(node)
		node.global_position = at


## clock : l'heure de la partie que suit aussi le joueur ; night : de 0 à 1.
func update(clock: float, night: float) -> void:
	for material in _materials:
		material.set_shader_parameter("clock", clock)
		material.set_shader_parameter("light", lerpf(1.0, Settings.NIGHT, night))


func _show(mesh: ArrayMesh, material: ShaderMaterial, site: Dictionary) -> void:
	var node := MeshInstance3D.new()
	mesh.surface_set_material(0, material)
	node.mesh = mesh
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = Settings.RANGE
	var reach := DragonPlan.path_reach(site) + 4.0
	var deep := float(site.y) - float(site.court_y)
	node.custom_aabb = AABB(Vector3(-reach, -deep - 2.0, -reach), Vector3(reach * 2.0, deep + 12.0, reach * 2.0))
	add_child(node)


## Les réglages de la règle et le tracé du sentier, donnés une fois.
func _material(shader: Shader, site: Dictionary) -> ShaderMaterial:
	var wind := DragonWind.WIND
	var material := ShaderMaterial.new()
	material.shader = shader
	material.set_shader_parameter("path", _path(site))
	for name: String in ["every", "rise", "snap", "fall", "front", "swell", "breeze"]:
		material.set_shader_parameter(name, wind[name])
	material.set_shader_parameter("blow", Vector2(wind.blow[0], wind.blow[1]))
	material.set_shader_parameter("gusts", site.gusts)
	material.set_shader_parameter("reach", Vector3(wind.from, wind.to, wind.soft))
	material.set_shader_parameter("lee", Vector4(wind.lee, Layouts.COLUMN.x * 0.5 + float(wind.lee_side), Layouts.COLUMN.y, Layouts.COLUMN.z * 0.5))
	var columns := PackedVector2Array()
	for column: Array in Layouts.COLUMNS:
		columns.append(Vector2(column[0], column[1]))
	material.set_shader_parameter("columns", columns)
	material.set_shader_parameter("column_count", columns.size())
	_materials.append(material)
	return material


## Le milieu du sentier et la direction du vide, un texel par mètre.
static func _path(site: Dictionary) -> ImageTexture:
	var steps := int(site.foot) + 1
	var image := Image.create(steps, 2, false, Image.FORMAT_RGBAF)
	for s in steps:
		var at := DragonPlan.point(site, s, 0.0) - (site.pos as Vector2)
		var out := DragonPlan.point(site, s, 1.0) - DragonPlan.point(site, s, 0.0)
		image.set_pixel(s, 0, Color(at.x, DragonPlan.ramp_y(site, s) - float(site.y), at.y, 1.0))
		image.set_pixel(s, 1, Color(out.x, out.y, 0.0, 1.0))
	return ImageTexture.create_from_image(image)


## Tout ce qui vole, en un seul maillage : les sommets ne portent que des hasards, le shader fait le reste.
static func _flying_mesh(site: Dictionary) -> ArrayMesh:
	var rng := RandomNumberGenerator.new() # affichage seul
	rng.seed = hash([site.gusts, "vent"])
	var chance := PackedVector3Array() # où il part, son écart, sa hauteur
	var pace := PackedVector3Array()   # sa vitesse, sa phase, sa taille
	var corners := PackedVector2Array()
	var sorts := PackedVector2Array()
	var index := PackedInt32Array()
	for kind in KINDS.size():
		var bits: int = Settings.BITS if kind == 0 else 1
		for k in maxi(ceili(float(Settings.COUNT[KINDS[kind]]) * MistPuffs.share), 1):
			var who := Vector3(rng.randf(), rng.randf(), rng.randf())
			var more := Vector3(rng.randf(), rng.randf(), rng.randf())
			var first := chance.size()
			for b in bits + 1:
				for side: float in [-1.0, 1.0]:
					chance.append(who)
					pace.append(more)
					# Un trait va de 0 à 1 dans sa longueur ; le reste est un carré.
					corners.append(Vector2(float(b) / bits if kind == 0 else b * 2.0 - 1.0, side))
					sorts.append(Vector2(kind, 0.0))
			for b in bits:
				var a := first + b * 2
				index.append_array([a, a + 1, a + 2, a + 1, a + 3, a + 2])
	return _mesh(chance, corners, index, pace, sorts)


## La nappe au ras du sol : le vrai sol, un peu relevé.
static func _drift_mesh(data: IslandData) -> ArrayMesh:
	var site: Dictionary = data.dragon
	var half: float = Settings.LOOK.half_way
	var wide := roundi(half * 2.0 / Settings.DRIFT_ACROSS)
	var points := PackedVector3Array()
	var spots := PackedVector2Array()
	var index := PackedInt32Array()
	var steps := int(site.foot) + 1
	for s in steps:
		for k in wide + 1:
			var across := lerpf(-half, half, float(k) / wide)
			var p := DragonPlan.point(site, s, across)
			# Contre la paroi ou au-dessus du vide, elle reste à la hauteur du sentier.
			var level := DragonPlan.ramp_y(site, s)
			var y := clampf(data.surface_at(p.x, p.y), level - 0.5, level + 0.5) + Settings.DRIFT_LIFT
			points.append(Vector3(p.x - site.pos.x, y - float(site.y), p.y - site.pos.y))
			spots.append(Vector2(s, across))
			if s > 0 and k > 0:
				var a := s * (wide + 1) + k
				index.append_array([a, a - 1, a - wide - 1, a - 1, a - wide - 2, a - wide - 1])
	return _mesh(points, spots, index)


static func _mesh(points: PackedVector3Array, corners: PackedVector2Array, index: PackedInt32Array,
		normals := PackedVector3Array(), second := PackedVector2Array()) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = corners
	arrays[Mesh.ARRAY_INDEX] = index
	if not normals.is_empty():
		# Des hasards, pas une direction : gardés tels quels, ils seraient ramenés à une longueur de 1.
		var custom := PackedFloat32Array()
		for n in normals:
			custom.append_array([n.x, n.y, n.z])
		arrays[Mesh.ARRAY_CUSTOM0] = custom
		arrays[Mesh.ARRAY_TEX_UV2] = second
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {},
			Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT if not normals.is_empty() else 0)
	return mesh
