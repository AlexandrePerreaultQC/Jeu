extends RefCounted
## Les formes du corps humain, les mêmes pour le joueur, les bots et les habitants :
## membres fuselés, tête à facettes, visage, cheveux ou capuchon. Apparence seule : la
## capsule de visée et les tailles de jeu sont ailleurs et ne changent pas. Armures,
## blasons et tenues se posent dessus : ne pas dépasser ces cotes, et garder plats le
## devant et le dos du buste (cosmetics.gd y peint les motifs).

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const SKIN := Color(0.87, 0.68, 0.53)
const HAIR := Color(0.33, 0.21, 0.11)
const EYES := Color(0.14, 0.09, 0.06)
const EYE_WHITE := Color(0.95, 0.93, 0.89)
const MOUTH := Color(0.56, 0.30, 0.25)
const LEATHER := Color(0.30, 0.19, 0.11)
const BUCKLE := Color(0.80, 0.66, 0.30)

## Tranches de bas en haut : [hauteur, demi-largeur, demi-profondeur, décalage en z].
const HEAD: Array = [[1.47, 0.078, 0.092, -0.028], [1.53, 0.132, 0.135, -0.01],
		[1.59, 0.158, 0.148, 0.0], [1.69, 0.16, 0.15, 0.0], [1.75, 0.138, 0.130, 0.008],
		[1.78, 0.085, 0.080, 0.012]]
const NECK: Array = [[1.42, 0.085, 0.085, 0.0], [1.52, 0.075, 0.075, 0.0]]
## Buste : la taille est pincée, les épaules larges et tombantes.
const CHEST: Array = [[0.86, 0.22, 0.15, 0.0], [1.05, 0.232, 0.155, 0.0], [1.34, 0.287, 0.168, 0.0],
		[1.455, 0.262, 0.160, 0.0], [1.50, 0.15, 0.10, 0.0]]
const SKIRT: Array = [[0.68, 0.285, 0.18, 0.0], [0.77, 0.262, 0.168, 0.0],
		[0.87, 0.222, 0.152, 0.0]]
const BELT: Array = [[0.84, 0.238, 0.168, 0.0], [0.93, 0.238, 0.168, 0.0]]
const TORSO_CHAMFER := 0.88 ## le buste reste presque plat devant : blasons et motifs
const UPPER_ARM: Array = [[-0.23, 0.066, 0.073, 0.0], [-0.09, 0.083, 0.093, 0.0],
		[0.0, 0.095, 0.105, 0.0], [0.065, 0.058, 0.066, 0.0]]
const FOREARM: Array = [[-0.43, 0.050, 0.056, 0.0], [-0.30, 0.073, 0.079, 0.0],
		[-0.215, 0.067, 0.074, 0.0]]
const CUFF: Array = [[-0.435, 0.061, 0.068, 0.0], [-0.36, 0.076, 0.083, 0.0]]
const HAND: Array = [[-0.61, 0.028, 0.040, -0.004], [-0.555, 0.047, 0.068, -0.006],
		[-0.47, 0.050, 0.062, -0.002], [-0.43, 0.040, 0.047, 0.0]]
const THIGH: Array = [[-0.43, 0.071, 0.078, 0.0], [-0.22, 0.090, 0.098, 0.0],
		[0.0, 0.108, 0.115, 0.0]]
const SHIN: Array = [[-0.17, 0.064, 0.070, 0.004], [-0.06, 0.086, 0.092, 0.01],
		[0.02, 0.074, 0.082, 0.0]]
const BOOT: Array = [[-0.36, 0.071, 0.080, 0.008], [-0.27, 0.078, 0.088, 0.01],
		[-0.15, 0.098, 0.106, 0.008]]
const BOOT_TOP: Array = [[-0.165, 0.110, 0.118, 0.008], [-0.11, 0.105, 0.112, 0.008]]
const CHAMFER := 0.62 ## part de la face plate avant le pan coupé
## Volume peint : chaque pièce de tissu ou de peau fonce vers le bas, jusqu'à cette part.
const SHADE := {"tunic": 0.24, "skirt": 0.2, "sleeve": 0.2, "leg": 0.26, "boot": 0.22, "face": 0.14}
## Ourlet et coutures de la tunique : bas de la jupe, emmanchures, plis de la taille.
const HEM: Array = [[0.676, 0.289, 0.184, 0.0], [0.712, 0.279, 0.180, 0.0]]
const SEAM: Array = [[0.018, 0.099, 0.109, 0.0], [0.040, 0.085, 0.095, 0.0]]
const FOLDS := [[0.205, 1.02, 0.13, 0.035], [0.15, 0.97, 0.10, 0.028], [0.215, 1.24, 0.09, 0.022]] ## x, y, longueur, largeur
const KNEE: Array = [[-0.045, 0.089, 0.098, 0.004], [0.03, 0.080, 0.092, 0.002]]


