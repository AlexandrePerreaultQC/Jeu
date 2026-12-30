extends Node3D
## La charrette du convoi : caisse, ridelles, coffre, timon, deux roues à rayons qui tournent
## et son attelage de chevaux (convoy_catalog.gd TEAM).
## Même interface que les autres vues de créatures (creatures_view.gd).

const AnimalView := preload("res://src/view/animal_view.gd")
const ChestView := preload("res://src/view/chest_view.gd")
const Data := preload("res://src/creatures/convoy_catalog.gd")
const Styles := preload("res://src/world/island_styles.gd")

const WOOD := Color(0.45, 0.30, 0.17)
const DARK := Color(0.24, 0.16, 0.10)
const IRON := Color(0.30, 0.31, 0.33)
const WHEEL := 0.55
const CHEST_SIZE := Vector3(1.0, 0.6, 0.7)
const CHEST_AT := Vector3(0, 0.77, 0.45) ## sur le plancher, tourné vers l'arrière

var delay := 0.15 ## retard d'affichage, en secondes

var _body := Node3D.new() ## tout le dessin, reculé sous le conducteur
var _led := false         ## conduite par le joueur : accrochée à lui, sans retard
var _speed := 0.0
var _wheels: Array[Node3D] = []
var _horses: Array[Node3D] = []
var _places: Array[Vector3] = []
var _goal := Vector3.ZERO
var _turn := 0.0


func setup(info: Dictionary) -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	position = info.pos
	rotation.y = info.heading
	_goal = info.pos
	_turn = info.heading
	add_child(_body)
	_box(_body, Vector3(1.4, 0.14, 2.2), Vector3(0, 0.7, 0), WOOD)
	for s: float in [-1.0, 1.0]:
		_box(_body, Vector3(0.1, 0.4, 2.2), Vector3(0.68 * s, 0.95, 0), DARK)
		_box(_body, Vector3(1.3, 0.4, 0.1), Vector3(0, 0.95, 1.08 * s), DARK)
		var wheel := Node3D.new()
		wheel.position = Vector3(0.86 * s, WHEEL, 0.2)
		_body.add_child(wheel)
		_wheels.append(wheel)
		# Une roue ordinaire : rayons jusqu'à la jante de bois, cerclée de fer, et le moyeu.
		for k in 4:
			_box(wheel, Vector3(0.06, WHEEL * 2.0 - 0.14, 0.07), Vector3.ZERO, WOOD).rotation.x = k * PI / 4.0
		for k in 16:
			var a := k * TAU / 16.0
			var out := Vector3(0, cos(a), sin(a))
			_box(wheel, Vector3(0.12, 0.09, (WHEEL - 0.08) * TAU / 16.0 + 0.02), out * (WHEEL - 0.085), DARK).rotation.x = a
			_box(wheel, Vector3(0.13, 0.045, WHEEL * TAU / 16.0 + 0.01), out * (WHEEL - 0.022), IRON).rotation.x = a
		_box(wheel, Vector3(0.2, 0.2, 0.2), Vector3.ZERO, IRON)
	var chest := ChestView.make(Styles.GUILD, CHEST_SIZE)
	chest.position = CHEST_AT
	_body.add_child(chest)
	for x: float in [-0.32, 0.3]:
		_box(_body, Vector3(0.5, 0.45, 0.5), Vector3(x, 0.99, -0.5), Color(0.66, 0.56, 0.36)) # sacs
	_harness(int(info.id))


## Les chevaux, le timon entre eux, la volée et les traits.
func _harness(id: int) -> void:
	var team: Dictionary = Data.TEAM
	var ahead: float = team.ahead
	_box(_body, Vector3(0.1, 0.1, ahead - 0.5), Vector3(0, 0.82, -1.1 - (ahead - 0.5) * 0.5), WOOD) # timon
	_box(_body, Vector3(1.5, 0.09, 0.1), Vector3(0, 0.82, -1.35), WOOD) # palonnier
	_box(_body, Vector3(1.4, 0.07, 0.09), Vector3(0, 1.05, -ahead - 0.45), DARK) # joug
	for x: float in team.across:
		for side: float in [-0.3, 0.3]:
			_box(_body, Vector3(0.035, 0.035, ahead - 1.0), Vector3(x + side, 0.92, -1.35 - (ahead - 1.0) * 0.5), DARK)
		var horse := AnimalView.new()
		horse.towed = true
		_body.add_child(horse)
		var at := Vector3(x, 0.0, -ahead)
		horse.setup({"id": id * 2 + _horses.size(), "kind": team.kind, "pos": at, "heading": 0.0, "speed": 0.0})
		_horses.append(horse)
		_places.append(at)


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


## Conduite par le joueur (match_view.gd), comme une monture.
func lead(heading: float, speed: float) -> void:
	if not _led:
		_led = true
		position = Vector3.ZERO
		_body.position.z = Data.DRIVER_AHEAD
	rotation.y = heading
	_speed = speed


func seat() -> Dictionary:
	return {}


func set_coat(_coat: String) -> void:
	pass


func apply(info: Dictionary) -> void:
	_body.position.z = Data.DRIVER_AHEAD if info.get("rider", 0) != 0 else 0.0
	_goal = info.pos
	_turn = info.heading


func _process(delta: float) -> void:
	var rolled := _speed * delta
	if not _led:
		var share := minf(delta / maxf(delay, 0.02), 1.0)
		var before := position
		position = position.lerp(_goal, share)
		rotation.y = lerp_angle(rotation.y, _turn, share)
		rolled = Vector2(position.x - before.x, position.z - before.z).length()
	for wheel in _wheels:
		wheel.rotate_x(-rolled / WHEEL)
	# Les chevaux marchent du pas de la charrette.
	var pace := rolled / maxf(delta, 0.001)
	for k in _horses.size():
		_horses[k].apply({"pos": _places[k], "heading": 0.0, "speed": pace if pace > 0.1 else 0.0})


func play_hurt() -> void:
	var tween := create_tween()
	tween.tween_property(self, "scale", Vector3.ONE * 1.04, 0.06)
	tween.tween_property(self, "scale", Vector3.ONE, 0.1)


## Brisée : elle verse, puis disparaît.
func play_death() -> void:
	set_process(false)
	for horse in _horses: # dételés : ils s'enfuient
		horse.queue_free()
	_horses.clear()
	var tween := create_tween()
	tween.tween_property(self, "rotation:z", 1.2, 0.6)
	tween.tween_interval(6.0)
	tween.tween_callback(queue_free)


func play_attack(_weapon: String) -> void:
	pass


func play_block(_parry: bool, _broken: bool) -> void:
	pass
