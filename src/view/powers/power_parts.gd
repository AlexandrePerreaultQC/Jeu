extends RefCounted
## Pièces communes aux effets des pouvoirs : matières à la palette d'un pouvoir, halos, nuées
## de grains, tapis posé sur le sol, maille de la boule de feu. Rien n'y bouge tout seul :
## chaque vue donne l'heure à ses matières, l'image ne dépend que d'elle.

const Decor := preload("res://src/view/decor.gd")
const Icons := preload("res://src/ui/icons.gd")
const Looks := preload("res://src/powers/power_looks.gd")
const MistPuffs := preload("res://src/view/mist_puffs.gd")

const SHADERS := {
	"flame": preload("res://shaders/power_flame.gdshader"),
	"swarm": preload("res://shaders/power_swarm.gdshader"),
	"dust": preload("res://shaders/power_dust.gdshader"),
	"wisp": preload("res://shaders/power_wisp.gdshader"),
	"ribbon": preload("res://shaders/power_ribbon.gdshader"),
	"ghost": preload("res://shaders/power_ghost.gdshader"),
	"wing": preload("res://shaders/power_wing.gdshader"),
	"halo": preload("res://shaders/power_halo.gdshader"),
	"blast": preload("res://shaders/power_blast.gdshader"),
	"ground": preload("res://shaders/power_ground.gdshader"),
	"stone": preload("res://shaders/power_stone.gdshader"),
	"mist": preload("res://shaders/power_mist.gdshader"),
	"aurora": preload("res://shaders/power_aurora.gdshader"),
	"emblem": preload("res://shaders/power_emblem.gdshader"),
}
## Façons de bouger d'une nuée (power_swarm.gdshaderinc).
enum Way {RISE, GATHER, BURST, TRAIL, STREAM}

## Coques de la boule de feu, de dehors au cœur : [rayon, longueur de la queue].
const SHELLS := [[1.0, 3.0], [0.74, 2.1], [0.48, 1.2]]
const SHELL_SIDES := 18
const SHELL_RINGS := [5, 11] ## anneaux de la tête, puis de la queue
const RIBBON_ROWS := 18
## Plumes d'une aile de cheville : [longueur (m), hausse (degrés)], du haut vers le bas.
const FEATHERS := [[0.50, 64.0], [0.45, 44.0], [0.36, 24.0], [0.25, 4.0]]
const FEATHER_WIDE := 0.17
const FEATHER_ROWS := 6
## Voile d'aurore : [début (tours), étendue (tours), rayon (m), bas (m), haut (m)] par rideau.
const CURTAINS := [[0.02, 0.40, 2.6, 0.5, 22.0], [0.36, 0.36, 3.6, 0.9, 17.0], [0.70, 0.42, 2.0, 0.3, 27.0]]
const CURTAIN_CELLS := Vector2i(14, 9)
## Relief d'un emblème : demi-épaisseur de la première facette, puis ce qu'avance chacune.
const EMBLEM_DEEP := Vector2(0.16, 0.02)

static var _cache := {}


## Une matière de SHADERS à la palette du pouvoir « key ». Les réglages d'une nuée vont tels
## quels au shader ; « order » : plus grand, dessinée par-dessus.
static func paint(kind: String, key: String, values := {}, order := 0) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = SHADERS[kind]
	material.render_priority = order
	material.set_shader_parameter("noise_map", Decor.picture("bruit"))
	material.set_shader_parameter("core", Looks.core(key))
	material.set_shader_parameter("tint", Looks.tint(key))
	material.set_shader_parameter("deep", Looks.deep(key))
	for name: String in values:
		material.set_shader_parameter(name, values[name])
	return material


static func show(parent: Node3D, mesh: Mesh, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)
	return node


## Un disque de lumière face à la caméra ; son rayon est l'échelle du nœud.
static func halo(parent: Node3D, key: String, radius: float, values := {}, order := 1) -> MeshInstance3D:
	var node := show(parent, card(), paint("halo", key, values, order))
	node.scale = Vector3.ONE * radius
	return node