## Volume à huit pans, empilé tranche par tranche. Un bout caché dans une autre pièce
## reste ouvert (« low », « high » faux) : des triangles en moins.
static func loft(mb: MeshBuilder, xf: Transform3D, layers: Array, color: Color,
		low := true, high := true, chamfer := CHAMFER, shade := 0.0) -> void:
	var rings: Array = []
	for layer: Array in layers:
		var x: float = layer[1]
		var z: float = layer[2]
		var cx := x * chamfer
		var cz := z * chamfer
		var ring: Array[Vector3] = []
		for p: Vector2 in [Vector2(x, -cz), Vector2(cx, -z), Vector2(-cx, -z), Vector2(-x, -cz),
				Vector2(-x, cz), Vector2(-cx, z), Vector2(cx, z), Vector2(x, cz)]:
			ring.append(xf * Vector3(p.x, layer[0], p.y + float(layer[3])))
		rings.append(ring)
	for k in rings.size() - 1:
		var tone := color.darkened(shade * (1.0 - (k + 0.5) / (rings.size() - 1.0)))
		for j in 8:
			var l := (j + 1) % 8
			mb.quad(rings[k][j], rings[k][l], rings[k + 1][l], rings[k + 1][j], tone)
	var bottom: Array = rings[0]
	var top: Array = rings[-1]
	for j in range(1, 7):
		if high:
			mb.tri(top[0], top[j], top[j + 1], color)
		if low:
			mb.tri(bottom[0], bottom[j + 1], bottom[j], color.darkened(0.2))


static func torso(mb: MeshBuilder, tunic: Color) -> void:
	var id := Transform3D.IDENTITY
	loft(mb, id, CHEST, tunic, false, true, TORSO_CHAMFER, SHADE.tunic)
	loft(mb, id, SKIRT, tunic.darkened(0.12), true, false, TORSO_CHAMFER, SHADE.skirt)
	loft(mb, id, HEM, tunic.lightened(0.16), false, false, TORSO_CHAMFER)
	_folds(mb, tunic.darkened(0.34))
	loft(mb, id, BELT, LEATHER, false, true, TORSO_CHAMFER)
	loft(mb, id, NECK, SKIN.darkened(0.1), false, false)
	mb.box(id, Vector3(-0.055, 0.845, -0.182), Vector3(0.055, 0.925, -0.166), BUCKLE)
	# Col ouvert, fente de la jupe devant et derrière, bourse à la hanche.
	mb.tri(Vector3(0.085, 1.474, -0.139), Vector3(-0.085, 1.474, -0.139), Vector3(0.0, 1.38, -0.173), tunic.darkened(0.42))
	for way: float in [-1.0, 1.0]:
		var a := Vector3(-0.035 * way, 0.678, 0.182 * way)
		var b := Vector3(0.035 * way, 0.678, 0.182 * way)
		mb.tri(a, b, Vector3(0, 0.83, 0.160 * way), tunic.darkened(0.45))
	mb.box(id, Vector3(0.14, 0.74, -0.215), Vector3(0.235, 0.855, -0.16), LEATHER.lightened(0.12))
	mb.box(id, Vector3(0.135, 0.825, -0.222), Vector3(0.24, 0.862, -0.16), LEATHER.darkened(0.2))


## Plis du tissu, en pointe, devant et derrière : posés sur le buste, sans le déformer.
static func _folds(mb: MeshBuilder, color: Color) -> void:
	for fold: Array in FOLDS:
		var x: float = fold[0] * TORSO_CHAMFER
		var y: float = fold[1]
		for side: float in [-1.0, 1.0]:
			for way: float in [-1.0, 1.0]:
				var from := _on_chest(side * x, y, way)
				var to := _on_chest(side * (x - fold[2] * 0.45), y + fold[2], way)
				var wide := _on_chest(side * x, y + fold[3], way)
				if side * way > 0.0:
					mb.tri(from, wide, to, color)
				else:
					mb.tri(from, to, wide, color)


