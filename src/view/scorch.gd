extends RefCounted
## La terre brûlée par la météorite (shaders/scorched.gdshaderinc) : les matières de la végétation s'inscrivent ici et
## reçoivent l'endroit brûlé. Un réglage de chaque matière, pas de project.godot : une mise à jour de données seules suffit.

static var _materials: Array[WeakRef] = []
static var _area := Vector4.ZERO ## x, z, rayon (m) ; rayon nul : rien n'a brûlé


## Une matière de végétation de plus, même créée après la chute.
static func watch(material: ShaderMaterial) -> void:
	_materials = _materials.filter(func(w: WeakRef) -> bool: return w.get_ref() != null)
	_materials.append(weakref(material))
	material.set_shader_parameter("scorched", _area)


static func burn(area: Vector4) -> void:
	_area = area
	for w in _materials:
		var material: ShaderMaterial = w.get_ref()
		if material != null:
			material.set_shader_parameter("scorched", area)


static func area() -> Vector4:
	return _area
