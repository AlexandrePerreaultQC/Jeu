extends RefCounted
## Le plan (deck_plan.gd) des ouvrages des villages côtiers où l'on monte : la taverne-navire et les pontons.
## Tout est déjà dessiné par le modèle : ici, seulement ce qui porte et ce qui arrête. Repère de l'ouvrage :
## son milieu, sol à y = 0. Aucun nœud de scène.

const Catalog := preload("res://src/world/coast_catalog.gd")

const MADE := "made"       ## « draw » d'un plancher de bois que le modèle dessine
const RAIL_THICK := 0.16   ## épaisseur du bastingage
const RAIL_PIECES := 7     ## le bastingage suit la courbe de la coque en autant de morceaux par bord


static func makes(kind: String) -> bool:
	return Catalog.DECKS.has(kind)


## Complète un plan vide.
static func build(plan: Dictionary, b: Dictionary) -> void:
	var spec: Dictionary = Catalog.DECKS[b.kind]
	var s: Vector3 = b.size
	var h := s * 0.5
	var walk := PackedVector3Array()
	if spec.has("bow"):
		_hull(plan, spec, s)
	else:
		_slab(plan, Rect2(-h.x, -h.z, s.x, s.z), s.y)
	for hull: Array in spec.get("moored", []):
		_slab(plan, Rect2(hull[0], hull[1], hull[2] - hull[0], hull[3] - hull[1]), s.y - float(spec.level) + float(hull[4]))
	for block: Array in spec.get("blocks", []):
		_rail(plan, block[0], block[1], block[2], block[3], s.y, s.y + float(block[4]))
	for p: Vector2 in spec.walk:
		walk.append(Vector3(p.x, _level(spec, s, p), p.y))
	for k in walk.size():
		plan.nodes.append(walk[k])
		if k > 0:
			plan.links.append(Vector2i(k - 1, k))
	plan.entries.append(0)
	for p: Vector2 in spec.get("spots", []):
		plan.spots.append(Vector3(p.x, s.y, p.y))


## Hauteur du passage en p : le pont, la passerelle ou le sol au pied.
static func _level(spec: Dictionary, s: Vector3, p: Vector2) -> float:
	if spec.has("gangway"):
		var foot: Vector3 = spec.gangway
		return s.y * clampf((foot.x - p.x) / (foot.x - s.x * 0.5), 0.0, 1.0)
	return s.y


## Un bloc plein dont le dessus se foule.
static func _slab(plan: Dictionary, area: Rect2, top: float) -> void:
	plan.rails.append({"box": AABB(Vector3(area.position.x, 0.0, area.position.y),
			Vector3(area.size.x, top - 0.02, area.size.y)), "draw": "", "solid": true})
	plan.floors.append({"box": AABB(Vector3(area.position.x, top, area.position.y),
			Vector3(area.size.x, 0.0, area.size.y)), "draw": MADE})


static func _rail(plan: Dictionary, x0: float, z0: float, x1: float, z1: float, low: float, high: float) -> void:
	plan.rails.append({"box": AABB(Vector3(x0, low, z0), Vector3(x1 - x0, high - low, z1 - z0)),
			"draw": "", "solid": true})


## La coque, tranche par tranche : pleine jusqu'au pont, bordée d'un bastingage ouvert devant la passerelle.
static func _hull(plan: Dictionary, spec: Dictionary, s: Vector3) -> void:
	var deck := s.y
	var top: float = deck + float(spec.rail)
	var gate: Vector2 = spec.gate
	var step := s.z / RAIL_PIECES
	for k in RAIL_PIECES:
		var z0 := -s.z * 0.5 + k * step
		var z1 := z0 + step
		var share := absf((z0 + z1) * 0.5) / (s.z * 0.5)
		var half: float = s.x * 0.5 * lerpf(1.0, spec.bow, share * share)
		_slab(plan, Rect2(-half, z0, half * 2.0, step), deck)
		_rail(plan, -half, z0, -half + RAIL_THICK, z1, deck, top)
		for part: Vector2 in [Vector2(z0, minf(z1, gate.x)), Vector2(maxf(z0, gate.y), z1)]:
			if part.y - part.x > 0.05:
				_rail(plan, half - RAIL_THICK, part.x, half, part.y, deck, top)
	var end: float = s.x * 0.5 * float(spec.bow)
	for z: float in [-s.z * 0.5, s.z * 0.5 - RAIL_THICK]:
		_rail(plan, -end, z, end, z + RAIL_THICK, deck, top)
	var foot: Vector3 = spec.gangway
	plan.ramps.append({"x0": s.x * 0.5 - 0.1, "x1": foot.x, "z0": foot.y - foot.z, "z1": foot.y + foot.z,
			"y0": deck, "y1": 0.0, "base": -0.6, "draw": MADE})
