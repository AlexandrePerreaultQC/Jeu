extends "res://src/net/match_server.gd"
## Le serveur de l'entraînement, hors ligne seulement.

const TrainingSim := preload("res://src/training/training_sim.gd")
const DummyDirector := preload("res://src/training/dummy_director.gd")
const Lessons := preload("res://src/training/lessons.gd")
const Course := preload("res://src/training/course.gd")

## Clé de l'entraînement complet à l'écran de départ (les autres : Lessons.COURSES) ; la
## partie elle-même est en solo.
const MODE := "training"

## Le corps de chacun, à l'écran, quand ce n'est pas celui d'un voyageur : id -> données (match_view.gd, bodies).
const BODIES := {Course.DUMMY: Lessons.DUMMY_BODY}

var course_key := Lessons.FULL ## le parcours joué ; à choisir avant start()


func start(data: IslandData, match_seed: int, _humans: int,
		_mode := Rules.DEFAULT_MODE, _crowned := "", _public_seed := 0) -> void:
	super.start(data, match_seed, 1)
	(sim as TrainingSim).course.fix = false # la position de départ part avec l'accueil


func tick() -> void:
	super.tick()
	var course: RefCounted = (sim as TrainingSim).course
	if course.fix:
		course.fix = false
		_queues[1].append({"k": "fix", "pos": sim.fighters[0].pos})


## Passer, revenir, recommencer : des demandes du joueur, hors ligne seulement.
func skip() -> void:
	(sim as TrainingSim).course.skip(sim)


func previous() -> void:
	(sim as TrainingSim).course.previous(sim)


func restart() -> void:
	(sim as TrainingSim).course.restart(sim)


## Ce que désigne le repère de la leçon (« » : rien).
func lesson_kind() -> String:
	var course: RefCounted = (sim as TrainingSim).course
	return "" if course.finished else course.lesson().get("mark", "")


## La leçon en cours, pour l'écran (course.gd, state).
func lesson_state() -> Dictionary:
	return (sim as TrainingSim).course.state(sim)


func _new_sim() -> MatchSim:
	var made := TrainingSim.new()
	made.course.list = Lessons.of(course_key)
	return made


func _new_bots() -> BotDirector:
	return DummyDirector.new()


## Vers quoi le joueur se tourne en arrivant.
func look_at_start() -> Vector3:
	var arena: Dictionary = (sim as TrainingSim).arena
	var ahead: Vector2 = arena.centre + arena.forward * 10.0
	return Vector3(ahead.x, sim.ground.ground_y(ahead.x, ahead.y), ahead.y)
