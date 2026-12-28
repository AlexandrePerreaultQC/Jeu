extends RefCounted
## L'éclair rouge d'un coup reçu. Les mailles peintes (body_paint.gdshaderinc) rougissent d'elles-mêmes,
## pliées comme elles le sont à cet instant ; les autres prennent une couche par-dessus.

const PAINTS: Array[Shader] = [preload("res://shaders/body.gdshader"), preload("res://shaders/beast.gdshader"),
		preload("res://shaders/boss.gdshader"), preload("res://shaders/dragon.gdshader")]
const RED := Color(1.0, 0.25, 0.2, 0.7) ## la même que HURT dans body_paint.gdshaderinc

static var _layer: StandardMaterial3D


static func light(meshes: Array[MeshInstance3D], on: bool) -> void:
	for node in meshes:
		var paint := node.get_active_material(0) as ShaderMaterial if node.mesh != null else null
		if paint != null and paint.shader in PAINTS:
			node.set_instance_shader_parameter(&"hurt", 1.0 if on else 0.0)
		else:
			node.material_overlay = _over() if on else null


static func _over() -> StandardMaterial3D:
	if _layer == null:
		_layer = StandardMaterial3D.new()
		_layer.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_layer.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_layer.albedo_color = RED
	return _layer
