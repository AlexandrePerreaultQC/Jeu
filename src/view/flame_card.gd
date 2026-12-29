extends RefCounted
## Le pan d'une flamme (shaders/fire_tongue.gdshader) : large et haut de 1 m, debout sur
## l'origine. L'exemplaire qui le porte lui donne sa taille et son axe.

const Decor := preload("res://src/view/decor.gd")
const Shade := preload("res://shaders/fire_tongue.gdshader")
const COLD_CORE := 0.4


static func paint(core: Color, tip: Color, more := {}) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = Shade
	material.set_shader_parameter("noise_map", Decor.picture("bruit"))
	# Un feu chaud fume ; une flamme froide ou d'âme non, et son pied blanchit moins (il
	# aurait l'air d'une gerbe d'eau).
	var warm := tip.r > 0.8 and tip.g < 0.5
	material.set_shader_parameter("core", core if warm else core.lerp(tip, COLD_CORE))
	material.set_shader_parameter("tip", tip)
	material.set_shader_parameter("smoke", 1.0 if warm else 0.0)
	for name: String in more:
		material.set_shader_parameter(name, more[name])
	return material


static func mesh(material: Material) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-0.5, 0, 0), Vector3(0.5, 0, 0),
			Vector3(0.5, 1, 0), Vector3(-0.5, 1, 0)])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	out.surface_set_material(0, material)
	return out
