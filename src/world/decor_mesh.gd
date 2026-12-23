extends RefCounted
## Formes du décor des bourgs (PlaceCatalog.PROPS), dessinées dans leur boîte de collision :
## x le long, z vers l'avant. Seuls en sortent des objets minces, petits ou hauts (étal :
## montants et toile ; râtelier : pointes des lances).

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const WOOD := Color(0.45, 0.29, 0.16)
const WOOD_DARK := Color(0.29, 0.18, 0.10)
const PLANK := Color(0.58, 0.41, 0.24)
const CUT := Color(0.83, 0.66, 0.42)
const BARK := Color(0.33, 0.22, 0.13)
const HAY := Color(0.86, 0.69, 0.27)
const IRON := Color(0.30, 0.30, 0.33)
const SACK := Color(0.72, 0.62, 0.44)
const STEEL := Color(0.70, 0.72, 0.76)
const AWNINGS: Array[Color] = [Color(0.72, 0.14, 0.10), Color(0.14, 0.30, 0.62),
		Color(0.16, 0.46, 0.22), Color(0.88, 0.62, 0.12)]
const STRIPE := Color(0.90, 0.86, 0.74)
const GOODS: Array[Color] = [Color(0.80, 0.16, 0.10), Color(0.92, 0.66, 0.14),
		Color(0.36, 0.56, 0.16), Color(0.70, 0.46, 0.22)]


static func build(mb: MeshBuilder, xf: Transform3D, shape: String, size: Vector3, tint: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(tint * 1000003.0)
	var h := size * 0.5
	match shape:
		"cart":
			_cart(mb, xf, size, rng)
		"hay": # bottes empilées
			var w := size.x / 3.0
			for k in 3:
				_bale(mb, xf, Vector3(-h.x + k * w, 0, -h.z), Vector3(-h.x + (k + 1) * w, size.y * 0.5, h.z), rng)
			for k in 2:
				_bale(mb, xf, Vector3(-h.x + (k + 0.5) * w, size.y * 0.5, -h.z * 0.9),
						Vector3(-h.x + (k + 1.5) * w, size.y, h.z * 0.9), rng)
		"barrels":
			var r := size.x / 6.0
			for k in 3:
				var tall := size.y * (1.0 if k != 1 else 0.86)
				_barrel(mb, xf, Vector3(-h.x + r + k * r * 2.0, 0, 0), minf(r, h.z), tall)
		"crates":
			var half := size.x * 0.5
			_crate(mb, xf, Vector3(-h.x, 0, -h.z), Vector3(-0.03, size.y * 0.58, h.z), rng)
			_crate(mb, xf, Vector3(0.03, 0, -h.z), Vector3(h.x, size.y * 0.5, h.z), rng)
			_crate(mb, xf, Vector3(-half * 0.8, size.y * 0.58, -h.z * 0.8),
					Vector3(-half * 0.1, size.y, h.z * 0.7), rng)
			_sack(mb, xf, Vector3(h.x * 0.5, size.y * 0.5, 0), size.z * 0.34)
		"firewood":
			var across := 7
			var r := (size.x - 0.2) / across * 0.5
			var rows := int(size.y / (r * 1.75))
			for row in rows:
				for k in across - row % 2:
					var at := Vector3(-h.x + 0.1 + r * (1 + row % 2) + k * r * 2.0, r + row * r * 1.75, -h.z)
					var lie := xf * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), at)
					mb.cone(lie, Vector3.ZERO, r, r, size.z - 0.04, 6, BARK.lightened(rng.randf_range(0.0, 0.15)))
					mb.cone(lie, Vector3(0, size.z - 0.05, 0), r * 0.75, r * 0.75, 0.04, 6, CUT)
			for x: float in [-h.x, h.x - 0.08]:
				mb.box(xf, Vector3(x, 0, -h.z), Vector3(x + 0.08, size.y, h.z), WOOD_DARK)
		"stall":
			_stall(mb, xf, size, rng)
		"rack": # râtelier d'armes
			mb.box(xf, Vector3(-h.x, 0, -h.z), Vector3(h.x, 0.18, h.z), WOOD_DARK)
			for x: float in [-h.x, h.x - 0.12]:
				mb.box(xf, Vector3(x, 0, -0.08), Vector3(x + 0.12, size.y, 0.08), WOOD)
			for y: float in [size.y * 0.45, size.y - 0.14]:
				mb.box(xf, Vector3(-h.x, y, -0.06), Vector3(h.x, y + 0.1, 0.06), WOOD)
			for k in 5:
				var x := lerpf(-h.x + 0.3, h.x - 0.3, k / 4.0)
				mb.box(xf, Vector3(x - 0.025, 0.18, 0.06), Vector3(x + 0.025, size.y + 0.55, 0.11), PLANK)
				mb.cone(xf, Vector3(x, size.y + 0.55, 0.085), 0.07, 0.0, 0.3, 4, STEEL)
			for x: float in [-h.x * 0.5, h.x * 0.5]:
				var at := xf * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(x, 0.55, 0.1))
				mb.cone(at, Vector3.ZERO, 0.36, 0.32, 0.09, 8, AWNINGS[0])
				mb.cone(at, Vector3(0, 0.09, 0), 0.1, 0.03, 0.07, 8, STEEL)


