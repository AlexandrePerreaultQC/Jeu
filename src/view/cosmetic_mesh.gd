extends RefCounted
## Les formes plates de la personnalisation (cosmetics.gd) : l'écu des boucliers et le motif vu de loin. Sur l'habit, l'armure
## et le sac, le blason est peint (body_parts.gd).

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")

const BORDER := Color(0.08, 0.06, 0.05)
const LAYER := 0.004
## L'écu sur un bouclier, par niveau : demi-taille et avancée de sa face devant la plaque (m).
const ON_SHIELD: Array[Dictionary] = [
	{"half": Vector2(0.165, 0.185), "out": 0.056},
	{"half": Vector2(0.165, 0.185), "out": 0.066},
	{"half": Vector2(0.20, 0.24), "out": 0.053},
	{"half": Vector2(0.23, 0.29), "out": 0.066},
]
const PLAQUE := 0.045 ## épaisseur de cet écu : sa tranche rejoint la plaque bombée

static var _cache := {}


## Ajoute une forme plate. « place » mène du plan (droite, haut) à la maille ; la droite est
## celle de qui regarde la face, les triangles sont donc tournés dans le bon sens.
static func flat(mb: MeshBuilder, outline: Array, color: Color, place: Callable) -> void:
	var points := PackedVector2Array(outline)
	var found := Geometry2D.triangulate_polygon(points)
	for i in range(0, found.size(), 3):
		var a := points[found[i]]
		var b := points[found[i + 1]]
		var c := points[found[i + 2]]
		if (b - a).cross(c - a) < 0.0:
			var swap := b
			b = c
			c = swap
		mb.tri(place.call(a), place.call(b), place.call(c), color)


## L'écu d'un blason, debout dans le plan z, face à -z (front) ou à +z.
static func escutcheon(mb: MeshBuilder, crest: String, centre: Vector3, half: Vector2, front: bool) -> void:
	var entry: Dictionary = Cosmetics.CRESTS[crest]
	if not entry.has("shapes"):
		return
	var way := -1.0 if front else 1.0 # la droite de qui regarde : -x devant, +x derrière
	var layer := func(depth: int, grow: float) -> Callable:
		return func(p: Vector2) -> Vector3:
			return centre + Vector3(p.x * half.x * grow * way, p.y * half.y * grow, depth * LAYER * way)
	flat(mb, Cosmetics.ESCUTCHEON, BORDER, layer.call(0, 1.16))
	flat(mb, Cosmetics.ESCUTCHEON, entry.field, layer.call(1, 1.0))
	for shape: Array in entry.shapes:
		flat(mb, shape, entry.ink, layer.call(2, 0.86))


## Bouclier au blason : l'écu y remplace la bosse ou la croix de métal, qui le cacheraient.
## Sans blason, le bouclier garde ses ornements.
static func shield(level: int, crest: String) -> ArrayMesh:
	if not Cosmetics.CRESTS[crest].has("shapes"):
		return LootView.shield_mesh(level)
	var key := "shield/%d/%s" % [level, crest]
	if not _cache.has(key):
		var entry: Dictionary = ON_SHIELD[clampi(level, 1, ON_SHIELD.size()) - 1]
		var mb := MeshBuilder.new()
		var centre := Vector3(0, 0, -entry.out)
		var rim: Array[Vector3] = []
		for p: Vector2 in Cosmetics.ESCUTCHEON: # même contour que le bord dans escutcheon()
			rim.append(centre + Vector3(-p.x * entry.half.x, p.y * entry.half.y, 0) * 1.16)
			rim[-1].z = centre.z
		var back := Vector3(0, 0, PLAQUE)
		for k in rim.size():
			var a := rim[k]
			var b := rim[(k + 1) % rim.size()]
			mb.quad(a, b, b + back, a + back, BORDER)
		escutcheon(mb, crest, centre, entry.half, true)
		var mesh: ArrayMesh = LootView.shield_mesh(level, true).duplicate()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, mb.mesh(LootView.material()).surface_get_arrays(0))
		mesh.surface_set_material(1, LootView.material())
		_cache[key] = mesh
	return _cache[key]


## Le motif d'une tenue, devant et derrière. half_width et depth : la face du buste en bas
## (y = bottom) et en haut (y = top).
static func pattern(mb: MeshBuilder, name: String, color: Color, bottom: float, top: float,
		half_width := Vector2(0.232, 0.284), depth := Vector2(0.153, 0.173)) -> void:
	for shape: Array in Cosmetics.PATTERNS[name]:
		for way: float in [-1.0, 1.0]:
			flat(mb, shape, color, func(p: Vector2) -> Vector3:
				return Vector3(p.x * way * lerpf(half_width.x, half_width.y, p.y),
						lerpf(bottom, top, p.y), way * lerpf(depth.x, depth.y, p.y)))
