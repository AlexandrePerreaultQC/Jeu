extends RefCounted
## Les formes du corps humain, les mêmes pour le joueur, les bots et les habitants :
## membres fuselés, tête à pans, cheveux ou capuchon. Apparence seule : la capsule de
## visée et les tailles de jeu sont ailleurs et ne changent pas. Armures, blasons et
## tenues se posent dessus : ne pas dépasser ces cotes.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const SKIN := Color(0.87, 0.68, 0.53)
const HAIR := Color(0.33, 0.21, 0.11)
const EYES := Color(0.14, 0.09, 0.06)
const LEATHER := Color(0.30, 0.19, 0.11)
const BUCKLE := Color(0.80, 0.66, 0.30)

## Tranches de bas en haut : [hauteur, demi-largeur, demi-profondeur, décalage en z].
const HEAD: Array = [[1.47, 0.11, 0.11, -0.01], [1.54, 0.155, 0.145, 0.0],
		[1.69, 0.16, 0.15, 0.0], [1.77, 0.125, 0.115, 0.01]]
const UPPER_ARM: Array = [[-0.22, 0.075, 0.082, 0.0], [-0.03, 0.095, 0.105, 0.0],
		[0.06, 0.062, 0.07, 0.0]]
const FOREARM: Array = [[-0.43, 0.068, 0.074, 0.0], [-0.22, 0.075, 0.082, 0.0]]
const HAND: Array = [[-0.62, 0.042, 0.05, -0.005], [-0.55, 0.068, 0.075, -0.005],
		[-0.43, 0.052, 0.058, 0.0]]
const THIGH: Array = [[-0.43, 0.083, 0.090, 0.0], [0.0, 0.108, 0.115, 0.0]]
const SHIN: Array = [[-0.15, 0.078, 0.085, 0.0], [0.02, 0.085, 0.092, 0.0]]
const BOOT: Array = [[-0.34, 0.085, 0.095, 0.0], [-0.15, 0.108, 0.115, 0.0],
		[-0.11, 0.108, 0.115, 0.0]]
const CHAMFER := 0.62 ## part de la face plate avant le pan coupé


## Volume à huit pans, empilé tranche par tranche et fermé aux deux bouts.
static func loft(mb: MeshBuilder, xf: Transform3D, layers: Array, color: Color) -> void:
	var rings: Array = []
	for layer: Array in layers:
		var x: float = layer[1]
		var z: float = layer[2]
		var cx := x * CHAMFER
		var cz := z * CHAMFER
		var ring: Array[Vector3] = []
		for p: Vector2 in [Vector2(x, -cz), Vector2(cx, -z), Vector2(-cx, -z), Vector2(-x, -cz),
				Vector2(-x, cz), Vector2(-cx, z), Vector2(cx, z), Vector2(x, cz)]:
			ring.append(xf * Vector3(p.x, layer[0], p.y + float(layer[3])))
		rings.append(ring)
	for k in rings.size() - 1:
		for j in 8:
			var l := (j + 1) % 8
			mb.quad(rings[k][j], rings[k][l], rings[k + 1][l], rings[k + 1][j], color)
	var low: Array = rings[0]
	var high: Array = rings[-1]
	for j in range(1, 7):
		mb.tri(high[0], high[j], high[j + 1], color)
		mb.tri(low[0], low[j + 1], low[j], color.darkened(0.2))


static func torso(mb: MeshBuilder, tunic: Color) -> void:
	var id := Transform3D.IDENTITY
	# Buste en trapèze, épaules larges, jupe de tunique ; faces plates pour le blason.
	mb.hexa(id, _slab(0.86, 0.23, 0.15), _slab(1.45, 0.29, 0.17), tunic)
	mb.hexa(id, _slab(1.45, 0.29, 0.17), _slab(1.50, 0.17, 0.11), tunic.darkened(0.10))
	mb.hexa(id, _slab(0.68, 0.29, 0.18), _slab(0.86, 0.23, 0.15), tunic.darkened(0.18))
	mb.box(id, Vector3(-0.25, 0.84, -0.17), Vector3(0.25, 0.93, 0.17), LEATHER)
	mb.box(id, Vector3(-0.055, 0.845, -0.182), Vector3(0.055, 0.925, -0.168), BUCKLE)


