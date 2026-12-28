extends Node3D
## La boule de feu (FIRE dans power_looks.gd) : une flamme qui grossit dans la main de qui
## incante (hold), puis une comète avec ses braises et sa fumée (fly). L'explosion est un
## éclat de burst_view.gd.

const Parts := preload("res://src/view/powers/power_parts.gd")
const Looks := preload("res://src/powers/power_looks.gd")
const WakeView := preload("res://src/view/powers/wake_view.gd")

const KEY := "fire"
const UPRIGHT := Basis(Vector3.RIGHT, Vector3.FORWARD, Vector3.UP) ## la queue (+Z) vers le haut
const HAND_LAG := 0.10  ## la flamme penche vers où était la main, tant de secondes avant
const TRAIL_ROOM := 46.0

var _clock := 0.0
var _flame: MeshInstance3D
var _paint: ShaderMaterial
var _halo: MeshInstance3D
var _heart: MeshInstance3D  ## en vol seulement
var _lamp: OmniLight3D
var _grains: Array[ShaderMaterial] = []
var _wake: WakeView
var _from := Vector3.ZERO
var _speed := Vector3.ZERO  ## du vol ; nulle dans la main
var _last := Vector3.INF
var _lean := Vector3.ZERO
var _ended := -1.0          ## secondes depuis la fin du vol, -1 : pas finie
var _tail := 0.0            ## vie des dernières braises


func _build(radius: float, halo: Dictionary, reach: float) -> void:
	_paint = Parts.paint("flame", KEY, {"seed": fposmod(position.x * 0.71 + position.z * 0.37, 1.0)}, 2)
	_flame = Parts.show(self, Parts.comet(), _paint)
	_flame.scale = Vector3.ONE * radius
	_halo = _glow(halo, 1)
	_lamp = Parts.lamp(self, KEY, reach)


func _glow(look: Dictionary, order: int, more := {}) -> MeshInstance3D:
	var values := look.duplicate()
	values.erase("radius")
	values.merge(more)
	return Parts.halo(self, KEY, look.radius, values, order)


## Une flamme dans la main : à placer à chaque image avec hold().
func light() -> void:
	var look: Dictionary = Looks.FIRE.hand
	_build(look.radius, look.halo, look.range)
	_paint.set_shader_parameter("tail", look.tail)
	_paint.set_shader_parameter("wild", 1.3)
	_add("swarm", Looks.FIRE.gather, {"way": Parts.Way.GATHER}, self, 1.5)


## at : la main ; share : l'incantation, de 0 à 1.
func hold(at: Vector3, share: float, delta: float) -> void:
	_clock += delta
	var look: Dictionary = Looks.FIRE.hand
	if _last == Vector3.INF:
		_last = at
	_lean = _lean.lerp((_last - at) / maxf(delta, 0.001) * HAND_LAG, 1.0 - exp(-10.0 * delta))
	_last = at
	var grown := smoothstep(0.0, 0.85, share)
	global_position = at + Vector3.UP * float(look.above)
	var up := (Vector3.UP + _lean).normalized()
	_flame.basis = Basis(Quaternion(Vector3.UP, up)) * UPRIGHT * Basis.from_scale(
			Vector3.ONE * float(look.radius) * lerpf(0.25, 1.0, grown) * Parts.flicker(_clock))
	_halo.scale = Vector3.ONE * float(look.halo.radius) * lerpf(0.4, 1.0, grown)
	_lamp.light_energy = float(look.energy) * grown * Parts.flicker(_clock)
	for one: ShaderMaterial in [_paint, _halo.material_override] + _grains:
		one.set_shader_parameter("clock", _clock)
	_halo.material_override.set_shader_parameter("power", float(look.halo.power) * grown)
	for one in _grains: # les étincelles arrivent d'abord, puis tout est dans la boule
		one.set_shader_parameter("power", smoothstep(0.0, 0.15, share) * (1.0 - smoothstep(0.85, 1.0, share)))


## La boule part de « from » dans le sens « dir » ; advance() à chaque image.
func fly(from: Vector3, dir: Vector3, speed: float) -> void:
	position = from
	_from = from
	_speed = dir.normalized() * speed
	_build(Looks.FIRE.radius, Looks.FIRE.halo, Looks.FIRE.lamp.range)
	_flame.basis = Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.99 else Vector3.RIGHT) \
			* Basis.from_scale(Vector3.ONE * float(Looks.FIRE.radius))
	_heart = _glow(Looks.FIRE.heart, 3, {"along": dir.normalized()})
	# Les braises restent où elles sont nées : leur repère ne suit pas la boule.
	var embers := _add("swarm", Looks.FIRE.trail, {"way": Parts.Way.TRAIL, "path": _speed}, self, TRAIL_ROOM)
	embers.top_level = true
	embers.position = from
	_tail = Looks.FIRE.trail.span
	_wake = WakeView.new()
	add_child(_wake)
	_wake.setup(KEY)
	_wake.follow(from, 1.0, 0.0)


func _add(sort: String, look: Dictionary, more: Dictionary, parent: Node3D, room: float) -> MultiMeshInstance3D:
	var values := look.duplicate()
	values.erase("count")
	values.merge(more)
	var grains := Parts.paint(sort, KEY, values, 1 if sort == "swarm" else 0)
	_grains.append(grains)
	return Parts.swarm(parent, grains, look.count, room)


## Le vol s'arrête : la boule disparaît, ses dernières braises finissent.
func end(at := Vector3.INF) -> void:
	if _ended >= 0.0:
		return
	_ended = 0.0
	_flame.visible = false
	_halo.visible = false
	_heart.visible = false
	_lamp.visible = false
	var flown := _clock if at == Vector3.INF else (at - _from).length() / maxf(_speed.length(), 0.01)
	for one in _grains:
		one.set_shader_parameter("flight", minf(flown, _clock + 0.05))


## Vrai tant qu'il reste quelque chose à voir du vol.
func advance(delta: float) -> bool:
	_clock += delta
	for one: ShaderMaterial in [_paint, _halo.material_override] + _grains:
		one.set_shader_parameter("clock", _clock)
		one.set_shader_parameter("age", _clock)
	if _ended >= 0.0:
		_ended += delta
		_wake.follow(position, 0.0, delta)
		return _ended < _tail
	position = _from + _speed * _clock
	_wake.follow(position, 1.0, delta)
	_lamp.light_energy = float(Looks.FIRE.lamp.energy) * Parts.flicker(_clock)
	return true
