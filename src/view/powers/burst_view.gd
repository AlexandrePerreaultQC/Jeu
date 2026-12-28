extends Node3D
## Un éclat bref, décrit par une entrée de BURSTS (power_looks.gd) : coup de vent, poussière,
## explosion, don d'un pouvoir. pop() le crée, advance() le fait vivre et dit s'il reste.

const Looks := preload("res://src/powers/power_looks.gd")
const Parts := preload("res://src/view/powers/power_parts.gd")

const STEP := 1.5       ## le sol plus loin que ça (m) : aucun tapis, l'éclat est en l'air
const CELLS := 10       ## finesse d'un tapis

var kind := ""                ## son entrée dans BURSTS

var _age := 0.0
var _seconds := 1.0
var _paints: Array[Array] = [] ## [matière, retard]
var _halos: Array[Array] = []  ## [nœud, matière, réglages]
var _lamps: Array[Array] = []  ## [lampe, réglages]


## ground : (x, z) -> hauteur du sol, pour les ondes et les brûlures.
func pop(what: String, key: String, at: Vector3, ground: Callable) -> void:
	kind = what
	position = at
	var look: Dictionary = Looks.BURSTS[kind]
	_seconds = look.seconds
	var seed := fposmod(at.x * 0.37 + at.z * 0.61, 1.0)
	for part: Array in look.parts:
		var with: Dictionary = part[1]
		var up := Vector3.UP * float(with.get("up", 0.0))
		match part[0]:
			"lamp":
				var lamp := Parts.lamp(self, key, with.range)
				lamp.position = up
				_lamps.append([lamp, with])
			"halo":
				var halo := Parts.halo(self, key, with.radius, {"rays": with.get("rays", 0.0),
						"white": with.get("white", 1.0)}, 2)
				halo.position = up
				_halos.append([halo, halo.material_override, with])
			"ground":
				if ground.is_valid() and absf(float(ground.call(at.x, at.z)) - at.y) > STEP:
					continue
				var carpet := Parts.paint("ground", key, _own(with), -1)
				carpet.set_shader_parameter("half_size", with.half)
				carpet.set_shader_parameter("seed", seed)
				Parts.show(self, Parts.carpet(at, with.half, ground, CELLS), carpet)
				_paints.append([carpet, 0.0])
			"blast":
				var fire := Parts.paint("blast", key, _own(with), 1)
				Parts.cluster(self, fire, with.count, with.reach * 1.6).position = up
				_paints.append([fire, 0.0])
			_:
				var values := _own(with)
				values.way = Parts.Way.BURST
				if part[0] == "dust":
					values.merge(Looks.DUST)
				var grains := Parts.paint(part[0], key, values, 1 if part[0] == "swarm" else 0)
				Parts.swarm(self, grains, with.count, with.reach * 1.5 + 2.0).position = up
				_paints.append([grains, with.get("late", 0.0)])
	advance(0.0)


## Les réglages qui vont au shader : tout, sauf ce que cette vue lit elle-même.
static func _own(with: Dictionary) -> Dictionary:
	var out := with.duplicate()
	for name: String in ["up", "count", "half", "late"]:
		out.erase(name)
	return out


func advance(delta: float) -> bool:
	_age += delta
	for one in _paints:
		one[0].set_shader_parameter("age", _age - float(one[1]))
		one[0].set_shader_parameter("clock", _age)
	for one in _halos:
		var left := clampf(1.0 - _age / float(one[2].span), 0.0, 1.0)
		one[0].visible = left > 0.0
		one[0].scale = Vector3.ONE * float(one[2].radius) * (1.25 - 0.55 * left)
		one[1].set_shader_parameter("power", left * left)
		one[1].set_shader_parameter("clock", _age)
	for one in _lamps:
		var left := clampf(1.0 - _age / float(one[1].span), 0.0, 1.0)
		one[0].visible = left > 0.0
		one[0].light_energy = float(one[1].energy) * left * left * Parts.flicker(_age)
	return _age < _seconds
