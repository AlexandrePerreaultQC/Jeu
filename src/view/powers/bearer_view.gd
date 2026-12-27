extends Node3D
## Tout ce qu'un pouvoir montre autour d'un combattant : les lueurs qui tournent, les rubans
## de sa course, les ailes du sprint, la flamme qu'il incante. Les réglages sont dans
## power_looks.gd ; show_state() à chaque image, d'après ce que le client sait de lui.

const Looks := preload("res://src/powers/power_looks.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Parts := preload("res://src/view/powers/power_parts.gd")
const WakeView := preload("res://src/view/powers/wake_view.gd")
const FireView := preload("res://src/view/powers/fire_view.gd")

const APPEAR := 0.5       ## secondes pour que les lueurs paraissent ou s'éteignent
const DRIFT_SMOOTH := 9.0 ## la traîne des lueurs suit la vitesse sans à-coup
const DRIFT_MAX := 2.0
const RUNNING := 0.15     ## ce qui reste des lueurs quand ses rubans les remplacent
const WING_SPEED := 5.0   ## déploiement des ailes, par seconde
const ROOM := 2.6
const HAND := Vector3(-0.42, 1.5, -0.3) ## la main qui incante, sans corps connu

var key := ""

var _clock := 0.0
var _last := Vector3.INF
var _drift := Vector3.ZERO
var _aura: Node3D
var _paints: Array[ShaderMaterial] = []
var _aura_key := ""
var _shown := 0.0
var _wakes := {}          ## pouvoir -> WakeView
var _wings: Array[MeshInstance3D] = []
var _wing_paint: ShaderMaterial
var _open := 0.0
var _fire: FireView
var _cast := 0.0


## state : {key, dash, sprint, leap, cast} ; at : ses pieds, dans le monde ; rig : son corps
## (body_rig.gd) ou null ; near : assez près pour qu'on voie les détails.
func show_state(state: Dictionary, at: Vector3, rig: Node3D, near: bool, delta: float) -> void:
	_clock += delta
	if _last != Vector3.INF and delta > 0.0:
		var speed := ((at - _last) / delta).limit_length(DRIFT_MAX)
		_drift = _drift.lerp(speed, 1.0 - exp(-DRIFT_SMOOTH * delta))
	_last = at
	key = state.key
	global_position = at
	_show_aura(near, state.get("dash", false) or state.get("sprint", false) or state.get("leap", false), delta)
	for power: String in ["dash", "sprint", "leap"]:
		var on: bool = state.get(power, false)
		if on or _wakes.has(power):
			_run(power, at, 1.0 if on else 0.0, delta)
	_show_wings(state.get("sprint", false) and near, rig, delta)
	_show_cast(state.get("cast", false), at, rig, delta)


func _show_aura(near: bool, running: bool, delta: float) -> void:
	if key != _aura_key and _shown <= 0.0:
		_build_aura()
	var want := 1.0 if key != "" and key == _aura_key and near else 0.0
	if running:
		want *= RUNNING
	_shown = move_toward(_shown, want, delta / APPEAR * (4.0 if running else 1.0))
	if _aura == null:
		return
	_aura.visible = _shown > 0.0
	if not _aura.visible:
		return
	for paint in _paints:
		paint.set_shader_parameter("clock", _clock)
		paint.set_shader_parameter("power", _shown)
		paint.set_shader_parameter("drift", _drift)


func _build_aura() -> void:
	_aura_key = key
	_paints.clear()
	if _aura != null:
		_aura.queue_free()
		_aura = null
	if key == "":
		return
	_aura = Node3D.new()
	add_child(_aura)
	var look: Dictionary = Looks.LOOKS[key].aura.duplicate()
	var list := []
	list.resize(int(look.count))
	look.erase("count")
	_paints.append(Parts.paint("wisp", key, look, 1))
	var wisps := Parts.show(_aura, Parts.ribbons(list, true), _paints[0])
	wisps.custom_aabb = AABB(Vector3.ONE * -ROOM, Vector3.ONE * ROOM * 2.0)
	if Looks.LOOKS[key].has("embers"):
		var embers: Dictionary = Looks.LOOKS[key].embers.duplicate()
		var count: int = embers.count
		embers.erase("count")
		embers.way = Parts.Way.RISE
		_paints.append(Parts.paint("swarm", key, embers, 1))
		Parts.swarm(_aura, _paints[1], count, ROOM).position.y = 0.25


func _run(power: String, at: Vector3, force: float, delta: float) -> void:
	if not Looks.LOOKS[power].has("wake"):
		return
	if not _wakes.has(power):
		_wakes[power] = WakeView.new()
		add_child(_wakes[power])
		_wakes[power].setup(power)
	_wakes[power].follow(at, force, delta)


func _show_wings(on: bool, rig: Node3D, delta: float) -> void:
	_open = move_toward(_open, 1.0 if on and rig != null else 0.0, delta * WING_SPEED)
	if _open <= 0.0:
		for wing in _wings:
			wing.visible = false
		return
	if _wings.is_empty():
		_wing_paint = Parts.paint("wing", "sprint", {}, 1)
		for i in 2:
			_wings.append(Parts.show(self, Parts.wing(), _wing_paint))
	_wing_paint.set_shader_parameter("clock", _clock)
	_wing_paint.set_shader_parameter("fold", 1.0 - smoothstep(0.0, 1.0, _open))
	for i in 2:
		_wings[i].visible = rig != null
		if rig != null:
			var ankle: Transform3D = rig.ankles[i].global_transform
			_wings[i].global_transform = ankle * Transform3D(Basis.from_scale(Vector3(-1.0 if i == 0 else 1.0, 1, 1)))


func _show_cast(on: bool, at: Vector3, rig: Node3D, delta: float) -> void:
	if not on:
		_cast = 0.0
		if _fire != null:
			_fire.queue_free()
			_fire = null
		return
	if _fire == null:
		_fire = FireView.new()
		add_child(_fire)
		_fire.light()
	_cast += delta
	var hand: Vector3 = rig.wrists[0].global_position if rig != null else at + HAND
	_fire.hold(hand, clampf(_cast / float(PowerRules.POWERS.fire.cast), 0.0, 1.0), delta)


## Plus rien à voir : la vue peut être retirée.
func idle() -> bool:
	if key != "" or _shown > 0.0 or _open > 0.0 or _fire != null:
		return false
	for power: String in _wakes:
		if _wakes[power].visible:
			return false
	return true