static func _slab(y: float, hx: float, hz: float) -> Array:
	return [Vector3(-hx, y, -hz), Vector3(hx, y, -hz), Vector3(hx, y, hz), Vector3(-hx, y, hz)]


static func face(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	loft(mb, id, HEAD, SKIN)
	for side: float in [-1.0, 1.0]:
		mb.box(id, Vector3(side * 0.062 - 0.024, 1.625, -0.158), Vector3(side * 0.062 + 0.024, 1.662, -0.14), EYES)
		mb.box(id, Vector3(side * 0.064 - 0.038, 1.675, -0.162), Vector3(side * 0.064 + 0.038, 1.693, -0.14), HAIR)
	mb.hexa(id, [Vector3(-0.032, 1.57, -0.185), Vector3(0.032, 1.57, -0.185), Vector3(0.032, 1.57, -0.14), Vector3(-0.032, 1.57, -0.14)],
			[Vector3(-0.015, 1.65, -0.158), Vector3(0.015, 1.65, -0.158), Vector3(0.015, 1.65, -0.14), Vector3(-0.015, 1.65, -0.14)], SKIN.darkened(0.06))


## Cheveux : nuque, tempes et dessus, le visage reste libre.
static func hair(mb: MeshBuilder) -> void:
	var id := Transform3D.IDENTITY
	loft(mb, id, [[1.52, 0.13, 0.07, 0.10], [1.60, 0.17, 0.095, 0.072], [1.72, 0.172, 0.095, 0.072]], HAIR)
	loft(mb, id, [[1.70, 0.168, 0.158, 0.008], [1.75, 0.162, 0.152, 0.01], [1.805, 0.09, 0.085, 0.02]], HAIR)


## Capuchon de voyage : ouvert devant, pointe qui retombe dans le dos.
static func hood(mb: MeshBuilder, color: Color) -> void:
	var id := Transform3D.IDENTITY
	loft(mb, id, [[1.49, 0.15, 0.075, 0.11], [1.60, 0.185, 0.10, 0.09], [1.72, 0.185, 0.10, 0.09]], color)
	loft(mb, id, [[1.70, 0.182, 0.175, 0.012], [1.76, 0.175, 0.168, 0.015], [1.83, 0.085, 0.09, 0.05]], color.lightened(0.07))
	mb.tri(Vector3(-0.12, 1.55, 0.18), Vector3(0.12, 1.55, 0.18), Vector3(0, 1.36, 0.215), color.darkened(0.12))
	mb.tri(Vector3(0.12, 1.55, 0.18), Vector3(-0.12, 1.55, 0.18), Vector3(0, 1.36, 0.215), color.darkened(0.12))
	mb.box(id, Vector3(-0.20, 1.46, -0.18), Vector3(0.20, 1.50, 0.19), color.darkened(0.2)) # pèlerine


static func arm(mb: MeshBuilder, xf: Transform3D, tunic: Color) -> void:
	loft(mb, xf, UPPER_ARM, tunic)
	loft(mb, xf, FOREARM, tunic.darkened(0.07))
	loft(mb, xf, HAND, SKIN)


static func thigh(mb: MeshBuilder, xf: Transform3D, cloth: Color) -> void:
	loft(mb, xf, THIGH, cloth)


## Sous le genou : jambe, botte à revers et pied.
static func shin(mb: MeshBuilder, xf: Transform3D, cloth: Color) -> void:
	loft(mb, xf, SHIN, cloth)
	loft(mb, xf, BOOT, LEATHER)
	mb.hexa(xf, [Vector3(-0.10, -0.41, -0.18), Vector3(0.10, -0.41, -0.18), Vector3(0.10, -0.41, 0.11), Vector3(-0.10, -0.41, 0.11)],
			[Vector3(-0.085, -0.34, -0.15), Vector3(0.085, -0.34, -0.15), Vector3(0.085, -0.31, 0.10), Vector3(-0.085, -0.31, 0.10)],
			LEATHER.darkened(0.15))
