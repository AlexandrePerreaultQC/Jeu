extends Node3D
## La charrette du convoi : caisse, ridelles, coffre, brancards et deux roues qui tournent.
## Même interface que les autres vues de créatures (creatures_view.gd).

const WOOD := Color(0.45, 0.30, 0.17)
const DARK := Color(0.24, 0.16, 0.10)
const IRON := Color(0.30, 0.31, 0.33)
const GOLD := Color(0.93, 0.72, 0.22)
const WHEEL := 0.55

var delay := 0.15 ## retard d'affichage, en secondes

var _wheels: Array[Node3D] = []
var _goal := Vector3.ZERO
var _turn := 0.0


func setup(info: Dictionary) -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	position = info.pos
	rotation.y = info.heading
	_goal = info.pos
	_turn = info.heading
	_box(self, Vector3(1.4, 0.14, 2.2), Vector3(0, 0.7, 0), WOOD)
	for s: float in [-1.0, 1.0]:
		_box(self, Vector3(0.1, 0.4, 2.2), Vector3(0.68 * s, 0.95, 0), DARK)
		_box(self, Vector3(1.3, 0.4, 0.1), Vector3(0, 0.95, 1.08 * s), DARK)
		_box(self, Vector3(0.1, 0.1, 1.5), Vector3(0.45 * s, 0.7, -1.8), WOOD) # brancard
		var wheel := Node3D.new()
		wheel.position = Vector3(0.86 * s, WHEEL, 0.2)
		add_child(wheel)
		_wheels.append(wheel)
		for k in 4:
			_box(wheel, Vector3(0.1, WHEEL * 2.0, 0.1), Vector3.ZERO, DARK).rotation.x = k * PI / 4.0
		for k in 8:
			var a := k * TAU / 8.0
			_box(wheel, Vector3(0.12, 0.1, 0.46), Vector3(0, cos(a), sin(a)) * (WHEEL - 0.05), IRON).rotation.x = a + PI * 0.5
	_box(self, Vector3(0.95, 0.5, 0.7), Vector3(0, 1.02, 0.45), Color(0.55, 0.24, 0.12)) # coffre
	_box(self, Vector3(1.0, 0.16, 0.75), Vector3(0, 1.33, 0.45), DARK)
	_box(self, Vector3(0.14, 0.2, 0.04), Vector3(0, 1.18, 0.83), GOLD)
	for x: float in [-0.32, 0.3]:
		_box(self, Vector3(0.5, 0.45, 0.5), Vector3(x, 0.99, -0.5), Color(0.66, 0.56, 0.36)) # sacs


func _box(parent: Node3D, size: Vector3, at: Vector3, color: Color) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 1.0
	mesh.material = material
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.position = at
	parent.add_child(node)
	return node


func apply(info: Dictionary) -> void:
	_goal = info.pos
	_turn = info.heading


func _process(delta: float) -> void:
	var share := minf(delta / maxf(delay, 0.02), 1.0)
	var before := position
	position = position.lerp(_goal, share)
	rotation.y = lerp_angle(rotation.y, _turn, share)
	var rolled := Vector2(position.x - before.x, position.z - before.z).length()
	for wheel in _wheels:
		wheel.rotate_x(-rolled / WHEEL)


func play_hurt() -> void:
	var tween := create_tween()
	tween.tween_property(self, "scale", Vector3.ONE * 1.04, 0.06)
	tween.tween_property(self, "scale", Vector3.ONE, 0.1)


## Brisée : elle verse, puis disparaît.
func play_death() -> void:
	set_process(false)
	var tween := create_tween()
	tween.tween_property(self, "rotation:z", 1.2, 0.6)
	tween.tween_interval(6.0)
	tween.tween_callback(queue_free)


func play_attack(_weapon: String) -> void:
	pass


func play_block(_parry: bool, _broken: bool) -> void:
	pass