## Point juste au-dessus du devant (way -1) ou du dos (way 1) du buste.
static func _on_chest(x: float, y: float, way: float) -> Vector3:
	for k in CHEST.size() - 1:
		if y <= CHEST[k + 1][0]:
			var t := inverse_lerp(CHEST[k][0], CHEST[k + 1][0], y)
			return Vector3(x, y, way * (lerpf(CHEST[k][2], CHEST[k + 1][2], t) + 0.0025))
	return Vector3(x, y, way * CHEST[-1][2])


## Tête, oreilles, yeux, sourcils, nez et bouche.
static func face(mb: MeshBuilder, skin := SKIN, hair_color := HAIR) -> void:
	var id := Transform3D.IDENTITY
	loft(mb, id, HEAD, skin, false, true, CHAMFER, SHADE.face)
	for side: float in [-1.0, 1.0]:
		var x := side * 0.062
		_plate(mb, x - 0.029, x + 0.029, 1.624, 1.659, -0.1525, EYE_WHITE)
		_plate(mb, x - 0.018 - side * 0.006, x + 0.018 - side * 0.006, 1.624, 1.656, -0.1545, EYES)
		# Sourcil légèrement relevé vers la tempe.
		mb.quad(Vector3(x + 0.036, 1.673 - side * 0.002, -0.156), Vector3(x - 0.036, 1.673 + side * 0.002, -0.156),
				Vector3(x - 0.032, 1.690 + side * 0.002, -0.156), Vector3(x + 0.032, 1.690 - side * 0.002, -0.156), hair_color)
		# Oreille.
		var root := Vector3(side * 0.157, 1.60, 0.0)
		var tip := Vector3(side * 0.190, 1.63, 0.015)
		var high := Vector3(side * 0.158, 1.66, 0.01)
		var back := Vector3(side * 0.157, 1.62, 0.04)
		var tone := skin.darkened(0.08)
		if side > 0.0:
			mb.tri(root, tip, high, tone)
			mb.tri(high, tip, back, tone.darkened(0.15))
		else:
			mb.tri(root, high, tip, tone)
			mb.tri(high, back, tip, tone.darkened(0.15))
	# Nez en pyramide.
	var bridge := Vector3(0, 1.645, -0.150)
	var point := Vector3(0, 1.580, -0.188)
	var left := Vector3(-0.032, 1.572, -0.147)
	var right := Vector3(0.032, 1.572, -0.147)
	mb.tri(bridge, point, left, skin.darkened(0.04))
	mb.tri(bridge, right, point, skin.darkened(0.12))
	mb.tri(point, right, left, skin.darkened(0.2))
	mb.quad(Vector3(0.042, 1.538, -0.147), Vector3(-0.042, 1.538, -0.147),
			Vector3(-0.034, 1.553, -0.150), Vector3(0.034, 1.553, -0.150), MOUTH)


## Plaque plate face à -z.
static func _plate(mb: MeshBuilder, x0: float, x1: float, y0: float, y1: float, z: float,
		color: Color) -> void:
	mb.quad(Vector3(x1, y0, z), Vector3(x0, y0, z), Vector3(x0, y1, z), Vector3(x1, y1, z), color)


## Cheveux : nuque en mèches, pattes, dessus et mèche sur le front ; le visage reste libre.
static func hair(mb: MeshBuilder, color := HAIR) -> void:
	var id := Transform3D.IDENTITY
	loft(mb, id, [[1.535, 0.125, 0.065, 0.095], [1.61, 0.170, 0.095, 0.072], [1.72, 0.172, 0.095, 0.072]],
			color, true, false)
	loft(mb, id, [[1.705, 0.170, 0.160, 0.008], [1.765, 0.155, 0.148, 0.012], [1.805, 0.085, 0.080, 0.022]],
			color.lightened(0.06), false, true)
	# Frange de côté et mèches de la nuque.
	mb.tri(Vector3(0.14, 1.715, -0.156), Vector3(-0.14, 1.715, -0.156), Vector3(-0.085, 1.672, -0.160), color)
	mb.tri(Vector3(0.14, 1.715, -0.156), Vector3(-0.085, 1.672, -0.160), Vector3(0.03, 1.70, -0.162), color.darkened(0.08))
	for x: float in [-0.07, 0.07]:
		mb.tri(Vector3(x - 0.06, 1.545, 0.158), Vector3(x + 0.06, 1.545, 0.158), Vector3(x * 1.3, 1.48, 0.150), color.darkened(0.12))
	for side: float in [-1.0, 1.0]: # pattes
		mb.box(id, Vector3(side * 0.168 - 0.008, 1.64, -0.07), Vector3(side * 0.168 + 0.008, 1.72, -0.01), color.darkened(0.1))


