extends Node3D
## La cloche de chaque village, dans le campanile de son puits (un seul modèle, posé par island_view.gd) : elle se balance
## quand le serveur dit qu'elle sonne. Affichage seul, sans collision (elle est hors de portée).

const IslandData := preload("res://src/world/island_data.gd")
const Styles := preload("res://src/world/island_styles.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Alarm := preload("res://src/creatures/alarm.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const PropModel := preload("res://src/view/prop_model.gd")

const AXIS := 0.35        ## l'axe de la cloche, au-dessus de l'endroit d'où on l'entend (m)
const SEEN := 260.0       ## au-delà, la cloche n'est plus dessinée
const SWING := 0.65       ## radians
const SWING_SPEED := 5.5
const SWING_SECONDS := 2.6 ## après le dernier coup

var _bells: Array[Node3D] = []
var _left: Array[float] = []
var _clock := 0.0


func setup(data: IslandData, client: MatchClient) -> void:
	for village in data.villages.size():
		var swing := Node3D.new()
		swing.position = Alarm.bell_pos(data, village) + Vector3.UP * AXIS
		for piece in PropModel.build(swing, PropLooks.of("bell", Styles.of_village(data, village))):
			if piece.visibility_range_end == 0.0:
				piece.visibility_range_end = SEEN
		add_child(swing)
		_bells.append(swing)
		_left.append(0.0)
	client.bell_rung.connect(_on_bell)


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
