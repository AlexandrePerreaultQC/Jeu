extends SceneTree
## Entraînement : un joueur simulé, qui n'envoie au serveur que des messages, réussit chaque
## leçon sur plusieurs îles ; passer et revenir ; on ne meurt pas et rien ne finit ; dans la
## vraie scène, rien n'est enregistré et les parties solo et duo restent les mêmes.
##   godot --headless --path . -s tests/training_test.gd -- --seeds=1,2,8

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const TrainingServer := preload("res://src/training/training_server.gd")
const Lessons := preload("res://src/training/lessons.gd")
const Course := preload("res://src/training/course.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Body := preload("res://src/view/body_parts.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

var _acts := 0 ## numéro du dernier geste envoyé
var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0
var _seed := 0
var _server: TrainingServer
var _sim: MatchSim
var _course: Course
var _me: Fighter
var _started := false


func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run()
	return false


func _check(ok: bool, text: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC entraînement, île %d : %s" % [_seed, text])


func _run() -> void:
	OS.add_logger(_errors)
	var seeds: Array = [1, 2, 8]
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seeds="):
			seeds = Array(arg.substr(8).split(",")).map(func(s: String) -> int: return s.to_int())
	var first: RefCounted = null
	for seed_value: int in seeds:
		_seed = seed_value
		var data := IslandGenerator.generate(seed_value)
		if first == null:
			first = data
		_test_course(data)
		_test_tutorial(data)
	_seed = seeds[0]
	_test_setup(first)
	_test_navigation(first)
	_test_no_death(first)
	_test_retry(first)
	_test_wanted_retry(first)
	_test_lost_items(first)
	_test_fallen(first)
	_test_parry_timing(first)
	_test_normal_matches(first)
	if not "--sans-scene" in OS.get_cmdline_user_args():
		await _test_scene()
	print("RÉSUMÉ : entraînement, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


# --- Le joueur simulé --------------------------------------------------------

func _start(data: RefCounted, course := Lessons.FULL) -> void:
	_server = TrainingServer.new()
	_server.course_key = course
	_server.start(data, 5, 1)
	_sim = _server.sim
	_course = _sim.course
	_me = _sim.fighters[0]


func _tick() -> void:
	_server.tick()
	_server.take_messages(1)


## Attend sans rien faire : comme un vrai joueur, il envoie quand même son état.
func _wait(seconds: float) -> void:
	for k in roundi(seconds / Rules.TICK):
		_stay(Vector3.FORWARD)


## Un message « move », puis un tic.
func _move(to: Vector3, aim: Vector3, run := false, attack := false, block := false,
		crouch := false) -> void:
	var dir := to - _me.pos
	dir.y = 0.0
	_server.receive(1, {"k": "move", "dir": dir.normalized() if dir.length() > 0.01 else Vector3.ZERO,
			"run": run, "aim": aim.normalized() if aim.length() > 0.01 else Vector3.FORWARD,
			"attack": attack, "pos": to, "block": block, "crouch": crouch})
	_tick()


func _act(action: String, value: int, to := 0) -> void:
	_acts += 1
	_server.receive(1, {"k": "act", "a": action, "v": value, "to": to, "n": _acts})


func _aim_at(at: Vector3) -> Vector3:
	return at - _me.pos


## Immobile : un tic avec cette visée et ces boutons.
func _stay(aim: Vector3, attack := false, block := false, crouch := false) -> void:
	_move(_me.pos, aim, false, attack, block, crouch)


## Marche (ou court) vers un point, à la vitesse permise, jusqu'à « near » mètres.
func _walk(target: Vector3, near := 0.5, run := false, crouch := false, seconds := 30.0) -> bool:
	var path := PackedVector2Array([Vector2(target.x, target.z)])
	if not _server.nav.straight_clear(Vector2(_me.pos.x, _me.pos.z), path[0]):
		var found: PackedVector2Array = _server.nav.path(Vector2(_me.pos.x, _me.pos.z), path[0])
		if not found.is_empty():
			path = found
			path.append(Vector2(target.x, target.z))
	var at := 0
	for k in roundi(seconds / Rules.TICK):
		var here := Vector2(_me.pos.x, _me.pos.z)
		if here.distance_to(Vector2(target.x, target.z)) <= near:
			return true
		while at < path.size() - 1 and here.distance_to(path[at]) < 0.4:
			at += 1
		var speed := Rules.CROUCH_SPEED if crouch else (Rules.RUN_SPEED if run else Rules.WALK_SPEED)
		if run and _me.winded:
			speed = Rules.WALK_SPEED
		if _me.mount != null:
			speed = 11.0 if run else 5.0
		var step := here.move_toward(path[at], speed * Rules.TICK * 0.98)
		var to := Vector3(step.x, 0.0, step.y)
		to.y = _sim.ground.walk_y(_me.pos, to)
		_move(to, Vector3(step.x - here.x, 0.0, step.y - here.y), run, false, false, crouch)
	return false


func _goal(k: int) -> float:
	return _course.state(_sim).goals[k][1]


## La leçon demandée est-elle réussie ? Attend ensuite la suivante.
func _passed(number: int, before: int) -> void:
	var key: String = _course.list[number].key
	_check(_course.successes == before + 1,
			"leçon « %s » non réussie : %s" % [key, _course.state(_sim)])
	if _course.successes != before + 1:
		_course.skip(_sim)
		return
	_wait(Lessons.HOLD + 0.2)
	_check(_course.finished if number == _course.list.size() - 1 else _course.index == number + 1,
			"après « %s » : leçon %d, finie %s" % [key, _course.index, _course.finished])


# --- Chaque leçon ------------------------------------------------------------

func _test_course(data: RefCounted) -> void:
	_start(data)
	for number in Lessons.LESSONS.size():
		var key: String = Lessons.LESSONS[number].key
		_check(_course.index == number and not _course.finished, "leçon attendue : " + key)
		var before := _course.successes
		_check(has_method("_play_" + key), "le joueur simulé ne sait pas jouer « %s »" % key)
		if has_method("_play_" + key):
			call("_play_" + key, before)
		_passed(number, before)
		_check(_sim.winner_id == 0 and _me.alive and _sim.gate_time < 0.0,
				"« %s » : la partie finit, les portes s'ouvrent ou le joueur meurt" % key)
	_check(_course.finished and _course.state(_sim).finished, "l'entraînement ne se termine pas")
	_wait(3.0)
	_check(_sim.winner_id == 0, "la partie se termine après la dernière leçon")


## Le tutoriel court : ses six leçons, jouées par le même joueur ; la dernière est une carte
## qui attend la touche « suivante ». Le parcours complet, lui, ne change pas.
func _test_tutorial(data: RefCounted) -> void:
	_check(Lessons.of(Lessons.FULL) == Lessons.LESSONS, "le parcours complet a changé")
	_start(data, Lessons.QUICK)
	var keys := _course.list.map(func(l: Dictionary) -> String: return l.key)
	_check(keys == ["move", "attack", "guard", "heal", "chest", "goal"], "tutoriel : %s" % [keys])
	_check(_course.state(_sim).count == 6 and _server.course_key == Lessons.QUICK, "compteur")
	var began := _sim.time
	var times := PackedStringArray()
	for number in _course.list.size() - 1:
		var key: String = _course.list[number].key
		var before := _course.successes
		var start := _sim.time
		if key == "guard":
			var dummy := _approach(2.0)
			for k in 600:
				if _course.successes > before:
					break
				_stay(_aim_at(dummy.pos), false, true)
		else:
			call("_play_" + key, before)
		times.append("%s %.0f s" % [key, _sim.time - start])
		_passed(number, before)
	_wait(10.0)
	var card := _course.state(_sim)
	_check(card.key == "goal" and card.goals.is_empty() and not card.done and not card.finished,
			"la carte du but ne reste pas à l'écran : %s" % [card])
	_server.skip()
	_tick()
	_check(_course.finished and _sim.winner_id == 0 and _me.alive, "le tutoriel ne se termine pas")
	_server.previous()
	_check(_course.index == 5 and not _course.finished, "revoir la carte")
	print("île %d : tutoriel joué en %.0f s (%s ; %.0f s sur la carte)" % [
			_seed, _sim.time - began, ", ".join(times), 10.0])


func _mark() -> Vector3:
	var at: Variant = _course.state(_sim).mark
	_check(at != null, "pas de repère pour « %s »" % _course.lesson().key)
	return at if at != null else _me.pos


func _play_move(_before: int) -> void:
	var at := _mark()
	_check(_walk(at, 1.5, true), "repère non rejoint")


## S'approche de l'adversaire, à « gap » mètres.
func _approach(gap: float) -> Fighter:
	var dummy: Fighter = _sim.fighters[Course.DUMMY - 1]
	_walk(dummy.pos, gap)
	return dummy


func _play_attack(before: int) -> void:
	var dummy := _approach(1.8)
	for k in 200:
		if _course.successes > before:
			return
		_stay(_aim_at(dummy.pos), k % 16 < 2)


func _play_guard(before: int) -> void:
	var dummy := _approach(2.0)
	for k in 600: # garde tenue : des coups bloqués
		if _goal(0) >= 2:
			break
		_stay(_aim_at(dummy.pos), false, true)
	for k in 1200: # relâchée, puis levée juste avant l'impact
		if _course.successes > before:
			return
		_stay(_aim_at(dummy.pos), false, dummy.swing != "" and dummy.windup_left < 0.11)


func _play_roll(before: int) -> void:
	for k in 4:
		if _course.successes > before:
			return
		_act("roll", 90 if k % 2 == 0 else 270)
		_wait(1.2)


func _play_power(before: int) -> void:
	var dummy: Fighter = _sim.fighters[Course.DUMMY - 1]
	for shot in 4:
		if _course.successes > before:
			return
		var aim := dummy.pos + Vector3.UP * 1.0 - (_me.pos + Vector3.UP * Rules.SHOT_HEIGHT)
		_stay(aim, false, false)
		_act("power", 0)
		for k in 200:
			_stay(aim, false, false)


func _play_bow(before: int) -> void:
	var dummy: Fighter = _sim.fighters[Course.DUMMY - 1]
	for shot in 6:
		if _course.successes > before:
			return
		var aim := dummy.pos + Vector3.UP * 1.2 - (_me.pos + Vector3.UP * Rules.SHOT_HEIGHT)
		for k in 26:
			_stay(aim, true, true)
		for k in 40:
			_stay(aim, false, true)


func _play_swap(before: int) -> void:
	for k in 3:
		if _course.successes > before:
			return
		_act("swap", 0)
		_wait(0.6)


func _play_heal(_before: int) -> void:
	_act("heal", 0)
	_wait(3.4)


func _play_chest(before: int) -> void:
	var chest: Dictionary = _sim.chests.list[_sim.arena.chest]
	var stand := Vector3(chest.stand.x, chest.pos.y, chest.stand.y)
	_walk(stand, 0.3)
	_act("pickup", 0)
	_wait(0.2)
	if _course.successes == before: # le chemin n'entre pas : posé devant le coffre
		print("île %d : coffre ouvert après un placement direct" % _seed)
		var home: Dictionary = _sim.ground.homes.list[chest.home]
		_me.pos = Vector3(chest.stand.x, home.floor_y, chest.stand.y)
		_act("pickup", 0)
		_wait(0.2)


func _play_horse(before: int) -> void:
	_check(_walk(_mark(), 2.0), "cheval non rejoint")
	_act("mount", 0)
	_wait(0.2)
	_check(_me.mount != null, "pas en selle")
	for lap in 6:
		if _course.successes > before:
			return
		_walk(_course._ground(_sim, Vector2(0, 11 if lap % 2 == 0 else -11)), 1.0, true, false, 4.0)


func _play_trade(_before: int) -> void:
	_check(_walk(_mark(), 2.0), "marchand non rejoint")
	_wait(0.3)
	var offer := _server.sim.population.near(_me.pos, 4.0)
	_check(offer.size() == 1, "%d personnages près du marchand" % offer.size())
	if not offer.is_empty():
		_act("trade", 0, offer[0].id)
		_wait(0.3)


func _play_hide(before: int) -> void:
	_check(_walk(_mark(), 0.3, true), "cachette non rejointe")
	for k in 200:
		if _course.successes > before:
			return
		_stay(Vector3.FORWARD, false, false, true)


func _play_steal(_before: int) -> void:
	var at := _mark()
	_walk(at, 1.6, false, true)
	_act("pickup", _course._loot)
	_move(_me.pos, Vector3.FORWARD, false, false, false, true)
	_check(not _me.wanted, "vol discret repéré")


func _play_escape(before: int) -> void:
	var guard: Fighter = _course._actors.villager
	_walk(_mark(), 1.6)
	_act("pickup", _course._loot)
	_wait(0.1)
	_check(_me.wanted, "le milicien ne voit pas le vol")
	var away := Vector2(_me.pos.x - guard.pos.x, _me.pos.z - guard.pos.z).normalized()
	for turn: float in [0.0, 0.7, -0.7, 1.5, -1.5, 2.3, -2.3, PI]:
		for leg in 3:
			if _course.successes > before:
				_check(not _me.wanted, "garde semé mais toujours recherché")
				return
			var goal := Vector2(guard.pos.x, guard.pos.z) + away.rotated(turn) * (45.0 + leg * 10.0)
			if not _sim.ground.is_free(goal.x, goal.y) or _sim.data.height_at(goal.x, goal.y) < 0.3:
				continue
			_walk(Vector3(goal.x, 0.0, goal.y), 1.0, true, false, 8.0)
	for k in 100:
		_stay(Vector3.FORWARD)


# --- Le reste ----------------------------------------------------------------

func _test_setup(data: RefCounted) -> void:
	_start(data)
	var alive := _sim.fighters.filter(func(f: Fighter) -> bool: return f.alive)
	_check(alive.size() == 1 and alive[0] == _me, "%d combattants au départ" % alive.size())
	_check(_sim.data.villages[_sim.arena.village].tier == 1, "le lieu n'est pas un village côtier")
	_check(_sim.arena.radius == 14.0, "terrain de repli : %.0f m" % _sim.arena.radius)
	_wait(1300.0)
	_check(_sim.winner_id == 0 and _sim.gate_time < 0.0 and _me.hp == Rules.MAX_HP,
			"après 20 minutes : fin, portes ou brume")
	_check(_sim.sky.night == 0.0 and _sim.sky.rain == 0.0, "nuit ou pluie à l'entraînement")
	_check(_course.index == 0 and _course.successes == 0, "une leçon réussie sans rien faire")


func _test_navigation(data: RefCounted) -> void:
	_start(data)
	_server.previous()
	_check(_course.index == 0, "précédent à la première leçon")
	for number in Lessons.LESSONS.size():
		_check(_course.index == number, "passer : leçon %d" % _course.index)
		_server.skip()
		_tick()
	_check(_course.finished, "passer la dernière leçon ne termine pas")
	_server.skip()
	_server.previous()
	_check(not _course.finished and _course.index == Lessons.LESSONS.size() - 1, "revenir depuis la fin")
	_server.previous()
	_check(_course.index == Lessons.LESSONS.size() - 2, "précédent")
	while _course.index > 0:
		_server.previous()
		_tick()
	# Aller et venir ne laisse pas traîner de personnages ni d'objets.
	var centre: Vector2 = _sim.arena.centre
	var middle := Vector3(centre.x, 0, centre.y)
	_check(_sim.population.near(middle, Course.CLEAR - 25.0).is_empty()
			and _sim.loot_near(middle, Course.CLEAR - 25.0).is_empty()
			and not _sim.fighters[Course.DUMMY - 1].alive, "restes d'une leçon précédente")
	_me.pos = _course._ground(_sim, Vector2(0, 8))
	_server.restart()
	_tick()
	_check(_me.pos.distance_to(_course.station) < 0.5, "recommencer ne ramène pas au départ")


func _number(key: String) -> int:
	for k in Lessons.LESSONS.size():
		if Lessons.LESSONS[k].key == key:
			return k
	return 0


func _test_no_death(data: RefCounted) -> void:
	_start(data)
	_course.begin(_sim, _number("attack"))
	_me.pos = _course._ground(_sim, Vector2(2, -3))
	var deaths := 0
	for k in 3:
		_me.hp = 0.01
		_sim._hits.clear()
		_sim._damage.clear()
		var hit := {"to": _me, "by": Course.DUMMY, "damage": 1.0e9, "cause": "sword",
				"from": Vector2.RIGHT, "head": false}
		_sim._hits.append(hit)
		_sim._resolve({1: 0.01})
		_sim._hits.clear()
		_tick()
		deaths += int(not _me.alive)
		_check(_me.pos.distance_to(_course.station) < 1.0 and _me.hp == Rules.MAX_HP,
				"tombé : ni relevé au départ ni soigné (%.0f PV)" % _me.hp)
	_check(deaths == 0 and _sim.winner_id == 0 and _course.index == _number("attack"),
			"mort ou fin à l'entraînement")
	_check(_course.state(_sim).note != "", "aucun message après une chute")
	# Le mannequin non plus ne meurt pas.
	var dummy: Fighter = _sim.fighters[Course.DUMMY - 1]
	_sim._hits.append({"to": dummy, "by": 1, "damage": 1.0e9, "cause": "sword",
			"from": Vector2.RIGHT, "head": false})
	_sim._resolve({2: 100.0})
	_sim._hits.clear()
	_tick()
	_check(dummy.alive and dummy.hp == Rules.MAX_HP and _sim.winner_id == 0, "le mannequin meurt")


func _test_retry(data: RefCounted) -> void:
	_start(data)
	_course.begin(_sim, _number("horse"))
	var horse: Fighter = _course._actors.horse
	_sim.population.kill(horse, 0)
	_wait(0.1)
	_check(_course._actors.horse.alive and _course._actors.horse != horse, "cheval mort non remplacé")
	_course.begin(_sim, _number("steal"))
	var farmer: Fighter = _course._actors.villager
	farmer.heading += PI # il se retourne : le vol est vu
	_walk(_mark(), 1.6)
	_act("pickup", _course._loot)
	_wait(0.2)
	_check(_course.successes == 0 and not _me.wanted and _sim.loot.has(_course._loot)
			and _course.state(_sim).note.begins_with("Vu"), "vol vu : %s" % _course.state(_sim))


## Attend que la leçon se remette en place : son mot commence par « start ».
func _relaunched(start: String) -> bool:
	for k in 40:
		if _course.state(_sim).note.begins_with(start):
			return true
		_stay(Vector3.FORWARD)
	return false


## Un coup au marchand, sa fuite, ou un crime hors sujet : la leçon se relance avec un mot.
func _test_wanted_retry(data: RefCounted) -> void:
	_start(data)
	_course.begin(_sim, _number("trade"))
	var merchant: Fighter = _course._actors.merchant
	_walk(merchant.pos, 1.5)
	for k in 40:
		if _course._actors.merchant != merchant:
			break
		_stay(_aim_at(merchant.pos), k % 16 < 2)
	var again: Fighter = _course._actors.merchant
	_check(again != merchant and again.alive and not _me.wanted
			and _course.index == _number("trade") and _course.successes == 0
			and _course.state(_sim).note.contains("recherché"),
			"marchand frappé : %s" % _course.state(_sim))
	_wait(0.2)
	_walk(_mark(), 2.0)
	_wait(0.3)
	_act("trade", 0, again.id)
	_wait(0.3)
	_check(_course.successes == 1, "échange impossible après la relance")
	_course.begin(_sim, _number("trade"))
	merchant = _course._actors.merchant
	merchant.fear_until = _sim.time + 60.0
	_check(_relaunched("Le marchand a pris peur") and _course._actors.merchant != merchant,
			"marchand effrayé : %s" % _course.state(_sim))
	_course.begin(_sim, _number("move"))
	_me.wanted = true
	_check(_relaunched("Vous voilà recherché") and not _me.wanted, "recherché hors sujet")


## Nourriture, bandages ou arc jetés : la leçon se relance et les redonne.
func _test_lost_items(data: RefCounted) -> void:
	_start(data)
	var slots := Rules.CONSUMABLES.keys()
	for line: Array in [["trade", [2 + slots.find("food"), 2 + slots.find("food")]],
			["heal", [2 + slots.find("bandage"), 2 + slots.find("bandage")]],
			["bow", [0]], ["swap", [1]]]:
		_course.begin(_sim, _number(line[0]))
		_wait(0.2)
		_check(_course.state(_sim).note == "", "%s : relancée sans raison" % line[0])
		for slot: int in line[1]:
			_act("drop", slot)
			_tick()
		_check(_relaunched("Il vous manquait") and _course.index == _number(line[0]),
				"%s : objet jeté, rien ne se passe : %s" % [line[0], _course.state(_sim)])
		for thing: Array in Lessons.LESSONS[_number(line[0])].needs:
			_check(Course._has(_me, thing), "%s : %s non rendu" % [line[0], thing])


## Tomber garde les buts atteints ; une fois tout fini, la chute ne relance rien.
func _test_fallen(data: RefCounted) -> void:
	_start(data)
	_course.begin(_sim, _number("guard"))
	_course._progress.assign([2.0, 0.0])
	_course.fallen(_sim)
	_check(_goal(0) == 2.0 and _goal(1) == 0.0, "parade : buts après une chute : %s" % [_course._progress])
	_course._progress.assign([1.0, 0.0])
	_course.fallen(_sim)
	_check(_goal(0) == 0.0, "un but inachevé est gardé")
	_course._progress.assign([2.0, 0.0])
	_server.restart()
	_check(_goal(0) == 0.0, "R garde des buts")
	_course.begin(_sim, Lessons.LESSONS.size() - 1)
	_server.skip()
	_tick()
	_me.hp = 0.01
	_sim._hits.clear()
	_sim._damage.clear()
	_sim._hits.append({"to": _me, "by": Course.DUMMY, "damage": 1.0e9, "cause": "sword",
			"from": Vector2.RIGHT, "head": false})
	_sim._resolve({1: 0.01})
	_sim._hits.clear()
	_tick()
	_check(_course.finished and _course.state(_sim).finished and _me.alive and _me.hp == Rules.MAX_HP,
			"tomber sur l'écran de fin relance une leçon")


## La consigne de la parade : appuyer 0,25 à 0,30 s après le début du coup pare (le
## serveur prend le geste au tic suivant).
func _test_parry_timing(data: RefCounted) -> void:
	_start(data)
	for delay: float in [0.25, 0.30]:
		_course.begin(_sim, _number("guard"))
		var dummy := _approach(2.0)
		var since := -1
		for k in 200:
			if dummy.swing != "":
				since += 1
			if _goal(1) >= 1.0:
				break
			_stay(_aim_at(dummy.pos), false, since >= roundi(delay / Rules.TICK))
		_check(_goal(1) == 1.0, "garde levée %.2f s après le coup : pas de parade" % delay)


## Une partie ordinaire reste ordinaire.
func _test_normal_matches(data: RefCounted) -> void:
	for mode: String in Rules.MODES:
		var server := MatchServer.new()
		server.start(data, 5, 1, mode)
		var sim: MatchSim = server.sim
		_check(sim.get_script() == MatchSim and server.bots.get_script() == MatchServer.BotDirector,
				mode + " : ce n'est pas la partie ordinaire")
		_check(sim.alive_count == Rules.FIGHTERS and sim.time == 0.0 and sim.mist.radius == 1000.0,
				mode + " : départ modifié")
		sim.tick = roundi(Rules.GATE_TIME / Rules.TICK)
		sim.step()
		_check(sim.gate_time >= 0.0 and sim.mist.damage > 0.0, mode + " : portes ou brume")
		for f in sim.fighters:
			f.alive = f.team == 0
		sim.alive_count = sim.members(0).size()
		sim.step()
		_check(sim.winner_id != 0, mode + " : la partie ne se termine plus")


# --- La vraie scène ----------------------------------------------------------

func _press(key: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = true
	Input.parse_input_event(event)


func _frames(count: int) -> void:
	for k in count:
		await process_frame


func _loaded(main: Node) -> void:
	await process_frame
	while main._thread != null or main.player == null:
		await process_frame
	await _frames(5)


func _saves() -> Dictionary:
	var out := {}
	for name: String in DirAccess.get_files_at("user://"):
		out[name] = FileAccess.get_modified_time("user://" + name)
	return out


## L'adversaire d'exercice est l'homme de paille, entier, et le reste quand il s'équipe ; le joueur garde son corps.
func _test_dummy(main: Node) -> void:
	var sim: MatchSim = main.server.sim
	var before: int = sim.course.index
	sim.course.begin(sim, sim.course.list.find_custom(func(l: Dictionary) -> bool: return l.key == "guard"))
	await _frames(20)
	var view: Node3D = main._match_view._fighters.get(Course.DUMMY)
	_check(view != null, "pas d'adversaire d'exercice à l'écran")
	if view != null:
		var model: String = Lessons.DUMMY_BODY.model
		_check(Body.has_piece(model + "_torse") and view._rig.torso.mesh == Body.piece(model + "_torse")
				and view._rig.head.mesh == Body.piece(model + "_tete"), "l'adversaire n'est pas l'homme de paille")
		_check(view._rig._skin.all(func(node: MeshInstance3D) -> bool: return node.mesh != null), "il manque une pièce à l'homme de paille")
		for k in 300: # le temps de la sortir
			if view.weapon == "axe":
				break
			await process_frame
		_check(view.weapon == "axe", "l'homme de paille n'a pas sa hache")
		view.set_look(Cosmetics.encode(Cosmetics.default_look()))
		_check(view._rig.torso.mesh == Body.piece(model + "_torse"), "l'homme de paille s'est habillé")
	sim.course.begin(sim, before)
	await _frames(10)


func _test_scene() -> void:
	var saves := _saves()
	var main: Node = load("res://src/main.tscn").instantiate()
	main.ask_mode = true
	root.add_child(main)
	await _frames(10)
	_press(KEY_3)
	await _loaded(main)
	_check(main.training and main.server is TrainingServer
			and main.server.course_key == Lessons.QUICK, "la touche 3 ne lance pas le tutoriel")
	await _frames(30)
	_check(main._training_panel._count.text == "Leçon 1 sur 6", "compteur du tutoriel")
	for k in 6:
		_press(KEY_N)
		await _frames(4)
	await create_timer(1.2).timeout
	_check(main._training_panel._end.visible, "pas de fin du tutoriel")
	_check(not main._recorded and main.records.is_empty(), "le tutoriel compte")
	_press(KEY_3) # continuer avec l'entraînement complet
	await _loaded(main)
	_check(main.server is TrainingServer and main.server.course_key == Lessons.FULL,
			"la fin du tutoriel ne mène pas à l'entraînement complet")
	_press(KEY_BACKSPACE)
	await _frames(10)
	_press(KEY_4)
	await _loaded(main)
	_check(main.training and main.server is TrainingServer
			and main.server.course_key == Lessons.FULL, "la touche 4 ne lance pas l'entraînement")
	if not (main.server is TrainingServer):
		return
	var hud: CanvasLayer = main._hud
	var panel: CanvasLayer = main._training_panel
	await _frames(30)
	_check(panel != null and panel._title.text == Lessons.LESSONS[0].title
			and panel._count.text == "Leçon 1 sur %d" % Lessons.LESSONS.size(), "panneau de leçon")
	_check(not hud._help.visible and not hud._info.visible and not hud._status.is_visible_in_tree(),
			"aide ou compteur de partie affichés à l'entraînement")
	_check(main.player.global_position.distance_to(main.server.sim.fighters[0].pos) < 1.0,
			"le joueur n'est pas sur le terrain")
	_press(KEY_N)
	await _frames(10)
	_check(main.server.sim.course.index == 1, "N ne passe pas la leçon")
	_press(KEY_P)
	await _frames(10)
	_check(main.server.sim.course.index == 0, "P ne revient pas")
	await _test_dummy(main)
	var island: int = main.data.seed_value
	_press(KEY_R)
	await _frames(5)
	_check(main._thread == null and main.data.seed_value == island, "R change d'île à l'entraînement")
	_press(KEY_BACKSPACE)
	await _frames(10)
	_check(main._menu != null and main.server == null and not main.training, "pas de retour au menu")
	_press(KEY_4)
	await _loaded(main)
	for k in Lessons.LESSONS.size():
		_press(KEY_N)
		await _frames(4)
	await create_timer(1.2).timeout
	panel = main._training_panel
	_check(main.server.sim.course.finished and panel._end.visible, "pas de message de fin")
	_check(not main._recorded and main.records.is_empty() and not main._next.pending()
			and main.crown_memory == "", "l'entraînement compte : records, couronne ou partie préparée")
	_check(main.challenges == main.Challenges.empty(), "l'entraînement fait avancer les défis")
	_press(KEY_2)
	await _loaded(main)
	_check(not main.training and main.match_mode == "duo" and main.server.sim.mode == "duo"
			and main.server.sim.get_script() == MatchSim and main._training_panel == null,
			"le bouton Duo de la fin ne lance pas une partie duo")
	_check(main._hud._help.visible and main._hud._info.visible, "l'aide reste masquée ensuite")
	# De la fin d'une partie, on revient à l'entraînement (touche 3).
	var sim: MatchSim = main.server.sim
	for f: Fighter in sim.fighters:
		f.alive = f.team == 0
	sim.alive_count = sim.members(0).size()
	while not main._hud._end.visible:
		await process_frame
	await create_timer(1.2).timeout
	_press(KEY_3)
	await _loaded(main)
	_check(main.training and main.server is TrainingServer and main._training_panel != null
			and main.match_mode == "duo" and main.server.sim.course.index == 0,
			"pas de retour à l'entraînement depuis la fin d'une partie")
	_check(_saves() == saves, "quelque chose a été écrit dans user://")
	main.queue_free()
	await _frames(3)
