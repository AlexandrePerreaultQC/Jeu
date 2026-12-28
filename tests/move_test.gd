extends SceneTree
## L'eau freine selon sa profondeur (joueurs, bots, bêtes, montures), et le joueur fait le
## grand saut en demandant « jump » au serveur.
## godot --headless --fixed-fps 60 --path . -s tests/move_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

var _errors := ErrorCounter.new()
var _failures := 0
var _checks := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_table()
	var data := IslandGenerator.generate(1)
	_water(data)
	_chained_jumps(data)
	_check(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ move_test : %d vérifications, %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : ", message)


func _table() -> void:
	_check(Rules.wade_pace(0.0) == 1.0, "freiné au sec")
	var last := 1.0
	for k in range(1, 30):
		var pace := Rules.wade_pace(k * 0.1)
		_check(pace <= last, "plus profond, plus vite à %.1f m" % (k * 0.1))
		last = pace
	_check(is_equal_approx(last, Rules.WADE.pace), "fond : %.2f" % last)


func _water(data: IslandData) -> void:
	# Le lit d'une rivière est sous l'eau, à gué ; un pont au-dessus reste au sec.
	var deepest := Vector3.ZERO
	var depth := 0.0
	for river in data.rivers:
		for p: Vector3 in river.points:
			var feet := Vector3(p.x, data.height_at(p.x, p.z), p.z)
			var here := data.water_depth(feet)
			if here > depth and here < 1.3 and maxf(absf(p.x), absf(p.z)) < 600.0:
				depth = here
				deepest = feet
	_check(depth > 0.7, "pas de rivière profonde (%.2f m)" % depth)
	_check(data.water_depth(deepest + Vector3.UP * 3.0) == 0.0, "en l'air, encore mouillé")
	var marsh := 0.0
	for grove in data.groves:
		if grove.has("water"):
			for x in range(-30, 31, 2):
				for z in range(-30, 31, 2):
					var p: Vector2 = grove.pos + Vector2(x, z)
					marsh = maxf(marsh, data.water_depth(Vector3(p.x, data.height_at(p.x, p.y), p.y)))
	_check(marsh > 0.2, "marais à sec (%.2f m)" % marsh)
	# Un bot avance moins vite dans la rivière qu'au sec.
	var sim := MatchSim.new()
	sim.setup(data, 7, 1) # le second est un bot
	for f in sim.fighters:
		f.alive = f.id <= 2
	sim.alive_count = 2
	var bot := sim.fighters[1]
	bot.awake = true
	sim.fighters[0].pos = deepest + Vector3(30, 0, 0)
	sim.fighters[0].pos.y = data.height_at(sim.fighters[0].pos.x, sim.fighters[0].pos.z)
	bot.pos = deepest
	var pace: float = sim._wade(bot)
	_check(pace < 0.8, "rivière : facteur %.2f" % pace)
	var fastest := 0.0
	for dir: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.BACK, Vector3.FORWARD]:
		for k in 6:
			bot.pos = deepest
			bot.intent.move_dir = dir
			bot.intent.aim = dir
			sim._move(bot, Rules.TICK)
			fastest = maxf(fastest, bot.speed)
	_check(fastest > 0.5 and fastest < Rules.WALK_SPEED * bot.pace * 0.85,
			"bot dans l'eau : %.2f m/s" % fastest)


## Des sauts enchaînés, position annoncée de plus en plus haut : sur terrain nu, le serveur ne
## laisse jamais monter plus d'un saut.
func _chained_jumps(data: IslandData) -> void:
	var sim := MatchSim.new()
	sim.setup(data, 7, 1)
	var f := sim.fighters[0]
	var start := f.pos
	_check(not sim._on_structure(start), "l'essai attend un terrain nu au départ")
	sim._budget[f.id] = 5.0
	for n in 5:
		f.intent.jump = false
		f.intent.jump_dir = Vector3.ZERO
		sim._start_jump(f)
		while f.pos.y < start.y + 20.0 and sim._apply_claim(f, f.pos + Vector3.UP * 0.5):
			pass
		sim._count_down(f, 0.55)
	var height := f.pos.y - start.y
	_check(height <= float(Rules.JUMP.height) + MatchSim.CLAIM_AIR + 0.1,
			"sauts enchaînés : %.1f m au-dessus du sol" % height)
