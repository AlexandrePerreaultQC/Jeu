extends RefCounted
## Les flammes des torches, des âtres et des braseros : toutes le même feu, un pan tourné vers la caméra que son shader
## anime (shaders/fire.gdshader). L'échelle d'une place est la hauteur de sa flamme (m).
##
## Interface : mesh() pour un MultiMesh qui dit les heures de chacune (lights_view.gd) ; always(places) rend celles qui
## brûlent jour et nuit.

const FireShader := preload("res://shaders/fire.gdshader")
const ROOM := AABB(Vector3(-0.7, 0.0, -0.7), Vector3(1.4, 1.3, 1.4)) ## ce qu'une flamme d'un mètre occupe
const DRIFT := 2.4 ## écart de phase d'une flamme à la suivante : aucune ne danse comme sa voisine


static func mesh() -> QuadMesh:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	quad.custom_aabb = ROOM
	return quad


static func always(places: Array[Transform3D]) -> MultiMeshInstance3D:
	var flames := MultiMesh.new()
	flames.transform_format = MultiMesh.TRANSFORM_3D
	flames.use_custom_data = true
	flames.mesh = mesh()
	flames.instance_count = places.size()
	for k in places.size():
		flames.set_instance_transform(k, places[k])
		flames.set_instance_custom_data(k, Color(-100.0, 100.0, k * DRIFT, 0.0))
	var paint := ShaderMaterial.new()
	paint.shader = FireShader
	var node := MultiMeshInstance3D.new()
	node.multimesh = flames
	node.material_override = paint
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## Une flamme de cette hauteur, à cet endroit.
static func place(at: Vector3, high: float) -> Transform3D:
	return Transform3D(Basis.from_scale(Vector3.ONE * high), at)
