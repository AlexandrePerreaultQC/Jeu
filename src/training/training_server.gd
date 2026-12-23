extends "res://src/net/match_server.gd"
## Le serveur de l'entraînement, hors ligne seulement.

const TrainingSim := preload("res://src/training/training_sim.gd")

const MODE := "training" ## clé de l'écran de départ ; la partie elle-même est en solo


func start(data: IslandData, match_seed: int, _humans: int,
		_mode := Rules.DEFAULT_MODE, _crowned := "") -> void:
	super.start(data, match_seed, 1)


func _new_sim() -> MatchSim:
	return TrainingSim.new()


## Vers quoi le joueur se tourne en arrivant.
func look_at_start() -> Vector3:
	var arena: Dictionary = (sim as TrainingSim).arena
	var ahead: Vector2 = arena.centre + arena.forward * 10.0
	return Vector3(ahead.x, sim.ground.ground_y(ahead.x, ahead.y), ahead.y)