static func _bale(mb: MeshBuilder, xf: Transform3D, lo: Vector3, hi: Vector3, rng: RandomNumberGenerator) -> void:
	var tone := HAY.darkened(rng.randf_range(-0.05, 0.18))
	mb.box(xf, lo + Vector3(0.02, 0, 0.02), hi - Vector3(0.02, 0.02, 0.02), tone)
	# Liens et brins qui dépassent.
	for share: float in [0.25, 0.75]:
		var x := lerpf(lo.x, hi.x, share)
		mb.box(xf, Vector3(x - 0.02, lo.y, lo.z), Vector3(x + 0.02, hi.y, hi.z), tone.darkened(0.35))
	for k in 5:
		var at := Vector3(rng.randf_range(lo.x, hi.x - 0.2), hi.y - 0.02, rng.randf_range(lo.z, hi.z))
		mb.tri(xf * at, xf * (at + Vector3(0.1, 0, 0)), xf * (at + Vector3(0.2, 0.14, 0.04)), tone.lightened(0.2))
		mb.tri(xf * (at + Vector3(0.1, 0, 0)), xf * at, xf * (at + Vector3(0.2, 0.14, 0.04)), tone.lightened(0.2))


static func _barrel(mb: MeshBuilder, xf: Transform3D, at: Vector3, r: float, height: float) -> void:
	mb.cone(xf, at, r * 0.82, r, height * 0.5, 8, WOOD.lightened(0.05))
	mb.cone(xf, at + Vector3(0, height * 0.5, 0), r, r * 0.82, height * 0.5, 8, WOOD.lightened(0.05))
	for y: float in [0.2, 0.74]:
		mb.cone(xf, at + Vector3(0, height * y, 0), r * 0.98, r * 0.98, 0.07, 8, IRON)


static func _crate(mb: MeshBuilder, xf: Transform3D, lo: Vector3, hi: Vector3, rng: RandomNumberGenerator) -> void:
	var tone := PLANK.darkened(rng.randf_range(0.0, 0.18))
	mb.box(xf, lo + Vector3.ONE * 0.02, hi - Vector3.ONE * 0.02, tone)
	for x: float in [lo.x, hi.x - 0.08]:
		for z: float in [lo.z, hi.z - 0.08]:
			mb.box(xf, Vector3(x, lo.y, z), Vector3(x + 0.08, hi.y, z + 0.08), WOOD_DARK)
	for y: float in [lo.y, hi.y - 0.08]:
		mb.box(xf, Vector3(lo.x, y, lo.z + 0.01), Vector3(hi.x, y + 0.08, hi.z - 0.01), WOOD)


static func _sack(mb: MeshBuilder, xf: Transform3D, at: Vector3, r: float) -> void:
	mb.cone(xf, at, r, r * 0.9, r * 0.9, 6, SACK)
	mb.cone(xf, at + Vector3(0, r * 0.9, 0), r * 0.9, r * 0.3, r * 0.5, 6, SACK.lightened(0.08))
	mb.cone(xf, at + Vector3(0, r * 1.4, 0), r * 0.25, r * 0.4, r * 0.25, 6, SACK.darkened(0.2))


