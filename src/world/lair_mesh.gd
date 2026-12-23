extends RefCounted
## Dessin des rochers, pierres levées, murs brisés et tombes des repaires. Chaque forme
## remplit sa boîte de collision ; les pointes et surplombs sont au-dessus des têtes.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const ROCK := Color(0.36, 0.34, 0.33)
const MOSS := Color(0.27, 0.34, 0.20)
const STONE := Color(0.55, 0.55, 0.58)
const RUIN := Color(0.42, 0.40, 0.42)
const RUNE := Color(0.45, 0.85, 1.0)


static func build(mb: MeshBuilder, xf: Transform3D, shape: String, size: Vector3, tint: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(tint * 1000000.0)
	var h := size * 0.5
	match shape:
		"crag": # colonnes de roche irrégulières, surplomb vers la salle (-z) au-dessus de 6 m
			var x := -h.x
			while x < h.x - 0.01:
				var w := minf(rng.randf_range(1.6, 2.6), h.x - x)
				var top := size.y * rng.randf_range(0.82, 1.0)
				var shade := ROCK.darkened(rng.randf_range(-0.08, 0.18))
				_block(mb, xf, rng, Vector3(x, -1.0, -h.z), Vector3(x + w, top, h.z), shade)
				_block(mb, xf, rng, Vector3(x, top, -h.z * 0.6), Vector3(x + w, top + rng.randf_range(0.6, 2.8), h.z * 0.7),
						shade.lightened(0.06))
				if rng.randf() < 0.4:
					mb.box(xf, Vector3(x, top - 0.1, -h.z * 0.9), Vector3(x + w, top + 0.15, 0.0), MOSS)
				if size.y > 7.0 and rng.randf() < 0.45:
					var y := rng.randf_range(5.6, size.y - 0.9)
					_block(mb, xf, rng, Vector3(x, y, -h.z - rng.randf_range(0.8, 2.0)), Vector3(x + w, y + 1.0, -h.z + 0.2),
							shade.darkened(0.15))
				x += w
		"boulder":
			_block(mb, xf, rng, Vector3(-h.x, -0.5, -h.z), Vector3(h.x, size.y * 0.55, h.z), ROCK)
			_block(mb, xf, rng, Vector3(-h.x * 0.8, size.y * 0.55, -h.z * 0.8), Vector3(h.x * 0.7, size.y, h.z * 0.75),
					ROCK.lightened(0.08))
		"menhir": # pierre levée, pointe au sommet, runes sur les deux faces
			_block(mb, xf, rng, Vector3(-h.x, -0.5, -h.z), Vector3(h.x, size.y * 0.7, h.z), STONE)
			_block(mb, xf, rng, Vector3(-h.x * 0.75, size.y * 0.7, -h.z * 0.8), Vector3(h.x * 0.75, size.y, h.z * 0.8),
					STONE.darkened(0.1))
			for z: float in [-h.z - 0.02, h.z - 0.02]:
				for k in 3:
					var y := 1.3 + k * 0.6
					var x := rng.randf_range(-0.3, 0.0)
					mb.box(xf, Vector3(x, y, z), Vector3(x + rng.randf_range(0.15, 0.4), y + 0.1, z + 0.04), RUNE)
		"ruinwall":
			var x := -h.x
			while x < h.x - 0.01:
				var w := minf(rng.randf_range(0.9, 1.7), h.x - x)
				_block(mb, xf, rng, Vector3(x, -0.5, -h.z), Vector3(x + w, size.y * rng.randf_range(0.6, 1.0), h.z),
						RUIN.darkened(rng.randf_range(0.0, 0.2)))
				x += w
		"grave":
			mb.box(xf, Vector3(-h.x, -0.3, -h.z), Vector3(h.x, 0.35, h.z), RUIN.darkened(0.2))
			mb.box(xf, Vector3(-h.x * 0.7, 0.35, -h.z * 0.5), Vector3(h.x * 0.7, size.y * 0.8, h.z * 0.5), RUIN)
			mb.box(xf, Vector3(-h.x * 0.45, size.y * 0.8, -h.z * 0.5), Vector3(h.x * 0.45, size.y, h.z * 0.5), RUIN)
			mb.box(xf, Vector3(-0.06, size.y * 0.35, -h.z * 0.55), Vector3(0.06, size.y * 0.75, h.z * 0.55), RUIN.darkened(0.45))
			mb.box(xf, Vector3(-0.28, size.y * 0.58, -h.z * 0.55), Vector3(0.28, size.y * 0.66, h.z * 0.55), RUIN.darkened(0.45))


## Voûte d'une caverne (spec.roof) : des dalles de roche qui avancent de l'enceinte vers le
## milieu, à des longueurs inégales, avec des stalactites à leur bord. Rend les dalles
## [Transform3D, taille] pour la collision qui retient la caméra dessous ; la simulation
## les ignore : rien n'y arrête une flèche ni un coup.
static func roof(mb: MeshBuilder, centre: Vector3, turn: float, spec: Dictionary) -> Array:
	var cover: Dictionary = spec.roof
	var count: int = spec.ring.count
	var rng := RandomNumberGenerator.new()
	rng.seed = int(turn * 1000000.0)
	var out := float(spec.radius) + float(spec.ring.size.z) * 0.5
	var slabs := []
	for k in count:
		var a := turn + k * TAU / count
		# -z local vers le milieu de la salle, comme les rochers de l'enceinte.
		var xf := Transform3D(Basis(Vector3.UP, PI * 0.5 - a), centre)
		var inner := float(cover.inner) + rng.randf_range(0.0, 3.5)
		var low := float(cover.height) + rng.randf_range(0.0, 0.5) \
				+ (float(cover.arch) if k in spec.ring.gaps else 0.0)
		var high := low + float(cover.thick) * rng.randf_range(0.7, 1.3)
		var wide := out * tan(PI / count) + 0.15
		var thin := inner * tan(PI / count) + 0.15
		var shade := ROCK.darkened(rng.randf_range(0.2, 0.45))
		# Le bord du milieu est plus haut et plus mince.
		mb.hexa(xf, [Vector3(-thin, low + 0.5, inner), Vector3(thin, low + 0.5, inner),
				Vector3(wide, low, out), Vector3(-wide, low, out)],
				[Vector3(-thin, high, inner), Vector3(thin, high, inner),
				Vector3(wide, high + 0.8, out), Vector3(-wide, high + 0.8, out)], shade)
		for i in 3:
			var at := Vector3(rng.randf_range(-thin, thin) * 0.8, low + 0.55, inner + rng.randf_range(0.3, 4.0))
			mb.cone(xf, at - Vector3.UP * rng.randf_range(0.6, 1.3), 0.0, rng.randf_range(0.2, 0.45),
					1.4, 5, shade.darkened(0.1))
		var size := Vector3(thin * 2.0, high - low - 0.5, out - inner)
		slabs.append([xf * Transform3D(Basis.IDENTITY, Vector3(0, (low + 0.5 + high) * 0.5, (inner + out) * 0.5)), size])
	return slabs


## Un bloc dont les coins du haut sont tirés au sort : une face de roche, pas une caisse.
static func _block(mb: MeshBuilder, xf: Transform3D, rng: RandomNumberGenerator, a: Vector3, b: Vector3,
		color: Color) -> void:
	var j := minf(0.35, minf(b.x - a.x, b.z - a.z) * 0.2)
	var low: Array = [Vector3(a.x, a.y, a.z), Vector3(b.x, a.y, a.z), Vector3(b.x, a.y, b.z), Vector3(a.x, a.y, b.z)]
	var high: Array = []
	for p: Vector3 in low:
		var inward := Vector3(signf((a.x + b.x) * 0.5 - p.x), 0, signf((a.z + b.z) * 0.5 - p.z))
		high.append(Vector3(p.x, b.y + rng.randf_range(-j, j), p.z) + inward * rng.randf_range(0.0, j))
	mb.hexa(xf, low, high, color)