## Capuchon de voyage : ouvert devant, pointe qui retombe dans le dos.
static func hood(mb: MeshBuilder, color: Color) -> void:
	var id := Transform3D.IDENTITY
	loft(mb, id, [[1.49, 0.15, 0.075, 0.11], [1.60, 0.185, 0.10, 0.09], [1.72, 0.185, 0.10, 0.09]],
			color, true, false)
	loft(mb, id, [[1.70, 0.182, 0.175, 0.012], [1.775, 0.170, 0.165, 0.018], [1.83, 0.075, 0.08, 0.055]],
			color.lightened(0.07), false, true)
	mb.tri(Vector3(-0.12, 1.55, 0.18), Vector3(0.12, 1.55, 0.18), Vector3(0, 1.36, 0.215), color.darkened(0.12))
	mb.tri(Vector3(0.12, 1.55, 0.18), Vector3(-0.12, 1.55, 0.18), Vector3(0, 1.36, 0.215), color.darkened(0.12))
	# Pèlerine sur les épaules, en pans.
	loft(mb, id, [[1.43, 0.255, 0.19, 0.0], [1.515, 0.13, 0.12, 0.0]], color.darkened(0.2), true, true, 0.75)


static func arm(mb: MeshBuilder, xf: Transform3D, tunic: Color) -> void:
	loft(mb, xf, UPPER_ARM, tunic, false, true, CHAMFER, SHADE.sleeve)
	loft(mb, xf, SEAM, tunic.darkened(0.3), false, false)
	loft(mb, xf, FOREARM, tunic.darkened(0.05), true, false, CHAMFER, SHADE.sleeve)
	loft(mb, xf, HAND, SKIN, true, false)
	# Pouce, vers l'avant.
	var base := Vector3(0, -0.485, -0.055)
	var tip := Vector3(0, -0.555, -0.095)
	var low := Vector3(0, -0.54, -0.055)
	var right := Vector3(0.022, -0.515, -0.060)
	var left := Vector3(-0.022, -0.515, -0.060)
	var tone := SKIN.darkened(0.08)
	mb.tri(xf * base, xf * left, xf * tip, tone)
	mb.tri(xf * base, xf * tip, xf * right, tone)
	mb.tri(xf * left, xf * low, xf * tip, tone.darkened(0.15))
	mb.tri(xf * right, xf * tip, xf * low, tone.darkened(0.15))


## Parement de poignet à la seconde couleur de la tenue.
static func cuff(mb: MeshBuilder, xf: Transform3D, color: Color) -> void:
	loft(mb, xf, CUFF, color)


static func thigh(mb: MeshBuilder, xf: Transform3D, cloth: Color) -> void:
	loft(mb, xf, THIGH, cloth.lightened(0.05), true, false, CHAMFER, SHADE.leg)


## Sous le genou : mollet, botte à revers et pied.
static func shin(mb: MeshBuilder, xf: Transform3D, cloth: Color) -> void:
	loft(mb, xf, SHIN, cloth, false, true, CHAMFER, SHADE.leg)
	loft(mb, xf, KNEE, cloth.lightened(0.1), false, false)
	loft(mb, xf, BOOT, LEATHER.lightened(0.06), false, false, CHAMFER, SHADE.boot)
	loft(mb, xf, BOOT_TOP, LEATHER.lightened(0.14), false, true)
	# Semelle, puis dessus du pied qui monte vers la cheville, bout rétréci.
	mb.hexa(xf, [Vector3(-0.085, -0.41, -0.18), Vector3(0.085, -0.41, -0.18), Vector3(0.095, -0.41, 0.10), Vector3(-0.095, -0.41, 0.10)],
			[Vector3(-0.09, -0.385, -0.18), Vector3(0.09, -0.385, -0.18), Vector3(0.10, -0.385, 0.10), Vector3(-0.10, -0.385, 0.10)],
			LEATHER.darkened(0.45))
	mb.hexa(xf, [Vector3(-0.09, -0.385, -0.175), Vector3(0.09, -0.385, -0.175), Vector3(0.095, -0.385, 0.095), Vector3(-0.095, -0.385, 0.095)],
			[Vector3(-0.055, -0.345, -0.145), Vector3(0.055, -0.345, -0.145), Vector3(0.075, -0.29, 0.085), Vector3(-0.075, -0.29, 0.085)],
			LEATHER.darkened(0.12))
