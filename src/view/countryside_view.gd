extends RefCounted
## Ce qui se dessine de la campagne : l'eau et les lucioles des marais, meules, clôtures et planches, la couleur du sol des
## bosquets. Leurs arbres et leurs pierres : nature_view.gd.

const IslandData := preload("res://src/world/island_data.gd")
const Countryside := preload("res://src/world/countryside_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Styles := preload("res://src/world/island_styles.gd")
const PropField := preload("res://src/view/prop_field.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const FireflyShader := preload("res://shaders/firefly.gdshader")

const SEE := 260.0          ## m : planches et eau des mares
const BAY := 2.4            ## m : longueur du modèle d'une travée de clôture, d'un poteau au suivant
const FIREFLY_SEE := 160.0
const STRAW := Color(0.84, 0.67, 0.27)
const WOOD := Color(0.47, 0.32, 0.19)
const PLANK := Color(0.42, 0.31, 0.20)
const WATER := Color(0.16, 0.28, 0.24, 0.78)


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


## Eau et lucioles des marais, planches ; les clôtures et leurs battants vont dans props.
static func build(parent: Node3D, data: IslandData, solid: Material, props: PropField) -> void:
	var root := Node3D.new()
	parent.add_child(root)
	for grove in data.groves:
		if grove.kind == "swamp":
			_water(root, data, grove)
			_fireflies(root, data, grove)
	_stacks(root, data, solid)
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


## Les meules de foin, toutes d'un seul appel de dessin.
static func _stacks(root: Node3D, data: IslandData, solid: Material) -> void:
	var stacks := data.trees.filter(func(t: Dictionary) -> bool: return t.kind == "haystack")
	if stacks.is_empty():
		return
	var mb := MeshBuilder.new()
	mb.cone(Transform3D.IDENTITY, Vector3.ZERO, 1.35, 1.45, 0.9, 12, STRAW)
	mb.cone(Transform3D.IDENTITY, Vector3(0, 0.9, 0), 1.55, 0.12, 1.6, 12, STRAW.lightened(0.08))
	mb.cone(Transform3D.IDENTITY, Vector3(0, 2.3, 0), 0.07, 0.05, 0.6, 5, WOOD)
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = mb.mesh(solid)
	multi.instance_count = stacks.size()
	for k in stacks.size():
		multi.set_instance_transform(k, Transform3D(Basis(Vector3.UP, stacks[k].rot).scaled(Vector3.ONE * stacks[k].scale), stacks[k].pos))
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	root.add_child(node)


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
