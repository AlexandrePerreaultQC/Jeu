extends "res://src/game/match_sim.gd"
## La vraie simulation, sur la vraie île : un seul combattant, placé devant le boss choisi,
## portes ouvertes, sans brume. Elle s'arrête à la chute du boss ou du joueur.

const Lab := preload("res://boss_lab/boss_lab_rules.gd")
const Arena := preload("res://src/training/arena.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")
const Creature := preload("res://src/creatures/creature.gd")
const WAYS := 16 ## directions essayées autour du boss
## Une brume qui ne touche personne et ne bouge pas.
const CALM_MIST := {"radius": 3000.0, "next_radius": 3000.0, "left": 0.0, "shrinking": false,
		"damage": 0.0}

var config := Lab.default_config()
var foe: Creature
var outcome := "" ## "", "won" ou "lost"


func setup(island: IslandData, match_seed: int, humans: int,
		match_mode := Rules.DEFAULT_MODE, public := 0) -> void:
	for lair: Dictionary in island.lairs: # la version choisie attend dans son repaire
		if config.kind in lair.spec.bosses:
			lair.boss = config.kind
	super.setup(island, match_seed, humans, match_mode, public)
	tick = roundi(Lab.START / Rules.TICK)
	time = tick * Rules.TICK
	gate_time = time
	ground.gates_open = true
	mist = _mist_now()
	sky = _sky_now()
	for f in fighters:
		f.alive = f.human
	alive_count = humans
	var f := fighters[0]
	_equip(f)
	var at := _meet(config.kind)
	f.pos = Vector3(at.x, ground.ground_y(at.x, at.y), at.y)
	_update_awake()


func step() -> void:
	super.step()
	if outcome == "" and not foe.alive:
		outcome = "won"


func _equip(f: Fighter) -> void:
	f.weapons[0] = config.weapon
	f.weapons[1] = config.spare
	f.active_slot = 0
	f.armor = config.armor
	f.shield = config.shield
	f.arrows = Rules.MAX_ARROWS
	for item: String in Lab.SUPPLIES:
		f.supplies[item] = Lab.SUPPLIES[item]


## Trouve le boss (ou le pose, s'il n'a pas de lieu sur l'île) et rend la place du joueur.
func _meet(kind: String) -> Vector2:
	for c in population.list:
		if c.alive and c.kind == kind:
			foe = c
			break
	if foe == null:
		var arena: Dictionary = Arena.find(self)
		var p: Vector2 = arena.centre + arena.forward * Lab.SPAWN_AHEAD * 0.5
		foe = population.add(self, kind, p, -1, -1)
		if foe.stats.has("moves"):
			foe.steady_until = INF
			population.casters.append(foe)
		return arena.centre - arena.forward * Lab.SPAWN_AHEAD * 0.5
	if foe.stats.has("domain"):
		return ThroneHall.threshold()
	var centre := Vector2(foe.pos.x, foe.pos.z)
	var wanted: float = minf(Lab.DISTANCE, float(foe.stats.get("arena", Lab.DISTANCE)))
	var toward := centre.direction_to(Vector2.ZERO)
	var distance := wanted
	while distance > 3.0:
		for k in WAYS:
			var way := toward.rotated(k * TAU / WAYS)
			if range(2, int(distance) + 1).all(func(step_m: int) -> bool:
					var q := centre + way * step_m
					return ground.is_free(q.x, q.y)):
				return centre + way * distance
		distance -= 1.0
	return centre + toward * 3.0


func _mist_now() -> Dictionary:
	return CALM_MIST.duplicate()


func _check_gates() -> void:
	pass


func _check_end() -> void:
	pass


## Le joueur ne meurt pas : le combat s'arrête et l'on recommence.
func _spare(f: Fighter) -> bool:
	if not f.human:
		return false
	f.hp = Rules.MAX_HP
	outcome = "lost"
	return true
