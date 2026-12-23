extends RefCounted
## Les formes plates de la personnalisation (cosmetics.gd) : écu et motif de tunique.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")

const BADGE := Vector2(0.11, 0.13) ## demi-largeur et demi-hauteur de l'écu sur le corps
const BADGE_Y := 1.19
const BARE_Z := 0.178              ## devant la tunique
const ARMOR_Z := 0.228             ## devant le plastron et son arête
const BORDER := Color(0.08, 0.06, 0.05)
const LAYER := 0.004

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


## Écu sur la poitrine et dans le dos, par-dessus la tunique ou le plastron. null sans blason.
static func badges(crest: String, armored: bool) -> ArrayMesh:
	var key := "badges/%s/%d" % [crest, int(armored)]
	if not _cache.has(key):
		var mb := MeshBuilder.new()
		var z := ARMOR_Z if armored else BARE_Z
		escutcheon(mb, crest, Vector3(0, BADGE_Y, -z), BADGE, true)
		escutcheon(mb, crest, Vector3(0, BADGE_Y, z), BADGE, false)
		_cache[key] = null if mb.is_empty() else mb.mesh(LootView.material())
	return _cache[key]


## Un seul écu (bouclier, sac, aperçu), face à -z ou à +z.
static func badge(crest: String, half: Vector2, front: bool) -> ArrayMesh:
	var key := "badge/%s/%s/%d" % [crest, half, int(front)]
	if not _cache.has(key):
		var mb := MeshBuilder.new()
		escutcheon(mb, crest, Vector3.ZERO, half, front)
		_cache[key] = null if mb.is_empty() else mb.mesh(LootView.material())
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
