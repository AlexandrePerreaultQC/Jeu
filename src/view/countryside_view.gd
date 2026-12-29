extends RefCounted
## Ce qui se dessine de la campagne : les arbres des bosquets (et pierres, cristal, meules),
## l'eau et les lucioles des marais, clôtures et planches, la couleur du sol des bosquets.

const IslandData := preload("res://src/world/island_data.gd")
const Countryside := preload("res://src/world/countryside_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Decor := preload("res://src/view/decor.gd")
const Styles := preload("res://src/world/island_styles.gd")
const PropField := preload("res://src/view/prop_field.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const FireflyShader := preload("res://shaders/firefly.gdshader")

const SEE := 260.0          ## m : planches et eau des mares
const BAY := 2.4            ## m : longueur du modèle d'une travée de clôture, d'un poteau au suivant
const FIREFLY_SEE := 160.0
const BARK := Color(0.30, 0.20, 0.13)
const BIRCH_BARK := Color(0.82, 0.80, 0.74)
const DEAD_BARK := Color(0.23, 0.19, 0.16)
const STONE := Color(0.50, 0.50, 0.49)
const MOSS := Color(0.34, 0.40, 0.24)
const STRAW := Color(0.84, 0.67, 0.27)
const CRYSTAL := Color(0.66, 0.96, 0.88)
const APPLE := Color(0.80, 0.12, 0.09)
const WOOD := Color(0.47, 0.32, 0.19)
const PLANK := Color(0.42, 0.31, 0.20)
const WATER := Color(0.16, 0.28, 0.24, 0.78)
## Sortes dessinées ici : [de près, de loin].
const KINDS := ["giant", "snag", "maple", "birch", "apple", "standing_stone", "crystal", "haystack"]


## La couleur du sol sous un bosquet, fondue au bord.
static func ground(data: IslandData, p: Vector2, c: Color) -> Color:
	for grove in data.groves:
		var w: float = 1.0 - smoothstep(grove.radius * 0.72, grove.radius * 1.1, p.distance_to(grove.pos))
		if w > 0.0:
			var tint: Color = Countryside.GROVES[grove.kind].ground
			var out := c.lerp(tint, w * 0.85)
			out.a = c.a
			return out
	return c


## Les formes d'une sorte : [de près, de loin]. leaves : Decor.leaves() ; solid : la matière
## des couleurs par sommet.
static func meshes(kind: String, leaves: Dictionary, solid: Material) -> Array:
	var near := ArrayMesh.new()
	var far := ArrayMesh.new()
	var id := Transform3D.IDENTITY
	var mb := MeshBuilder.new()
	var low := MeshBuilder.new()
	match kind:
		"maple", "birch", "apple":
			var leaf: Material = leaves[{"maple": "chene_roux", "birch": "chene_jaune", "apple": "pommier"}[kind]]
			# L'écorce du modèle est remplacée par la sienne (le bouleau est blanc).
			var bark := BIRCH_BARK if kind == "birch" else BARK
			var shape := {"maple": Vector3(1.0, 1.0, 1.0), "birch": Vector3(0.62, 1.05, 0.62),
					"apple": Vector3(0.85, 0.68, 0.85)}[kind] as Vector3
			_crown(near, "chene", leaf, Transform3D(Basis.from_scale(shape), Vector3.ZERO))
			_crown(far, "chene_loin", leaf, Transform3D(Basis.from_scale(shape), Vector3.ZERO))
			for builder: MeshBuilder in [mb, low]:
				var sides := 6 if builder == mb else 3
				builder.cone(id, Vector3.ZERO, IslandData.trunk_radius(kind), IslandData.trunk_radius(kind) * 0.65,
						3.6 * shape.y, sides, bark)
			if kind == "birch":
				for k in 5:
					mb.cone(id, Vector3(0, 0.5 + k * 0.55, 0), 0.25 - k * 0.012, 0.245 - k * 0.012, 0.09, 6,
							Color(0.15, 0.13, 0.11))
			if kind == "apple":
				for k in 22:
					var a := k * 2.4
					var h := 2.2 + fposmod(k * 0.618, 1.0) * 1.5
					var r := 2.15 - absf(h - 2.9) * 0.55
					mb.blob(Vector3(cos(a) * r, h, sin(a) * r), Vector3.ONE * 0.13, APPLE, 0.0, k)
		"giant":
			# Fût évasé, contreforts, puis des masses de feuillage tout en haut.
			mb.cone(id, Vector3.ZERO, 2.6, 1.45, 2.4, 10, BARK)
			mb.cone(id, Vector3(0, 2.4, 0), 1.45, 0.85, 15.6, 10, BARK.lightened(0.05))
			for k in 6:
				var a := k * TAU / 6.0
				mb.cone(id, Vector3(cos(a) * 1.7, 0, sin(a) * 1.7), 0.75, 0.0, 3.2, 5, BARK.darkened(0.12), a)
			low.cone(id, Vector3.ZERO, 2.2, 0.85, 18.0, 5, BARK)
			for spot: Array in [[Vector3(0, 17.5, 0), 2.3], [Vector3(4.6, 13.2, 0.8), 1.35],
					[Vector3(-4.4, 14.6, -1.2), 1.5], [Vector3(0.6, 15.4, 4.0), 1.25]]:
				var scale: float = spot[1]
				var at: Vector3 = spot[0]
				var xf := Transform3D(Basis.from_scale(Vector3(scale, scale * 0.8, scale)), at - Vector3(0, 4.4 * scale * 0.8, 0))
				_crown(near, "chene", leaves.chene_geant, xf)
				_crown(far, "chene_loin", leaves.chene_geant, xf)
				var limb := Vector3(at.x, 0, at.z) * 0.75
				if limb.length() > 0.5:
					_stick(mb, Vector3(0, at.y - 3.5, 0), limb + Vector3(0, at.y - 0.6, 0), 0.55, 0.3, BARK)
		"snag":
			for builder: MeshBuilder in [mb, low]:
				var sides := 6 if builder == mb else 3
				_stick(builder, Vector3.ZERO, Vector3(0.15, 4.6, 0), 0.30, 0.10, DEAD_BARK, sides)
				for limb: Array in [[1.7, Vector3(1.4, 2.9, 0.2)], [2.4, Vector3(-1.3, 3.6, -0.4)],
						[3.2, Vector3(0.7, 4.7, -0.7)], [3.6, Vector3(-0.5, 5.0, 0.6)]]:
					_stick(builder, Vector3(0.06, limb[0], 0), limb[1], 0.12, 0.02, DEAD_BARK, sides)
		"standing_stone":
			for builder: MeshBuilder in [mb, low]:
				builder.hexa(id, [Vector3(-0.72, -0.3, -0.42), Vector3(0.72, -0.3, -0.42), Vector3(0.72, -0.3, 0.42),
						Vector3(-0.72, -0.3, 0.42)], [Vector3(-0.5, 3.5, -0.3), Vector3(0.56, 3.3, -0.32),
						Vector3(0.5, 3.45, 0.3), Vector3(-0.55, 3.7, 0.3)], STONE)
			mb.blob(Vector3(-0.3, 0.35, 0.34), Vector3(0.45, 0.4, 0.14), MOSS, 0.2, 3)
			mb.blob(Vector3(0.2, 3.5, 0), Vector3(0.4, 0.16, 0.3), MOSS, 0.2, 5)
		"crystal":
			for builder: MeshBuilder in [mb, low]:
				for shard: Array in [[Vector3.ZERO, 0.48, 2.7], [Vector3(0.55, 0, 0.2), 0.3, 1.7],
						[Vector3(-0.45, 0, -0.3), 0.26, 1.35]]:
					var at: Vector3 = shard[0]
					var r: float = shard[1]
					var h: float = shard[2]
					builder.cone(id, at, r * 0.75, r, h * 0.7, 6, CRYSTAL.darkened(0.08))
					builder.cone(id, at + Vector3(0, h * 0.7, 0), r, 0.0, h * 0.3, 6, CRYSTAL)
		"haystack":
			for builder: MeshBuilder in [mb, low]:
				var sides := 12 if builder == mb else 6
				builder.cone(id, Vector3.ZERO, 1.35, 1.45, 0.9, sides, STRAW)
				builder.cone(id, Vector3(0, 0.9, 0), 1.55, 0.12, 1.6, sides, STRAW.lightened(0.08))
			mb.cone(id, Vector3(0, 2.3, 0), 0.07, 0.05, 0.6, 5, WOOD)
	var skin := solid
	if kind == "crystal":
		var shine := StandardMaterial3D.new()
		shine.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		shine.vertex_color_use_as_albedo = true
		shine.vertex_color_is_srgb = true
		skin = shine
	for pair: Array in [[near, mb], [far, low]]:
		_add(pair[0], (pair[1] as MeshBuilder).mesh(skin), skin, id)
	return [near, far]


## Les feuilles d'un modèle d'arbre, déplacées par xf, ajoutées à « into ».
static func _crown(into: ArrayMesh, model: String, leaf: Material, xf: Transform3D) -> void:
	var source := load(Decor.MODELS % model) as ArrayMesh
	for k in source.get_surface_count():
		if source.surface_get_name(k) == "feuilles":
			_add(into, source, leaf, xf, k)


static func _add(into: ArrayMesh, source: ArrayMesh, material: Material, xf: Transform3D, surface := 0) -> void:
	if surface >= source.get_surface_count():
		return
	var arrays := source.surface_get_arrays(surface)
	if xf != Transform3D.IDENTITY:
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for i in verts.size():
			verts[i] = xf * verts[i]
		arrays[Mesh.ARRAY_VERTEX] = verts
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var turn := xf.basis.inverse().transposed()
		for i in normals.size():
			normals[i] = (turn * normals[i]).normalized()
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TANGENT] = null
	into.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	into.surface_set_material(into.get_surface_count() - 1, material)


## Une branche de a à b.
static func _stick(mb: MeshBuilder, a: Vector3, b: Vector3, r0: float, r1: float, color: Color, sides := 6) -> void:
	var up := b - a
	var basis := Basis(Quaternion(Vector3.UP, up.normalized()))
	mb.cone(Transform3D(basis, a), Vector3.ZERO, r0, r1, up.length(), sides, color)


## Eau et lucioles des marais, planches ; les clôtures et leurs battants vont dans props.
static func build(parent: Node3D, data: IslandData, solid: Material, props: PropField) -> void:
	var root := Node3D.new()
	parent.add_child(root)
	for grove in data.groves:
		if grove.kind == "swamp":
			_water(root, data, grove)
			_fireflies(root, data, grove)
	for item in data.details:
		if item.kind == "plank":
			var mb := MeshBuilder.new()
			mb.box(Transform3D(Basis(Vector3.UP, item.rot), Vector3.ZERO), Vector3(-1.05, -0.05, -0.55),
					Vector3(1.05, 0.08, 0.55), PLANK)
			_node(root, mb.mesh(solid), item.pos, SEE)
		else:
			_fence(props, data, item.points)
	for farm: Dictionary in data.places.filter(func(p: Dictionary) -> bool: return p.kind == "farm"):
		for gate: Array in Countryside.GATES:
			var hinge: Vector2 = farm.pos + (gate[0] as Vector2).rotated(-farm.rot)
			var way := (gate[1] as Vector2).rotated(-farm.rot)
			props.add(PropLooks.of("gate", Styles.at(data, hinge.x, hinge.y)),
					Transform3D(Basis(Vector3.UP, -way.angle()), _ground(data, hinge)))


static func _node(root: Node3D, mesh: Mesh, at: Vector3, reach: float) -> void:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.position = at
	node.visibility_range_end = reach
	root.add_child(node)


## Une clôture en ligne brisée : un poteau tous les BAY mètres au plus, et entre deux une travée couchée le long de la pente.
static func _fence(props: PropField, data: IslandData, points: PackedVector2Array) -> void:
	var style := Styles.at(data, points[0].x, points[0].y)
	for k in points.size() - 1:
		var way := (points[k + 1] - points[k]).normalized()
		var turn := Basis(Vector3.UP, -way.angle())
		var steps := maxi(ceili(points[k].distance_to(points[k + 1]) / BAY), 1)
		var feet: Array[Vector3] = []
		for s in steps + 1:
			feet.append(_ground(data, points[k].lerp(points[k + 1], float(s) / steps)))
		for s in steps + 1:
			if s < steps or k == points.size() - 2: # le dernier poteau d'un pan est le premier du suivant
				props.add(PropLooks.of("fence_post", style), Transform3D(turn, feet[s]))
			if s < steps:
				props.add(PropLooks.of("fence", style), Transform3D(Basis((feet[s + 1] - feet[s]) / BAY, Vector3.UP, turn.z), feet[s]))


static func _ground(data: IslandData, p: Vector2) -> Vector3:
	return Vector3(p.x, data.height_at(p.x, p.y), p.y)


## Une nappe au niveau de l'eau sur chaque case qui passe dessous : la berge la découpe.
static func _water(root: Node3D, data: IslandData, grove: Dictionary) -> void:
	var mb := MeshBuilder.new()
	var centre := Vector3(grove.pos.x, grove.water, grove.pos.y)
	var reach: float = grove.radius
	var cell := IslandData.CELL
	var first := data.cell_pos(data.index_at(grove.pos.x - reach, grove.pos.y - reach))
	var span := int(reach * 2.0 / cell)
	for iz in span:
		for ix in span:
			var p := first + Vector2(ix, iz) * cell
			if (p + Vector2.ONE * cell * 0.5).distance_to(grove.pos) > reach:
				continue
			var lowest := INF
			for corner: Vector2 in [Vector2.ZERO, Vector2(cell, 0), Vector2(0, cell), Vector2(cell, cell)]:
				lowest = minf(lowest, data.height_at(p.x + corner.x, p.y + corner.y))
			if lowest >= grove.water:
				continue
			var a := Vector3(p.x, grove.water, p.y) - centre
			mb.quad(a, a + Vector3(0, 0, cell), a + Vector3(cell, 0, cell), a + Vector3(cell, 0, 0), WATER)
	if mb.is_empty():
		return
	var material := StandardMaterial3D.new()
	material.albedo_color = WATER
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.roughness = 0.08
	material.metallic_specular = 0.9
	material.metallic = 0.35
	_node(root, mb.mesh(material), centre, SEE)


static func _fireflies(root: Node3D, data: IslandData, grove: Dictionary) -> void:
	var swamp: Dictionary = Countryside.SWAMP
	var dot := SphereMesh.new()
	dot.radius = 0.09
	dot.height = 0.18
	dot.radial_segments = 5
	dot.rings = 3
	var material := ShaderMaterial.new()
	material.shader = FireflyShader
	dot.material = material
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	multi.mesh = dot
	multi.instance_count = int(swamp.fireflies)
	var centre := Vector3(grove.pos.x, grove.y, grove.pos.y)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([data.seed_value, "lucioles", grove.pos])
	for k in multi.instance_count:
		var spread: float = grove.radius * float(swamp.reach)
		var q := Vector2.from_angle(rng.randf() * TAU) * (sqrt(rng.randf()) * spread)
		var high := rng.randf_range(swamp.firefly_height[0], swamp.firefly_height[1])
		multi.set_instance_transform(k, Transform3D(Basis.IDENTITY, Vector3(q.x, high, q.y)))
		multi.set_instance_custom_data(k, Color(rng.randf(), rng.randf(), 0, 0))
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	node.position = centre
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = FIREFLY_SEE
	root.add_child(node)
