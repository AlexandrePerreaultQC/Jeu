extends "res://src/net/match_server.gd"
## Le serveur de l'essai, hors ligne seulement.

const LabSim := preload("res://boss_lab/boss_lab_sim.gd")
const Lab := preload("res://boss_lab/boss_lab_rules.gd")

var config := Lab.default_config() ## à choisir avant start()


func start(data: IslandData, match_seed: int, _humans: int,
		_mode := Rules.DEFAULT_MODE, _crowned := "", _public_seed := 0) -> void:
	super.start(data, match_seed, 1)
	nav.open_gates()


func tick() -> void:
	if (sim as LabSim).outcome == "":
		super.tick()


func _new_sim() -> MatchSim:
	var made := LabSim.new()
	made.config = config
	return made


## Vers quoi le joueur se tourne en arrivant.
func look_at_start() -> Vector3:
	return (sim as LabSim).foe.pos


func outcome() -> String:
	return (sim as LabSim).outcome
