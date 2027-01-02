extends MeshInstance3D
## Les ailes de brume : ouvertes dans le dos de qui plane, et posées au sol tant que
## personne ne les a prises. Formes faites par le code.

const SPAN := 1.9                ## longueur d'une aile (m)
const COLOR := Color(0.55, 0.92, 0.95)
const DEEP := Color(0.10, 0.42, 0.55)
const BONES: Array[int] = [2, 4, 6] ## les pointes du bord qu'un os rejoint
const BONE := 0.022                 ## demi-largeur d'un os à l'épaule, en parts de SPAN
## Bord d'une aile, de l'épaule à la pointe puis au retour, en parts de SPAN (x : au large, y : haut).
const EDGE: Array[Vector2] = [Vector2(0.06, 0.06), Vector2(0.45, 0.34), Vector2(1.0, 0.30),
		Vector2(0.78, 0.08), Vector2(0.72, -0.18), Vector2(0.50, -0.04), Vector2(0.38, -0.30),
		Vector2(0.22, -0.10), Vector2(0.06, -0.14)]

static var _shared: ArrayMesh


func _init() -> void:
	if _shared == null:
		_shared = _build()
	mesh = _shared
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func _build() -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var root := Vector2(0.06, 0.0)
	for side: float in [-1.0, 1.0]:
		var at := func(p: Vector2, front: float) -> Vector3: # la pointe s'écarte un peu vers l'arrière
			return Vector3(side * p.x, p.y, p.x * 0.18 + front) * SPAN
		for k in EDGE.size() - 1: # la voilure, plus claire vers son bord
			for p: Vector2 in [root, EDGE[k], EDGE[k + 1]]:
				tool.set_color(Color(DEEP if p == root else COLOR, 0.55 if p == root else 0.75))
				tool.add_vertex(at.call(p, 0.0))
		for tip: int in BONES: # les os, juste devant et derrière la voilure
			var across := (EDGE[tip] - root).orthogonal().normalized() * BONE
			for front: float in [-0.006, 0.006]:
				for corner: Array in [[root + across, DEEP], [root - across, DEEP], [EDGE[tip], Color.WHITE]]:
					tool.set_color(corner[1])
					tool.add_vertex(at.call(corner[0], front))
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.vertex_color_use_as_albedo = true
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var out := tool.commit()
	out.surface_set_material(0, material)
	return out
