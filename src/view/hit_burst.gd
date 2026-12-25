extends MeshInstance3D
## Éclat d'un coup qui touche (hit_feel.gd « burst ») : grossit, puis disparaît.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const HitFeel := preload("res://src/view/hit_feel.gd")

static var _cache := {}

var _seconds := 0.2
var _age := 0.0


func setup(kind: String) -> void:
	var look: Dictionary = HitFeel.FEEL[kind].burst
	_seconds = look.seconds
	mesh = burst_mesh(kind)
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	scale = Vector3.ONE * 0.5


func _process(delta: float) -> void:
	_age += delta
	var k := minf(_age / _seconds, 1.0)
	scale = Vector3.ONE * lerpf(0.5, 1.2, sqrt(k))
	if k >= 1.0:
		queue_free()


static func burst_mesh(kind: String) -> ArrayMesh:
	if _cache.has(kind):
		return _cache[kind]
	var look: Dictionary = HitFeel.FEEL[kind].burst
	var mb := MeshBuilder.new()
	var count: int = look.rays
	for n in count:
		var a := n * TAU / count + 0.3
		var far: float = float(look.reach) * (1.0 if n % 2 == 0 else 0.55)
		var dir := Vector3(cos(a), sin(a), 0)
		var side := Vector3(-sin(a), cos(a), 0) * float(look.width)
		mb.tri(dir * 0.06 + side, dir * far, dir * 0.06 - side, look.color)
	mb.blob(Vector3.ZERO, Vector3.ONE * float(look.core), Color(1.0, 0.95, 0.85))
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.billboard_keep_scale = true
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	_cache[kind] = mb.mesh(mat)
	return _cache[kind]
