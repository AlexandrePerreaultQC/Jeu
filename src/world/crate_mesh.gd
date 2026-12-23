extends RefCounted
## Dessin des piles de caisses (crate_plan.gd) : des colonnes étroites, chacune à la hauteur
## de la volée en son milieu, faites de caisses cerclées.

const CratePlan := preload("res://src/world/crate_plan.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const PLANK := Color(0.62, 0.45, 0.24)
const FRAME := Color(0.33, 0.21, 0.10)


static func build(mb: MeshBuilder, xf: Transform3D, ramp: Dictionary) -> void:
	var length: float = ramp.x1 - ramp.x0
	var count := maxi(roundi(length / float(CratePlan.CRATES.column)), 1)
	var w := length / count
	for k in count:
		var top: float = lerpf(ramp.y0, ramp.y1, (k + 0.5) / count)
		var high := maxi(ceili(top / float(CratePlan.CRATES.box)), 1)
		var h := top / high
		for level in high:
			# Teinte et léger décalage d'une caisse à l'autre.
			var odd := fposmod(k * 0.37 + level * 0.61 + absf(float(ramp.x0)), 1.0)
			var lo := Vector3(ramp.x0 + k * w + 0.015, level * h - (0.3 if level == 0 else 0.0),
					ramp.z0 + odd * 0.07)
			var hi := Vector3(ramp.x0 + (k + 1) * w - 0.015, (level + 1) * h, ramp.z1 - (1.0 - odd) * 0.05)
			_crate(mb, xf, lo, hi, PLANK.darkened(odd * 0.22))


static func _crate(mb: MeshBuilder, xf: Transform3D, lo: Vector3, hi: Vector3, wood: Color) -> void:
	mb.box(xf, lo, hi, wood)
	for x: float in [lo.x, hi.x - 0.05]:
		for z: float in [lo.z - 0.015, hi.z - 0.035]:
			mb.box(xf, Vector3(x, lo.y, z), Vector3(x + 0.05, hi.y + 0.005, z + 0.05), FRAME)
	# Cercle du haut : le bord de chaque marche se voit.
	for z: float in [lo.z - 0.02, hi.z - 0.03]:
		mb.box(xf, Vector3(lo.x, hi.y - 0.07, z), Vector3(hi.x, hi.y + 0.008, z + 0.05), FRAME)
	for x: float in [lo.x, hi.x - 0.04]:
		mb.box(xf, Vector3(x, hi.y - 0.07, lo.z), Vector3(x + 0.04, hi.y + 0.008, hi.z), FRAME)
