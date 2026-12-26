extends "res://src/game/match_sim.gd"
## La partie d'entraînement : la vraie simulation, sur la vraie île, avec les vraies règles.
## Seuls changent la brume (calme), l'heure (toujours le matin), les portes (fermées), la
## mort (on se relève) et la fin (aucune). Les autres combattants sont retirés.

const Arena := preload("res://src/training/arena.gd")
const Course := preload("res://src/training/course.gd")

const START := 100.0      ## heure de partie au début : la trêve est finie
const SKY_AT := 0.0       ## le ciel reste celui du débarquement : matin, sans pluie
## Une brume qui ne touche personne et ne bouge pas.
const CALM_MIST := {"radius": 3000.0, "next_radius": 3000.0, "left": 0.0, "shrinking": false,
		"damage": 0.0}

var arena := {}
var course := Course.new() ## les leçons
var _fallen := false


func setup(island: IslandData, match_seed: int, humans: int,
		match_mode := Rules.DEFAULT_MODE, public := 0) -> void:
	super.setup(island, match_seed, humans, match_mode, public)
	tick = roundi(START / Rules.TICK)
	time = tick * Rules.TICK
	mist = _mist_now()
	sky = _sky_now()
	arena = Arena.find(self)
	meteor.phase = meteor.Phase.OFF
	for f in fighters:
		f.alive = f.human
	alive_count = humans
	var at: Vector2 = arena.centre
	fighters[0].pos = Vector3(at.x, ground.ground_y(at.x, at.y), at.y)
	course.setup(self)
	_update_awake()


func step() -> void:
	super.step()
	if _fallen:
		_fallen = false
		course.fallen(self)
	course.step(self)


func _mist_now() -> Dictionary:
	return CALM_MIST.duplicate()


func _sky_now() -> Dictionary:
	return weather.at(SKY_AT)


func _check_gates() -> void:
	pass


func _check_end() -> void:
	pass


## Personne ne meurt à l'entraînement (les bêtes et les habitants, si). Le joueur tombé
## se relève au départ.
func _spare(f: Fighter) -> bool:
	f.hp = Rules.MAX_HP
	if f.human:
		_fallen = true # après la résolution du tic : on ne déplace personne en plein calcul
	return true
