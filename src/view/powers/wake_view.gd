extends MeshInstance3D
## Les rubans de lumière qu'un corps laisse derrière lui en courant (« wake » dans
## power_looks.gd). follow() à chaque image avec sa place et la force de son élan : le shader
## retrouve où il était d'après SPINE places gardées, sans maille à refaire.

const Parts := preload("res://src/view/powers/power_parts.gd")
const Looks := preload("res://src/powers/power_looks.gd")

const SPINE := 20        ## comme dans power_ribbon.gdshader
const JUMP := 6.0        ## déplacement d'un coup (m) : les rubans repartent de là
const ROOM := 9.0

static var _meshes := {} ## pouvoir -> sa maille

var _paint: ShaderMaterial
var _spine := PackedVector4Array()
var _beat := 0.03
var _phase := 0.0
var _life := 0.4
var _idle := 0.0         ## secondes depuis le dernier élan
var _clock := 0.0


func setup(key: String) -> void:
	var look: Dictionary = Looks.LOOKS[key].wake
	if not _meshes.has(key):
		_meshes[key] = Parts.ribbons(look.ribbons)
	mesh = _meshes[key]
	_life = look.life
	_beat = _life * 1.2 / (SPINE - 2) # le retard d'un ruban tient aussi dans la mémoire
	_paint = Parts.paint("ribbon", key, {"life": _life, "beat": _beat, "tip": look.get("tip", 0.0),
			"blunt": look.get("blunt", 0.0), "power": look.get("power", 1.0)}, 1)
	material_override = _paint
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -ROOM, Vector3.ONE * ROOM * 2.0)
	_idle = _life * 2.0
	visible = false


## at : les pieds, dans le monde ; force : de 0 (il ne laisse rien) à 1.
func follow(at: Vector3, force: float, delta: float) -> void:
	_clock += delta
	_idle = 0.0 if force > 0.0 else _idle + delta
	visible = _idle < _life * 1.5
	var now := Vector4(at.x, at.y, at.z, force)
	if _spine.is_empty() or not visible \
			or Vector3(_spine[0].x, _spine[0].y, _spine[0].z).distance_to(at) > JUMP:
		_spine.resize(SPINE)
		_spine.fill(Vector4(at.x, at.y, at.z, 0.0))
		_phase = 0.0
		_spine[0] = now
		return
	var before := _spine[0]
	_phase += delta
	while _phase >= _beat:
		_phase -= _beat
		_spine.remove_at(SPINE - 1)
		_spine.insert(1, before.lerp(now, clampf(1.0 - _phase / maxf(delta, 0.0001), 0.0, 1.0)))
	_spine[0] = now
	global_position = at
	_paint.set_shader_parameter("spine", _spine)
	_paint.set_shader_parameter("origin", at)
	_paint.set_shader_parameter("phase", _phase)
	_paint.set_shader_parameter("clock", _clock)
