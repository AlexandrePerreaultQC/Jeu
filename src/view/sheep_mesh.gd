extends RefCounted
## Les pièces d'un mouton, aux mêmes repères que celles de tools/blender/betes.py (tronc depuis
## le sol, tête depuis l'attache du cou, pattes depuis la hanche, le genou et le sol). Le tronc et
## l'encolure plient comme ceux des autres bêtes (beast_flex.gd) ; la matière vient de la vue.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const DARK := Color(0.13, 0.11, 0.10)
## Encolure : ses tranches, en part de sa longueur (elle s'étire quand il broute), et leur rayon (m).
const NECK := [[-0.45, 0.19], [0.05, 0.17], [0.4, 0.145], [0.75, 0.125], [1.1, 0.10]]


static func piece(shape: Dictionary, part: String) -> ArrayMesh:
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
			mb.blob(Vector3(0, y, 0), Vector3(wide * 0.58, deep * 0.48, long * 0.55), wool, 0.10, 4)
			for k in 7:
				var z := (k / 6.0 - 0.5) * long * 0.75
				var side := 1.0 if k % 2 == 0 else -1.0
				mb.blob(Vector3(side * wide * 0.2, y + deep * 0.22, z), Vector3.ONE * wide * 0.34,
						wool.darkened(0.02 * (k % 3)), 0.14, k)
			for k in 6: # le ventre, rond lui aussi
				var side := 1.0 if k % 2 == 0 else -1.0
				mb.blob(Vector3(side * wide * 0.22, y - deep * 0.2, (k / 5.0 - 0.5) * long * 0.7), Vector3(wide * 0.36, deep * 0.36, long * 0.2),
						wool.darkened(0.03 + 0.02 * (k % 3)), 0.14, 10 + k)
			mb.blob(Vector3(0, y + 0.05, long * 0.52), Vector3.ONE * wide * 0.2, wool, 0.12, 9)
		"tete":
			var nape := Vector3(0, shape.neck[1], -float(shape.neck[0]))
			var tilt := Quaternion(Vector3.UP, nape.normalized())
			for k in NECK.size() - 1:
				var from: float = NECK[k][0]
				mb.cone(Transform3D(Basis(tilt), nape * from), Vector3.ZERO, NECK[k][1], NECK[k + 1][1],
						nape.length() * (float(NECK[k + 1][0]) - from), 8, wool.darkened(0.03 * (k % 2)), 0.4 * k)
			mb.blob(nape + Vector3(0, -0.01, -0.09), Vector3(0.095, 0.10, 0.15), DARK, 0.05, 2)
			mb.blob(nape + Vector3(0, -0.05, -0.20), Vector3(0.07, 0.065, 0.10), DARK.lightened(0.08), 0.04, 3)
			mb.blob(nape + Vector3(0, 0.08, -0.02), Vector3(0.11, 0.075, 0.10), wool, 0.14, 6)
			for side: float in [-1.0, 1.0]:
				mb.blob(nape + Vector3(side * 0.145, 0.025, -0.03), Vector3(0.085, 0.028, 0.045), DARK, 0.0, 1)
		_:
			var id := Transform3D.IDENTITY
			var down := (leg + 0.06) * 0.55
			if part.ends_with("_pied"):
				mb.cone(id, Vector3.ZERO, thick * 0.55, thick * 0.45, 0.07, 6, DARK.darkened(0.3))
			elif part.ends_with("_bas"):
				mb.cone(id, Vector3(0, -down, 0), thick * 0.36, thick * 0.44, down + 0.02, 6, DARK)
			else: # le haut de la patte sort de la toison
				mb.cone(id, Vector3(0, -down, 0), thick * 0.46, thick * 0.75, down + 0.02, 6, DARK)
				mb.blob(Vector3(0, 0.02, 0), Vector3(0.105, 0.135, 0.125), wool.darkened(0.04), 0.10, 5)
	return mb.mesh(null)
