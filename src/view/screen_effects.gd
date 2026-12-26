extends Node3D
## Calculs sur toute l'image : ombre douce au pied des objets, rayons du soleil. Seulement si le
## profil d'affichage le demande (« screen_effects ») ; affichage seul.

## Dans l'ordre du dessin. Les creux passent avant tout ce qui est transparent, herbe comprise :
## ils noirciraient des brins si fins.
const CREVICES := {"shader": preload("res://shaders/crevices.gdshader"), "rank": -120}
const SHAFTS := {"shader": preload("res://shaders/sun_shafts.gdshader"), "rank": 100}
const SHAFTS_DAY := 0.10    ## force des rayons à midi
const SHAFTS_LOW := 0.34    ## et quand le soleil est bas
const SHAFTS_SEEN := 0.05   ## en dessous, ou soleil dans le dos : pas dessinés

var _shafts: MeshInstance3D


func _init() -> void:
	name = "Effets_image"
	_screen(CREVICES)
	_shafts = _screen(SHAFTS)


func _screen(effect: Dictionary) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = QuadMesh.new()
	# Le carré se place seul devant la caméra (shader) : ne jamais l'écarter de l'image.
	node.custom_aabb = AABB(Vector3.ONE * -20000.0, Vector3.ONE * 40000.0)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var material := ShaderMaterial.new()
	material.shader = effect.shader
	material.render_priority = effect.rank
	node.material_override = material
	add_child(node)
	return node


## sun_way : vers le soleil ; low : 0 au milieu du jour, 1 à l'heure dorée ; clear : part du
## soleil que ni les nuages ni la nuit ne cachent.
func set_sun(sun_way: Vector3, color: Color, low: float, clear: float) -> void:
	var strength := lerpf(SHAFTS_DAY, SHAFTS_LOW, low) * clear
	var camera := get_viewport().get_camera_3d() if is_inside_tree() else null
	_shafts.visible = strength > SHAFTS_SEEN and camera != null and -camera.global_basis.z.dot(sun_way) > 0.0
	var material: ShaderMaterial = _shafts.material_override
	material.set_shader_parameter("strength", strength)
	material.set_shader_parameter("sun_way", sun_way)
	material.set_shader_parameter("color", color)
