extends RefCounted
## Les pièces d'un mouton, aux mêmes repères que celles de tools/blender/betes.py (tronc depuis
## le sol, tête depuis l'attache du cou, pattes depuis la hanche, le genou et le sol).

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const DARK := Color(0.13, 0.11, 0.10)

static var _material: StandardMaterial3D


static func piece(shape: Dictionary, part: String) -> ArrayMesh:
	if _material == null:
		_material = StandardMaterial3D.new()
		_material.vertex_color_use_as_albedo = true
		_material.vertex_color_is_srgb = true
		_material.roughness = 1.0
	var mb := MeshBuilder.new()
	var leg: float = shape.leg
	var long: float = shape.long
	var wide: float = shape.wide
	var deep: float = shape.deep
	var wool: Color = shape.coat
	var y := leg + deep * 0.55
	var thick: float = shape.thick
	match part:
		"corps": # une toison bosselée
			mb.blob(Vector3(0, y, 0), Vector3(wide * 0.62, deep * 0.62, long * 0.55), wool, 0.10, 4)
			for k in 7:
				var z := (k / 6.0 - 0.5) * long * 0.75
				var side := 1.0 if k % 2 == 0 else -1.0
				mb.blob(Vector3(side * wide * 0.2, y + deep * 0.22, z), Vector3.ONE * wide * 0.34,
						wool.darkened(0.02 * (k % 3)), 0.14, k)
			mb.blob(Vector3(0, y + 0.05, long * 0.52), Vector3.ONE * wide * 0.2, wool, 0.12, 9)
		"tete":
			mb.blob(Vector3(0, 0.06, -0.10), Vector3(0.12, 0.12, 0.16), DARK, 0.05, 2)
			mb.blob(Vector3(0, 0.01, -0.22), Vector3(0.075, 0.07, 0.09), DARK.lightened(0.08), 0.04, 3)
			mb.blob(Vector3(0, 0.17, -0.05), Vector3(0.11, 0.08, 0.10), wool, 0.14, 6)
			for side: float in [-1.0, 1.0]:
				mb.blob(Vector3(side * 0.16, 0.09, -0.07), Vector3(0.09, 0.03, 0.045), DARK, 0.0, 1)
		_:
			var id := Transform3D.IDENTITY
			var down := (leg + 0.06) * 0.55
			if part.ends_with("_pied"):
				mb.cone(id, Vector3.ZERO, thick * 0.55, thick * 0.45, 0.07, 6, DARK.darkened(0.3))
			elif part.ends_with("_bas"):
				mb.cone(id, Vector3(0, -down, 0), thick * 0.36, thick * 0.44, down + 0.02, 6, DARK)
			else:
				mb.cone(id, Vector3(0, -down, 0), thick * 0.46, thick * 0.75, down + 0.02, 6, DARK)
	return mb.mesh(_material)
