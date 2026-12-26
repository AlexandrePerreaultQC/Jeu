extends Node3D
## L'arrivée en barque, et les coffres posés sur les plages. N'affiche que ce que le client
## a reçu ; rien n'est décidé ici.

const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const LandingRules := preload("res://src/game/landing_rules.gd")
const HomeMesh := preload("res://src/world/home_mesh.gd")

const WOOD := Color(0.42, 0.27, 0.15)
const SAIL := Color(0.92, 0.88, 0.76)
const CHEST_BOX := Vector3(1.0, 0.45, 0.6)
const LID_OPEN := 1.9
const SEA_RUN := 45.0 ## mètres parcourus par la barque
const CAMERA_BACK := 11.0
const CAMERA_UP := 5.0

var camera := Camera3D.new()
var boat := Node3D.new()

var _data: IslandData
var _client: MatchClient
var _player: Node3D
var _chests := {} ## numéro -> {node, lid, open}
var _seen: Dictionary = {}
var _left := 0.0
var _sailing := false
var _wood := _material(WOOD)


func setup(data: IslandData, client: MatchClient, player: Node3D) -> void:
	_data = data
	_client = client
	_player = player
	_build_boat()
	boat.visible = false
	add_child(boat)
	add_child(camera)


static func _material(color: Color) -> StandardMaterial3D:
	var out := StandardMaterial3D.new()
	out.albedo_color = color
	out.roughness = 1.0
	return out


func _box(parent: Node3D, at: Vector3, size: Vector3, material: Material) -> void:
	var node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	node.mesh = mesh
	node.position = at
	parent.add_child(node)


## La proue vers -Z.
func _build_boat() -> void:
	_box(boat, Vector3(0, 0.15, 0), Vector3(2.0, 0.3, 4.2), _wood)
	for side: float in [-1.0, 1.0]:
		_box(boat, Vector3(side * 1.0, 0.5, 0), Vector3(0.2, 0.6, 4.2), _wood)
		_box(boat, Vector3(0, 0.5, side * 2.1), Vector3(2.2, 0.6, 0.2), _wood)
	_box(boat, Vector3(0, 2.0, 0), Vector3(0.14, 3.4, 0.14), _wood)
	_box(boat, Vector3(0, 2.4, 0.1), Vector3(2.2, 2.0, 0.06), _material(SAIL))


func _process(delta: float) -> void:
	if _client == null:
		return
	_show_chests()
	var state := _client.landing
	var sailing: bool = state.get("phase") == "sail"
	if sailing != _sailing:
		_sailing = sailing
		boat.visible = sailing
		_player.visible = not sailing
		if sailing:
			camera.make_current()
			# À terre, il regarde vers l'intérieur de l'île.
			_player.place(state.spot + Vector3.UP * 0.3, Vector3(0, _data.castle_y, 0))
		else:
			camera.clear_current()
	if not sailing:
		return
	if not is_same(state, _seen):
		_seen = state
		_left = state.left
	_left = maxf(_left - delta, 0.0)
	var spot: Vector3 = state.spot
	var out := Vector3(spot.x, 0, spot.z).normalized()
	var shore := Vector3(spot.x, 0, spot.z)
	for k in 40: # jusqu'à l'eau
		if _data.height_at(shore.x, shore.z) < 0.0:
			break
		shore += out * 2.0
	var share := ease(1.0 - _left / LandingRules.SAIL_SECONDS, -1.6)
	boat.position = shore + out * SEA_RUN * (1.0 - share) + Vector3.UP * 0.1
	boat.look_at(boat.position - out, Vector3.UP)
	camera.position = boat.position + out * CAMERA_BACK + Vector3.UP * CAMERA_UP
	camera.look_at(boat.position - out * 8.0 + Vector3.UP, Vector3.UP)


func _show_chests() -> void:
	for info: Dictionary in _client.beach_chests:
		if not _chests.has(info.id):
			_chests[info.id] = _build_chest(info.pos)
		var chest: Dictionary = _chests[info.id]
		if info.open and not chest.open:
			chest.open = true
			chest.lid.rotate_object_local(Vector3.RIGHT, -LID_OPEN)


func _build_chest(top: Vector3) -> Dictionary:
	var node := Node3D.new()
	node.position = top - Vector3.UP * LandingRules.CHEST_HEIGHT
	node.rotation.y = atan2(-top.x, -top.z) + PI # ouvert vers la mer
	add_child(node)
	_box(node, Vector3(0, CHEST_BOX.y * 0.5, 0), CHEST_BOX, _wood)
	var lid := MeshInstance3D.new()
	lid.mesh = HomeMesh.chest_lid(AABB(Vector3.ZERO, CHEST_BOX), _wood_paint())
	lid.position = Vector3(0, CHEST_BOX.y, -CHEST_BOX.z * 0.5)
	node.add_child(lid)
	return {"node": node, "lid": lid, "open": false}


## Le couvercle porte ses couleurs dans ses sommets.
func _wood_paint() -> StandardMaterial3D:
	var out := _material(Color.WHITE)
	out.vertex_color_use_as_albedo = true
	out.cull_mode = BaseMaterial3D.CULL_DISABLED
	return out