## Une nuée de grains ; « room » : jusqu'où ils vont, pour savoir quand la dessiner.
static func swarm(parent: Node3D, material: ShaderMaterial, count: int, room: float) -> MultiMeshInstance3D:
	var node := MultiMeshInstance3D.new()
	node.multimesh = grains(card(), maxi(ceili(count * MistPuffs.share), 1))
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3.ONE * -room, Vector3.ONE * room * 2.0)
	parent.add_child(node)
	return node


## Une grappe de bulles (power_blast.gdshader).
static func cluster(parent: Node3D, material: ShaderMaterial, count: int, room: float) -> MultiMeshInstance3D:
	var node := swarm(parent, material, 1, room)
	node.multimesh = grains(bubble(), count)
	return node


## Des copies d'une maille, chacune avec ses quatre nombres : une suite régulière, bien mêlée.
static func grains(mesh: Mesh, count: int) -> MultiMesh:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = mesh
	many.instance_count = count
	for k in count:
		many.set_instance_transform(k, Transform3D())
		many.set_instance_custom_data(k, Color(fposmod(k * 0.85667 + 0.5, 1.0), fposmod(k * 0.73389 + 0.1, 1.0),
				fposmod(k * 0.62871 + 0.3, 1.0), fposmod(k * 0.53860 + 0.2, 1.0)))
	return many


static func card() -> QuadMesh:
	if not _cache.has("card"):
		var quad := QuadMesh.new()
		quad.size = Vector2(2, 2)
		_cache.card = quad
	return _cache.card


static func bubble() -> SphereMesh:
	if not _cache.has("bubble"):
		var ball := SphereMesh.new()
		ball.radius = 1.0
		ball.height = 2.0
		ball.radial_segments = 32
		ball.rings = 14
		_cache.bubble = ball
	return _cache.bubble


## La boule de feu : des coques emboîtées de rayon 1, la tête vers -Z, la queue vers +Z.
static func comet() -> ArrayMesh:
	if _cache.has("comet"):
		return _cache.comet
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var first := 0
	for s in SHELLS.size():
		var profile := _drop(SHELLS[s][0], SHELLS[s][1])
		for k in profile.size():
			var ring: Dictionary = profile[k]
			for j in SHELL_SIDES + 1:
				var way := Vector2.from_angle(TAU * j / SHELL_SIDES)
				st.set_color(Color(float(s) / (SHELLS.size() - 1), 0, 0))
				st.set_uv(Vector2(float(j) / SHELL_SIDES, float(k) / (profile.size() - 1)))
				st.set_normal(Vector3(way.x * ring.out.x, way.y * ring.out.x, ring.out.y).normalized())
				st.add_vertex(Vector3(way.x * ring.r, way.y * ring.r, ring.z))
		var wide := SHELL_SIDES + 1
		for k in profile.size() - 1:
			for j in SHELL_SIDES:
				var a := first + k * wide + j
				for i: int in [a, a + wide, a + 1, a + 1, a + wide, a + wide + 1]:
					st.add_index(i)
		first += profile.size() * wide
	_cache.comet = st.commit()
	return _cache.comet


