extends RefCounted
## Verdure des maisons : lierre grimpant et jardinières. Affichage seul, dans le menu dessin.
## Ce que porte une maison est dans « greenery » de home_catalog.gd :
## ivy : part des murs où grimpe du lierre ; boxes : part des fenêtres fleuries.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const FacadeMesh := preload("res://src/world/facade_mesh.gd")

const LEAF := Color(0.24, 0.42, 0.16)
const LEAF_LIGHT := Color(0.42, 0.58, 0.24)
const BOX := Color(0.42, 0.27, 0.15)
const PETALS: Array[Color] = [Color(0.86, 0.20, 0.20), Color(0.95, 0.76, 0.24),
		Color(0.93, 0.91, 0.86), Color(0.72, 0.44, 0.82)]
const IVY_LEAVES := 95       ## feuilles pour un pied de lierre de 2,5 m²
const IVY_WIDE := [1.2, 2.6] ## mètres au pied
const EDGE := 0.12          ## mètres libres autour des ouvertures
const IVY_TALL := [0.55, 0.95] ## part de la hauteur du mur


static func build(mb: MeshBuilder, xf: Transform3D, b: Dictionary, plan: Dictionary, spec: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([b.tint, "verdure"])
	var petals: Color = PETALS[rng.randi() % PETALS.size()] # une maison, une couleur
	for face: Dictionary in plan.faces:
		var f := FacadeMesh.frame(xf, face)
		var turn: float = FacadeMesh.TURN[face.side]
		var mid: float = (face.from + face.to) * 0.5
		for w: Dictionary in face.windows:
			if rng.randf() < float(spec.get("boxes", 0.0)):
				_box(mb, f, (w.at - mid) * turn, w.w * 0.5, w.lo, petals, rng)
		if face.lo == 0.0 and rng.randf() < float(spec.get("ivy", 0.0)):
			var spans: Array[Rect2] = []
			for r: Rect2 in face.spans:
				if minf(r.size.x, r.size.y) > EDGE * 2.0:
					spans.append(Rect2((r.position.x - mid) if turn > 0.0 else (mid - r.end.x),
							r.position.y, r.size.x, r.size.y).grow(-EDGE))
			_ivy(mb, f, spans, (face.to - face.from) * 0.5, face.hi, rng)


## Bac de bois sous la fenêtre ; rien ne dépasse de l'appui : on voit et on tire comme avant.
static func _box(mb: MeshBuilder, f: Transform3D, x: float, r: float, sill: float, petals: Color,
		rng: RandomNumberGenerator) -> void:
	mb.box(f, Vector3(x - r, sill - 0.36, 0.05), Vector3(x + r, sill - 0.14, 0.36), BOX)
	var count := maxi(int(r * 2.0 / 0.13), 3)
	for k in count:
		var at := Vector3(x - r + (k + 0.5) * r * 2.0 / count, sill - 0.14, rng.randf_range(0.17, 0.30))
		_leaf(mb, f, at + Vector3(0, 0.03, 0.03), 0.10, rng, LEAF.lerp(LEAF_LIGHT, rng.randf()))
		if k % 3 != 2:
			_leaf(mb, f, at + Vector3(0, 0.08, 0.05), 0.075, rng, petals.darkened(rng.randf() * 0.15))


## Le lierre part d'un coin du mur et s'effile en montant, sans couvrir portes ni fenêtres.
static func _ivy(mb: MeshBuilder, f: Transform3D, spans: Array[Rect2], half: float, height: float,
		rng: RandomNumberGenerator) -> void:
	var wide := rng.randf_range(IVY_WIDE[0], IVY_WIDE[1])
	var tall := height * rng.randf_range(IVY_TALL[0], IVY_TALL[1])
	var side := -1.0 if rng.randf() < 0.5 else 1.0
	for k in int(IVY_LEAVES * wide * tall / 2.5):
		var up := 1.0 - sqrt(rng.randf()) # plus serré au pied
		var reach := wide * (1.0 - up) * (0.8 + 0.2 * sin(up * 17.0))
		var p := Vector2(side * (half - 0.05 - rng.randf() * reach), 0.05 + up * tall)
		if not spans.any(func(r: Rect2) -> bool: return r.has_point(p)):
			continue
		_leaf(mb, f, Vector3(p.x, p.y, 0.10 + rng.randf() * 0.07), rng.randf_range(0.13, 0.25), rng,
				LEAF.lerp(LEAF_LIGHT, clampf(up * 0.6 + rng.randf_range(-0.2, 0.45), 0.0, 1.0)))


## Une feuille en losange, pliée au milieu, tournée vers le dehors.
static func _leaf(mb: MeshBuilder, f: Transform3D, at: Vector3, size: float, rng: RandomNumberGenerator,
		color: Color) -> void:
	var tilt := Transform3D(Basis(Vector3.FORWARD, rng.randf_range(-0.9, 0.9)) \
			* Basis(Vector3.RIGHT, rng.randf_range(-0.6, 0.2)), at)
	var top := f * tilt * Vector3(0, size, -0.02)
	var foot := f * tilt * Vector3(0, -size, 0.0)
	mb.tri(foot, f * tilt * Vector3(size * 0.75, 0, -0.03), top, color)
	mb.tri(foot, top, f * tilt * Vector3(-size * 0.75, 0, -0.03), color.darkened(0.12))
