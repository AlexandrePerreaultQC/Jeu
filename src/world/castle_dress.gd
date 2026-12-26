extends RefCounted
## La pierre taillée du château : contreforts, corbeaux, chaînes d'angle, meurtrières et herse.
## Apparence seule : rien ici ne dépasse assez pour gêner, et aucune collision n'en dépend.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const BUTTRESS := {"every": 11.0, "half": 0.75, "foot": 0.5, "top": 0.2, "rise": 0.74} ## foot, top : saillie ; rise : part du mur
const CORBEL := {"every": 1.15, "half": 0.2, "high": 0.75, "out": 0.45}
const QUOIN := {"high": 0.85, "long": 1.35, "short": 0.8, "out": 0.09}
const SLIT := {"half": 0.17, "high": 1.9, "frame": 0.24, "out": 0.12}
const GRATE := {"every": 0.8, "bar": 0.07, "drop": 2.3} ## drop : ce qui pend sous l'arche
const LANTERN := {"arm": 0.7, "size": 0.2}
const HOLE := Color(0.10, 0.11, 0.14)
const FLAME := Color(1.0, 0.62, 0.18)
const IRON := Color(0.22, 0.22, 0.25)


## Tout ce qui suit est posé sur la face +z d'un mur : « xf » y tourne le mur voulu,
## « z » est sa surface.
static func buttresses(mb: MeshBuilder, xf: Transform3D, half: float, z: float, wall: float, depth: float, color: Color) -> void:
	var count := maxi(int(half * 2.0 / float(BUTTRESS.every)), 1)
	var top: float = wall * BUTTRESS.rise
	for k in count + 1:
		var x := -half + 1.2 + k * (half * 2.0 - 2.4) / count
		mb.hexa(xf, _slab(x, BUTTRESS.half, -depth, z - 0.2, z + float(BUTTRESS.foot)),
				_slab(x, BUTTRESS.half, top, z - 0.2, z + float(BUTTRESS.top)), color)
		mb.hexa(xf, _slab(x, float(BUTTRESS.half) + 0.1, top, z - 0.2, z + float(BUTTRESS.top) + 0.12),
				_slab(x, float(BUTTRESS.half) + 0.1, top + 0.5, z - 0.2, z + 0.02), color.darkened(0.15))


## Corbeaux sous un couronnement qui déborde.
static func corbels(mb: MeshBuilder, xf: Transform3D, half: float, z: float, under: float, color: Color) -> void:
	var count := maxi(roundi(half * 2.0 / float(CORBEL.every)), 1)
	for k in count:
		var x := -half + (k + 0.5) * half * 2.0 / count
		mb.hexa(xf, _slab(x, CORBEL.half, under - float(CORBEL.high), z - 0.1, z + 0.06),
				_slab(x, CORBEL.half, under, z - 0.1, z + float(CORBEL.out)), color)


## Chaînes d'angle : blocs longs et courts, aux deux bouts de la face.
static func quoins(mb: MeshBuilder, xf: Transform3D, half: float, z: float, low: float, high: float, color: Color) -> void:
	var count := maxi(roundi((high - low) / float(QUOIN.high)), 1)
	var step := (high - low) / count
	for k in count:
		var reach: float = QUOIN.long if k % 2 == 0 else QUOIN.short
		for side: float in [-1.0, 1.0]:
			var a := side * (half + float(QUOIN.out))
			var b := side * (half - reach)
			mb.box(xf, Vector3(minf(a, b), low + k * step + 0.03, z - 0.3),
					Vector3(maxf(a, b), low + (k + 1) * step - 0.03, z + float(QUOIN.out)), color)


## Une meurtrière et son encadrement, le bas à « y ».
static func slit(mb: MeshBuilder, xf: Transform3D, x: float, y: float, z: float, color: Color) -> void:
	var w: float = SLIT.half
	var f: float = SLIT.frame
	var h: float = SLIT.high
	mb.box(xf, Vector3(x - w, y, z - 0.1), Vector3(x + w, y + h, z + 0.03), HOLE)
	mb.box(xf, Vector3(x - w * 2.4, y + h * 0.55, z - 0.1), Vector3(x + w * 2.4, y + h * 0.55 + w * 1.6, z + 0.032), HOLE)
	for side: float in [-1.0, 1.0]:
		var a := x + side * w * 2.4
		mb.box(xf, Vector3(minf(a, a + side * f), y - 0.1, z - 0.1), Vector3(maxf(a, a + side * f), y + h + 0.1, z + float(SLIT.out)), color)
	mb.box(xf, Vector3(x - w * 2.4 - f - 0.08, y + h + 0.1, z - 0.1), Vector3(x + w * 2.4 + f + 0.08, y + h + 0.42, z + float(SLIT.out) + 0.06), color)
	mb.box(xf, Vector3(x - w * 2.4 - f - 0.08, y - 0.36, z - 0.1), Vector3(x + w * 2.4 + f + 0.08, y - 0.1, z + float(SLIT.out) + 0.10), color)


## La herse relevée : ses pointes pendent sous le haut de l'ouverture.
static func grate(mb: MeshBuilder, xf: Transform3D, half: float, top: float, z: float) -> void:
	var bar: float = GRATE.bar
	var low: float = top - float(GRATE.drop)
	var count := roundi(half * 2.0 / float(GRATE.every))
	for k in count + 1:
		var x := -half + k * half * 2.0 / count
		mb.box(xf, Vector3(x - bar, low, z - bar), Vector3(x + bar, top, z + bar), IRON)
		mb.hexa(xf, _slab(x, 0.005, low - 0.35, z - 0.005, z + 0.005), _slab(x, bar * 1.5, low, z - bar, z + bar), IRON)
	for y: float in [low + 0.35, low + 1.15, low + 1.95]:
		mb.box(xf, Vector3(-half, y - bar, z - bar * 0.8), Vector3(half, y + bar, z + bar * 0.8), IRON)


## Lanterne au bout d'une potence de fer.
static func lantern(mb: MeshBuilder, xf: Transform3D, x: float, y: float, z: float) -> void:
	var out: float = z + float(LANTERN.arm)
	var r: float = LANTERN.size
	mb.box(xf, Vector3(x - 0.05, y, z - 0.05), Vector3(x + 0.05, y + 0.1, out), IRON)
	mb.box(xf, Vector3(x - 0.12, y - 0.5, z - 0.02), Vector3(x + 0.12, y + 0.25, z + 0.06), IRON)
	mb.cone(xf, Vector3(x, y - 0.28, out), r * 1.35, 0.03, 0.26, 6, IRON)
	mb.cone(xf, Vector3(x, y - 0.75, out), r * 0.8, r, 0.47, 6, FLAME)
	mb.cone(xf, Vector3(x, y - 0.84, out), r, r, 0.1, 6, IRON)


static func _slab(x: float, half: float, y: float, z0: float, z1: float) -> Array:
	return [Vector3(x - half, y, z0), Vector3(x + half, y, z0), Vector3(x + half, y, z1), Vector3(x - half, y, z1)]