## Le profil d'une goutte : {r, z, out (normale : écart, profondeur)} de la tête à la queue.
static func _drop(radius: float, tail: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for k: int in SHELL_RINGS[0]:
		var a := PI * 0.5 * k / SHELL_RINGS[0]
		out.append({"r": sin(a) * radius, "z": -cos(a) * radius, "out": Vector2(sin(a), -cos(a))})
	for k: int in SHELL_RINGS[1] + 1:
		var a := PI * 0.5 * k / SHELL_RINGS[1]
		out.append({"r": cos(a) * radius, "z": sin(a) * tail, "out": Vector2(cos(a) * tail, sin(a) * radius).normalized()})
	return out


## Des bandes que leur shader place lui-même (power_wisp, power_ribbon). Un ruban : [à droite,
## en haut, largeur (m), ondulation (m), retard (s), longueur (part de « life », 1 sans rien)] ;
## il devient UV2 et COLOR. Avec « wisps », COLOR.r est seulement le numéro de la lueur.
## UV.x : d'un bord à l'autre, UV.y : le long.
static func ribbons(list: Array, wisps := false) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rows := RIBBON_ROWS
	for n in list.size():
		var one: Array = [0.0, 0.0] if wisps else list[n]
		var color := Color(float(n) / list.size(), 0, 0) if wisps \
				else Color(one[2] * 2.0, one[3], one[4] * 5.0, one[5] if one.size() > 5 else 1.0)
		for k in rows + 2:
			var along := -0.12 if k == 0 else float(k - 1) / rows # d'abord le bout arrondi, devant
			for side in 2:
				st.set_color(color)
				st.set_uv(Vector2(side, along if wisps else maxf(along, 0.0)))
				st.set_uv2(Vector2(one[0], one[1]))
				st.add_vertex(Vector3.ZERO)
		for k in rows + 1:
			var a := (n * (rows + 2) + k) * 2
			for i: int in [a, a + 1, a + 2, a + 1, a + 3, a + 2]:
				st.add_index(i)
	return st.commit()


## Une aile de cheville, vers l'arrière et le haut, côté droit (+X).
static func wing() -> ArrayMesh:
	if _cache.has("wing"):
		return _cache.wing
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var first := 0
	for n in FEATHERS.size():
		var up := deg_to_rad(FEATHERS[n][1])
		var out := Vector3(0.0, sin(up), cos(up))
		var over := Vector3(0.0, cos(up), -sin(up)) # vers le bord d'attaque
		for k in FEATHER_ROWS + 1:
			var t := float(k) / FEATHER_ROWS
			var at := out * float(FEATHERS[n][0]) * t - over * 0.16 * t * t * float(FEATHERS[n][0]) \
					+ Vector3(0.05 + 0.10 * t + 0.012 * n, 0.0, 0.03)
			var wide: float = FEATHER_WIDE * (0.35 + 1.3 * t * (1.25 - t))
			for side in 2:
				st.set_color(Color(float(n) / FEATHERS.size(), 0, 0))
				st.set_uv(Vector2(side, t))
				st.add_vertex(at + over * wide * (0.5 - side))
		for k in FEATHER_ROWS:
			var a := first + k * 2
			for i: int in [a, a + 1, a + 2, a + 1, a + 3, a + 2]:
				st.add_index(i)
		first += (FEATHER_ROWS + 1) * 2
	_cache.wing = st.commit()
	return _cache.wing


## Le voile d'aurore d'un autel (power_aurora.gdshader) : des rideaux debout, en arc.
static func curtains() -> ArrayMesh:
	if _cache.has("curtains"):
		return _cache.curtains
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cells := CURTAIN_CELLS
	for n in CURTAINS.size():
		var one: Array = CURTAINS[n]
		for row in cells.y + 1:
			var up := pow(float(row) / cells.y, 1.6) # plus serré en bas, où il bouge le moins
			for k in cells.x + 1:
				var along := float(k) / cells.x
				var way := Vector2.from_angle(TAU * (float(one[0]) + float(one[1]) * along)) * float(one[2])
				st.set_color(Color(float(n) / CURTAINS.size(), 0, 0))
				st.set_uv(Vector2(along, up))
				st.add_vertex(Vector3(way.x, lerpf(one[3], one[4], up), way.y))
				if row < cells.y and k < cells.x:
					var a := n * (cells.x + 1) * (cells.y + 1) + row * (cells.x + 1) + k
					for i: int in [a, a + 1, a + cells.x + 1, a + 1, a + cells.x + 2, a + cells.x + 1]:
						st.add_index(i)
	_cache.curtains = st.commit()
	return _cache.curtains


## L'icône d'un pouvoir en relief, de -1 à 1 : chaque facette un peu plus en avant que la
## précédente, pareille devant et derrière.
static func emblem(key: String) -> ArrayMesh:
	var name := "emblem/" + key
	if _cache.has(name):
		return _cache[name]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var shapes: Array = Icons.SHAPES[key]
	for n in shapes.size():
		var tone: float = shapes[n][0]
		var flat: Array = shapes[n][1]
		var points := PackedVector2Array()
		for k in range(0, flat.size(), 2):
			points.append(Vector2(flat[k], -flat[k + 1]))
		var deep := EMBLEM_DEEP.x + EMBLEM_DEEP.y * n
		var index := Geometry2D.triangulate_polygon(points)
		for face: float in [1.0, -1.0]:
			st.set_normal(Vector3(0, 0, face))
			st.set_color(Color(tone / 1.6, 0, 0))
			for k in range(0, index.size(), 3):
				var corners := [points[index[k]], points[index[k + 1]], points[index[k + 2]]]
				if ((corners[1] - corners[0]).cross(corners[2] - corners[0]) > 0.0) == (face > 0.0):
					corners.reverse() # la face se voit de son côté
				for p: Vector2 in corners:
					st.set_uv(p)
					st.add_vertex(Vector3(p.x, p.y, deep * face))
		var turn := 1.0 if Geometry2D.is_polygon_clockwise(points) else -1.0
		for k in points.size():
			var a := points[k]
			var b := points[(k + 1) % points.size()]
			var out := Vector2(b.y - a.y, a.x - b.x).normalized() * -turn
			st.set_normal(Vector3(out.x, out.y, 0))
			st.set_color(Color(tone / 1.6, 1, 0))
			var ring := [Vector3(a.x, a.y, deep), Vector3(b.x, b.y, deep), Vector3(b.x, b.y, -deep), Vector3(a.x, a.y, -deep)]
			for i: int in ([0, 1, 2, 0, 2, 3] if turn > 0.0 else [0, 2, 1, 0, 3, 2]):
				st.set_uv(Vector2(ring[i].x, ring[i].y))
				st.add_vertex(ring[i])
	_cache[name] = st.commit()
	return _cache[name]


## Un carré de 2 × half mètres qui épouse le sol autour de « centre » (repère : ce point).
## ground : (x, z) -> hauteur. Au-delà de « step », en trou ou en bosse, il ne suit plus.
static func carpet(centre: Vector3, half: float, ground: Callable, cells := 10, step := 1.2, lift := 0.07) -> ArrayMesh:
	var points := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for i in cells + 1:
		for j in cells + 1:
			var uv := Vector2(float(j) / cells, float(i) / cells)
			var at := (uv * 2.0 - Vector2.ONE) * half
			var high: float = float(ground.call(centre.x + at.x, centre.z + at.y)) - centre.y if ground.is_valid() else 0.0
			points.append(Vector3(at.x, clampf(high, -step, step) + lift, at.y))
			uvs.append(uv)
			if i < cells and j < cells:
				var a := i * (cells + 1) + j
				index.append_array([a, a + 1, a + cells + 1, a + 1, a + cells + 2, a + cells + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Une lampe sans ombre ni reflet, éteinte.
static func lamp(parent: Node3D, key: String, reach: float) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.light_color = Looks.tint(key).lerp(Looks.core(key), 0.3)
	light.omni_range = reach
	light.omni_attenuation = 1.3
	light.light_specular = 0.0
	light.light_energy = 0.0
	light.distance_fade_enabled = true
	light.distance_fade_begin = 70.0
	light.distance_fade_length = 20.0
	parent.add_child(light)
	return light


## Un vacillement de flamme autour de 1.
static func flicker(clock: float) -> float:
	return 1.0 + 0.10 * sin(clock * 21.0) + 0.07 * sin(clock * 47.0 + 1.3)