## Charrette chargée : deux roues, un plateau à ridelles, du rangement dessous.
static func _cart(mb: MeshBuilder, xf: Transform3D, size: Vector3, rng: RandomNumberGenerator) -> void:
	var h := size * 0.5
	var deck := size.y * 0.42
	mb.box(xf, Vector3(-h.x, deck, -h.z + 0.16), Vector3(h.x * 0.72, deck + 0.14, h.z - 0.16), WOOD)
	for z: float in [-h.z + 0.16, h.z - 0.22]:
		mb.box(xf, Vector3(-h.x, deck + 0.3, z), Vector3(h.x * 0.72, deck + 0.4, z + 0.06), PLANK)
		for k in 4:
			var x := lerpf(-h.x, h.x * 0.72 - 0.07, k / 3.0)
			mb.box(xf, Vector3(x, deck + 0.14, z), Vector3(x + 0.07, deck + 0.4, z + 0.06), WOOD_DARK)
		# Brancards jusqu'au bout de la boîte.
		mb.box(xf, Vector3(h.x * 0.6, deck, z), Vector3(h.x, deck + 0.08, z + 0.06), WOOD_DARK)
	mb.box(xf, Vector3(h.x - 0.14, 0, -0.06), Vector3(h.x - 0.04, deck, 0.06), WOOD_DARK)
	var r := size.y * 0.46
	for side: float in [-1.0, 1.0]:
		var wheel := xf * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(-h.x * 0.25, r, side * (h.z - 0.07)))
		mb.cone(wheel, Vector3(0, -0.07, 0), r, r, 0.14, 10, WOOD_DARK)
		mb.cone(wheel, Vector3(0, -0.08, 0), r * 0.74, r * 0.74, 0.16, 10, PLANK.darkened(0.1))
		mb.cone(wheel, Vector3(0, -0.1, 0), r * 0.18, r * 0.18, 0.2, 6, IRON)
		for k in 4:
			var spoke := wheel * Transform3D(Basis(Vector3.UP, k * PI / 4.0), Vector3.ZERO)
			mb.box(spoke, Vector3(-r * 0.8, -0.085, -0.04), Vector3(r * 0.8, 0.085, 0.04), WOOD_DARK)
	_crate(mb, xf, Vector3(-h.x * 0.9, 0, -h.z * 0.55), Vector3(h.x * 0.4, deck, h.z * 0.55), rng)
	if rng.randf() < 0.5: # du foin
		_bale(mb, xf, Vector3(-h.x * 0.92, deck + 0.14, -h.z + 0.24), Vector3(h.x * 0.1, size.y, h.z - 0.24), rng)
		_sack(mb, xf, Vector3(h.x * 0.42, deck + 0.14, 0), size.z * 0.2)
	else: # des sacs
		for k in 3:
			_sack(mb, xf, Vector3(-h.x * 0.65 + k * h.x * 0.5, deck + 0.14, (k % 2) * 0.2 - 0.1), size.z * 0.23)


## Étal : comptoir plein, marchandises, quatre montants et une toile rayée qui penche.
static func _stall(mb: MeshBuilder, xf: Transform3D, size: Vector3, rng: RandomNumberGenerator) -> void:
	var h := size * 0.5
	var cloth := AWNINGS[rng.randi() % AWNINGS.size()]
	mb.box(xf, Vector3(-h.x + 0.04, 0, -h.z + 0.04), Vector3(h.x - 0.04, size.y - 0.08, h.z - 0.04), PLANK.darkened(0.2))
	mb.box(xf, Vector3(-h.x, size.y - 0.08, -h.z), Vector3(h.x, size.y, h.z), PLANK)
	mb.quad(xf * Vector3(-h.x, 0.3, h.z), xf * Vector3(h.x, 0.3, h.z), xf * Vector3(h.x, size.y - 0.08, h.z),
			xf * Vector3(-h.x, size.y - 0.08, h.z), cloth.darkened(0.1))
	for k in 4: # tas de marchandises
		var x := lerpf(-h.x + 0.35, h.x - 0.35, k / 3.0)
		var color := GOODS[(k + int(rng.seed)) % GOODS.size()]
		mb.box(xf, Vector3(x - 0.24, size.y, -h.z * 0.5), Vector3(x + 0.24, size.y + 0.08, h.z * 0.7), WOOD_DARK)
		for n in 4:
			mb.blob(xf * Vector3(x - 0.12 + (n % 2) * 0.24, size.y + 0.14, -h.z * 0.1 + (n / 2) * h.z * 0.45),
					Vector3.ONE * 0.11, color.lightened(rng.randf_range(0.0, 0.15)))
	for x: float in [-h.x, h.x - 0.08]:
		mb.box(xf, Vector3(x, size.y, -h.z), Vector3(x + 0.08, 2.5, -h.z + 0.08), WOOD_DARK)
		mb.box(xf, Vector3(x, size.y, h.z - 0.08), Vector3(x + 0.08, 2.15, h.z), WOOD_DARK)
	var stripes := 7
	for k in stripes:
		var x0 := -h.x - 0.15 + k * (size.x + 0.3) / stripes
		var x1 := x0 + (size.x + 0.3) / stripes
		var color := cloth if k % 2 == 0 else STRIPE
		var a := xf * Vector3(x0, 2.14, h.z + 0.25)
		var b := xf * Vector3(x1, 2.14, h.z + 0.25)
		var c := xf * Vector3(x1, 2.55, -h.z - 0.1)
		var d := xf * Vector3(x0, 2.55, -h.z - 0.1)
		mb.quad(a, b, c, d, color)
		mb.quad(d, c, b, a, color.darkened(0.3))
		# Feston au bord avant.
		var low := xf * Vector3((x0 + x1) * 0.5, 1.92, h.z + 0.25)
		mb.tri(a, low, b, color.darkened(0.08))
		mb.tri(b, low, a, color.darkened(0.3))
