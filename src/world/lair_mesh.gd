extends RefCounted
## Dessin des rochers, pierres levées, murs brisés et tombes des repaires. Chaque forme
## remplit sa boîte de collision ; les pointes et surplombs sont au-dessus des têtes.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Surface := preload("res://src/view/surface_settings.gd")

const ROCK := Color(0.36, 0.34, 0.33, Surface.RAW_ROCK)
const MOSS := Color(0.27, 0.34, 0.20, Surface.RAW_ROCK)
const STONE := Color(0.55, 0.55, 0.58, Surface.RAW_ROCK)
const RUIN := Color(0.42, 0.40, 0.42, Surface.RAW_ROCK)
const RUNE := Color(0.45, 0.85, 1.0)
const DIRT := Color(0.30, 0.22, 0.14)
const BONE := Color(0.82, 0.79, 0.68)
const RUST := Color(0.36, 0.27, 0.22)
const DEADWOOD := Color(0.33, 0.28, 0.23)


static func build(mb: MeshBuilder, xf: Transform3D, shape: String, size: Vector3, tint: float, rock := ROCK) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(tint * 1000000.0)
	var h := size * 0.5
	match shape:
		"rockwall": # paroi d'une caverne : sans surplomb, la caméra la longe
			var x := -h.x
			while x < h.x - 0.01:
				var w := minf(rng.randf_range(1.6, 2.6), h.x - x)
				var top := size.y * rng.randf_range(0.6, 1.0)
				_block(mb, xf, rng, Vector3(x, -1.0, -h.z + rng.randf_range(0.0, 0.6)), Vector3(x + w, top, h.z),
						ROCK.darkened(rng.randf_range(-0.05, 0.3)))
				x += w
		"crag": # colonnes de roche irrégulières, surplomb vers la salle (-z) au-dessus de 6 m
			var x := -h.x
			while x < h.x - 0.01:
				var w := minf(rng.randf_range(1.6, 2.6), h.x - x)
				var top := size.y * rng.randf_range(0.82, 1.0)
				var shade := rock.darkened(rng.randf_range(-0.08, 0.18))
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
		"mound": # la terre remuée d'une tombe
			_block(mb, xf, rng, Vector3(-h.x, -0.2, -h.z), Vector3(h.x, size.y * 0.6, h.z), DIRT)
			_block(mb, xf, rng, Vector3(-h.x * 0.65, size.y * 0.6, -h.z * 0.8), Vector3(h.x * 0.65, size.y, h.z * 0.8),
					DIRT.darkened(0.15))
		"bones": # ossements épars : quelques os et parfois un crâne
			for k in 5:
				var turned := xf * Transform3D(Basis(Vector3.UP, rng.randf() * TAU),
						Vector3(rng.randf_range(-h.x, h.x) * 0.7, 0.0, rng.randf_range(-h.z, h.z) * 0.7))
				var long := rng.randf_range(0.35, 0.8)
				mb.box(turned, Vector3(-long * 0.5, 0.0, -0.04), Vector3(long * 0.5, 0.09, 0.04), BONE.darkened(rng.randf() * 0.2))
				for end: float in [-long * 0.5, long * 0.5]:
					mb.box(turned, Vector3(end - 0.05, 0.0, -0.08), Vector3(end + 0.05, 0.11, 0.08), BONE)
			if rng.randf() < 0.6:
				_block(mb, xf, rng, Vector3(-0.17, 0.0, -0.19), Vector3(0.17, 0.3, 0.19), BONE)
				for side: float in [-0.08, 0.08]:
					mb.box(xf, Vector3(side - 0.045, 0.13, -0.2), Vector3(side + 0.045, 0.21, -0.17), DEADWOOD.darkened(0.6))
		"relic": # une épée ou une lance plantée de travers, abandonnée là
			var lean := xf * Transform3D(Basis(Vector3(1, 0, 0), rng.randf_range(-0.35, 0.35))
					* Basis(Vector3(0, 0, 1), rng.randf_range(-0.35, 0.35)), Vector3.ZERO)
			mb.box(lean, Vector3(-0.06, -0.2, -0.015), Vector3(0.06, size.y * 0.7, 0.015), RUST.lightened(0.15))
			mb.box(lean, Vector3(-0.22, size.y * 0.7, -0.04), Vector3(0.22, size.y * 0.76, 0.04), RUST)
			mb.box(lean, Vector3(-0.035, size.y * 0.76, -0.035), Vector3(0.035, size.y, 0.035), DEADWOOD)
		"deadtree": # un tronc nu et ses moignons de branches
			_block(mb, xf, rng, Vector3(-0.24, -0.4, -0.24), Vector3(0.24, size.y * 0.55, 0.24), DEADWOOD)
			_block(mb, xf, rng, Vector3(-0.15, size.y * 0.55, -0.15), Vector3(0.15, size.y, 0.15), DEADWOOD.darkened(0.1))
			for k in 4:
				var at := Transform3D(Basis(Vector3.UP, k * PI * 0.5 + rng.randf()) * Basis(Vector3(0, 0, 1), rng.randf_range(0.35, 0.9)),
						Vector3(0, size.y * rng.randf_range(0.45, 0.85), 0))
				var long := rng.randf_range(0.8, 1.9)
				mb.box(xf * at, Vector3(0.0, -0.07, -0.07), Vector3(long, 0.07, 0.07), DEADWOOD.darkened(0.15))
				mb.box(xf * at, Vector3(long * 0.6, 0.0, -0.04), Vector3(long * 0.68, long * 0.45, 0.04), DEADWOOD.darkened(0.15))
		"grave":
			mb.box(xf, Vector3(-h.x, -0.3, -h.z), Vector3(h.x, 0.35, h.z), RUIN.darkened(0.2))
			mb.box(xf, Vector3(-h.x * 0.7, 0.35, -h.z * 0.5), Vector3(h.x * 0.7, size.y * 0.8, h.z * 0.5), RUIN)
			mb.box(xf, Vector3(-h.x * 0.45, size.y * 0.8, -h.z * 0.5), Vector3(h.x * 0.45, size.y, h.z * 0.5), RUIN)
			mb.box(xf, Vector3(-0.06, size.y * 0.35, -h.z * 0.55), Vector3(0.06, size.y * 0.75, h.z * 0.55), RUIN.darkened(0.45))
			mb.box(xf, Vector3(-0.28, size.y * 0.58, -h.z * 0.55), Vector3(0.28, size.y * 0.66, h.z * 0.55), RUIN.darkened(0.45))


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
