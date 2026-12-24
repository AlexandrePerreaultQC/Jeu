extends Node3D
## La cloche de chaque village, sur un campanile au-dessus du puits : elle se balance quand
## le serveur dit qu'elle sonne. Affichage seul, sans collision (il est hors de portée).

const IslandData := preload("res://src/world/island_data.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/creatures/routine_catalog.gd")
const Alarm := preload("res://src/creatures/alarm.gd")
const LootView := preload("res://src/view/loot_view.gd")

const WOOD := Color(0.36, 0.23, 0.13)
const TILE := Color(0.55, 0.20, 0.12)
const BRONZE := Color(0.80, 0.58, 0.22)
const SEEN := 260.0       ## au-delà, le campanile n'est plus dessiné
const SWING := 0.65       ## radians
const SWING_SPEED := 5.5
const SWING_SECONDS := 2.6 ## après le dernier coup

var _bells: Array[Node3D] = []
var _left: Array[float] = []
var _clock := 0.0


func setup(data: IslandData, client: MatchClient) -> void:
	var frame := _frame()
	var bell := _bell()
	for village in data.villages.size():
		var at := Alarm.bell_pos(data, village)
		var post := MeshInstance3D.new()
		post.mesh = frame
		post.position = at
		post.visibility_range_end = SEEN
		add_child(post)
		var swing := MeshInstance3D.new()
		swing.mesh = bell
		swing.position = at + Vector3.UP * 0.35 # l'axe
		swing.visibility_range_end = SEEN
		add_child(swing)
		_bells.append(swing)
		_left.append(0.0)
	client.bell_rung.connect(_on_bell)


## Deux montants sur le toit du puits, une poutre et un petit toit.
static func _frame() -> ArrayMesh:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	var base := 2.9 - float(Catalog.BELL.height) # le faîte du puits
	for x: float in [-0.55, 0.55]:
		mb.box(id, Vector3(x - 0.07, base, -0.07), Vector3(x + 0.07, 0.55, 0.07), WOOD)
	mb.box(id, Vector3(-0.65, 0.33, -0.08), Vector3(0.65, 0.47, 0.08), WOOD)
	mb.gable(id, 0.8, 0.5, 0.55, 0.45, TILE, WOOD, 0.1)
	return mb.mesh(LootView.material())


## La cloche, pendue sous son axe.
static func _bell() -> ArrayMesh:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	mb.cone(id, Vector3(0, -0.62, 0), 0.34, 0.24, 0.14, 10, BRONZE.darkened(0.15))
	mb.cone(id, Vector3(0, -0.50, 0), 0.24, 0.16, 0.34, 10, BRONZE)
	mb.cone(id, Vector3(0, -0.17, 0), 0.16, 0.05, 0.13, 10, BRONZE.lightened(0.1))
	mb.box(id, Vector3(-0.04, -0.74, -0.04), Vector3(0.04, -0.6, 0.04), WOOD.darkened(0.3))
	return mb.mesh(LootView.material())


func _on_bell(pos: Vector3) -> void:
	for k in _bells.size():
		if _bells[k].position.distance_to(pos) < 2.0:
			_left[k] = SWING_SECONDS


func _process(delta: float) -> void:
	_clock += delta
	for k in _bells.size():
		if _left[k] <= 0.0:
			continue
		_left[k] -= delta
		var strength := clampf(_left[k] / SWING_SECONDS, 0.0, 1.0)
		_bells[k].rotation.x = sin(_clock * SWING_SPEED) * SWING * strength
