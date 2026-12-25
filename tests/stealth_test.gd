extends SceneTree
## Discrétion : s'accroupir, se cacher, voler sans être vu, soin refusé et rappel des touches.
## godot --headless --path . -s tests/stealth_test.gd -- --seed=1

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const LocalLink := preload("res://src/net/local_link.gd")
const BotDirector := preload("res://src/bots/bot_director.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Player := preload("res://src/player/player.gd")
const Hud := preload("res://src/ui/hud.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const START := 100.0 ## secondes : la trêve est finie, il fait jour

var _errors := ErrorCounter.new()
var _started := false
var _checks := 0
var _failures := 0
var _seed := 1
var _data: IslandData
var _server: MatchServer
var _open := Vector2.INF ## grand terrain dégagé, sans cachette


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_seed = arg.substr(7).to_int()
	_data = IslandGenerator.generate(_seed)
	_test_posture()
	_test_messages()
	_test_cover()
	_test_bots()
	_test_creatures()
	_test_theft()
	_test_low_body()
	_test_heal_refused()
	_test_player()
	print("RÉSUMÉ : île %d, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_seed, _checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC île %d : %s" % [_seed, message])


# --- Scène d'essai -----------------------------------------------------------

## Deux combattants humains sur un terrain dégagé, sans créature.
func _arena() -> Fighter:
	_server = MatchServer.new()
	_server.start(_data, 1, 2)
	var sim := _server.sim
	for c in sim.population.list:
		c.alive = false
		c.span_ticks = 0
	sim.population._cells.clear()
	for f in sim.fighters:
		f.alive = f.id <= 2
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	if _open == Vector2.INF:
		_open = _find_open()
	_put(sim.fighters[0], _open)
	_put(sim.fighters[1], _open + Vector2(400, 0))
	return sim.fighters[0]


func _find_open() -> Vector2:
	var sim := _server.sim
	for i in range(0, IslandData.N * IslandData.N, 7):
		var p := _data.cell_pos(i)
		if _data.inland[i] < 0.1 or p.length() < 150.0:
			continue
		var ok := true
		for k in 8:
			for reach: float in [12.0, 28.0, 50.0]:
				var side := p + Vector2.from_angle(k * TAU / 8.0) * reach
				ok = ok and _server.nav.straight_clear(p, side) \
						and not sim.ground.in_cover(_at(side), true) \
						and sim.ground.line_clear(_at(p) + Vector3.UP, _at(side) + Vector3.UP)
		if ok and not sim.ground.in_cover(_at(p), true):
			return p
	_check(false, "aucun terrain dégagé")
	return Vector2.ZERO


func _at(p: Vector2) -> Vector3:
	return Vector3(p.x, _server.sim.ground.ground_y(p.x, p.y), p.y)


func _put(f: Fighter, p: Vector2) -> void:
	f.pos = _at(p)


func _spawn(kind: String, offset: Vector2) -> Creature:
	var pop := _server.sim.population
	var c := pop._add(_server.sim, kind, _open + offset, 500, 0 if Catalog.is_resident(kind) else -1)
	c.heading = atan2(offset.x, offset.y) # tournée vers le milieu
	c.span_ticks = 1
	c.rest_until = 1e9
	return c


func _run_for(seconds: float) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	for k in roundi(seconds / Rules.TICK):
		_server.tick()
		events.append_array(_server.sim.events)
	return events


# --- Essais ------------------------------------------------------------------

func _test_posture() -> void:
	_check(Rules.move_speed(false, false, false, false, false, false, false, true) == Rules.CROUCH_SPEED,
			"accroupi : marche lente")
	_check(Rules.CROUCH_SPEED <= Rules.HIDE_SPEED, "accroupi, on doit pouvoir avancer caché")
	var f := _arena()
	f.intent.crouch = true
	_server.sim.step()
	_check(f.crouched and f.height() < f.tall, "le serveur accroupit")
	for case: Array in [["attack", true], ["block", true], ["roll", true]]:
		f = _arena()
		f.intent.crouch = true
		f.intent.set(case[0], case[1])
		_server.sim.step()
		_check(not f.crouched, "accroupi malgré « %s »" % case[0])
	f = _arena()
	f.intent.crouch = true
	f.intent.run = true
	f.intent.move_dir = Vector3.RIGHT
	_server.sim.step()
	_check(not f.crouched, "accroupi en courant")

	# Un bot accroupi avance lentement ; un humain ne peut pas prétendre plus.
	f = _arena()
	var bot := _server.sim.fighters[1]
	bot.human = false
	_put(bot, _open + Vector2(0, 5))
	bot.intent.crouch = true
	bot.intent.move_dir = Vector3.RIGHT
	bot.intent.aim = Vector3.RIGHT
	var from := bot.pos.x
	for k in 40:
		_server.sim.step()
	_check(bot.pos.x - from <= Rules.CROUCH_SPEED * 2.0 + 0.05, "bot accroupi : %.1f m en 2 s" % (bot.pos.x - from))
	f.intent.crouch = true
	f.intent.aim = Vector3.RIGHT
	var refused := 0
	for k in 40:
		f.intent.has_claim = true
		f.intent.claim = _at(Vector2(f.pos.x + Rules.WALK_SPEED * Rules.TICK, f.pos.z))
		_server.sim.step()
		refused += int(f.id in _server.sim.refused)
	_check(refused > 0, "un humain accroupi marche à pleine vitesse")


func _test_messages() -> void:
	var f := _arena()
	var other := _server.sim.fighters[1]
	_put(other, _open + Vector2(5, 0))
	var a := MatchClient.new()
	a.setup(LocalLink.new(_server, 1), _data)
	var b := MatchClient.new()
	b.setup(LocalLink.new(_server, 2), _data)
	a.send_move(Vector3.ZERO, false, Vector3.RIGHT, false, f.pos, false, true)
	a.update(0.05)
	for k in 4:
		_server.tick()
	a.update(0.05)
	b.update(0.05)
	_check(a.me.crouched and b.fighters.has(1) and b.fighters[1].crouch, "posture transmise")
	_server.receive(1, {"k": "move", "dir": Vector3.ZERO, "aim": Vector3.RIGHT, "pos": f.pos,
			"run": false, "attack": false, "crouch": 0})
	_check(f.intent.crouch, "message mal typé accepté")


func _test_cover() -> void:
	var f := _arena()
	var sim := _server.sim
	_check(_data.grass.size() > 500, "%d touffes d'herbe" % _data.grass.size())
	var spot := Vector3.INF
	for patch in _data.grass:
		var p: Vector3 = patch.pos
		if sim.ground.is_free(p.x, p.z) and not sim.ground.in_bush(p) \
				and absf(sim.ground.ground_y(p.x, p.z) - p.y) < 0.1:
			spot = p
			break
	_check(spot != Vector3.INF, "aucune herbe praticable")
	f.pos = spot
	f.speed = 0.0
	_check(not sim.is_hidden(f), "debout, l'herbe cache")
	f.crouched = true
	_check(sim.is_hidden(f), "accroupi dans l'herbe, pas caché")
	f.last_hurt_time = sim.time - 1.0
	_check(not sim.is_hidden(f), "caché juste après un coup")
	f.last_hurt_time = -1000.0
	_put(f, _open)
	_check(not sim.is_hidden(f), "caché en terrain nu")
	_crops(f)


## Un champ cache un homme debout, et bouche la vue de part en part à hauteur d'homme.
func _crops(f: Fighter) -> void:
	var sim := _server.sim
	var ground := sim.ground
	var fields := _data.buildings.filter(func(b: Dictionary) -> bool: return b.kind == "field")
	_check(not fields.is_empty() and not _data.crops.is_empty(), "aucun champ cultivé")
	var hidden := 0
	var masked := 0
	for b: Dictionary in fields:
		var along: Vector2 = Vector2.RIGHT.rotated(-b.rot) * (b.size.x * 0.5 + 3.0)
		var middle := Vector2(b.pos.x, b.pos.z)
		f.pos = _at(middle)
		f.crouched = false
		f.speed = 0.0
		hidden += int(sim.is_hidden(f))
		# Un trait à plat, à hauteur d'yeux au milieu du champ : le relief n'y change rien.
		var eye := _at(middle) + Vector3.UP * Rules.SHOT_HEIGHT
		var way := Vector3(along.x, 0, along.y)
		masked += int(ground.crops_between(eye - way, eye + way))
		_check(not ground.crops_between(eye - way + Vector3.UP * 4.0, eye + way + Vector3.UP * 4.0),
				"un champ bouche la vue d'en haut")
		var out := way.normalized()
		_check(not ground.crops_between(eye - way, eye - way - out * 1.5), "un champ bouche la vue hors de lui")
	_check(hidden == fields.size(), "debout dans un champ : caché %d fois sur %d" % [hidden, fields.size()])
	_check(masked == fields.size(), "vue bouchée par %d champs sur %d" % [masked, fields.size()])


## Un bot voit moins loin quelqu'un d'accroupi à découvert.
func _test_bots() -> void:
	var prey := _arena()
	var sim := _server.sim
	var bot := sim.fighters[1]
	bot.human = false
	bot.weapons[0] = "sword"
	sim.gate_time = sim.time # portée pleine
	var reach := BotDirector.BotBrain.SIGHT
	_check(reach * Rules.CROUCH_SIGHT < 48.0 and reach > 48.0, "distance d'essai à revoir")
	var spotted := func(gap: float, crouched: bool) -> bool:
		prey.crouched = crouched
		prey.speed = 0.0
		sim.sky = {"night": 0.0, "rain": 0.0, "fog": 0.0}
		_put(bot, _open + Vector2(gap, 0))
		var director := BotDirector.new()
		director.setup(sim, _server.nav)
		var brain := BotDirector.BotBrain.new()
		brain.setup(sim, bot, director)
		brain._look(sim, Vector2(bot.pos.x, bot.pos.z))
		return brain._enemy == prey
	_check(spotted.call(48.0, false), "debout à 48 m : pas vu")
	_check(not spotted.call(48.0, true), "accroupi à 48 m : vu")
	_check(spotted.call(12.0, true), "accroupi à 12 m à découvert : pas vu")


## Une bête craintive se laisse approcher de plus près.
func _test_creatures() -> void:
	for crouched: bool in [false, true]:
		var f := _arena()
		f.intent.crouch = crouched
		_run_for(Rules.TICK) # il est déjà accroupi quand la bête regarde
		var reach: float = Catalog.KINDS.deer.notice * Catalog.SNEAK_NOTICE
		var deer := _spawn("deer", Vector2(reach - 1.0, 0))
		var from := deer.pos
		_run_for(1.5)
		_check((deer.pos.distance_to(from) < 0.5) == crouched,
				"cerf, joueur accroupi = %s : %.1f m" % [crouched, deer.pos.distance_to(from)])


func _test_theft() -> void:
	var sight := Catalog.WITNESS_SIGHT * Rules.CROUCH_WITNESS
	# [distance du témoin, accroupi, témoin de dos, crime attendu]
	for case: Array in [[sight + 3.0, false, false, true], [sight + 3.0, true, false, false],
			[sight - 2.0, true, false, true], [2.3, false, true, true], [2.3, true, true, false]]:
		var f := _arena()
		var witness := _spawn("farmer", Vector2(case[0], 0))
		if case[2]:
			witness.heading += PI
		f.intent.crouch = case[1]
		f.intent.pickup = _server.sim.add_loot("bandage", "", 1, f.pos, 0)
		_run_for(0.1)
		_check(f.bandages == 1, "objet non ramassé")
		_check(f.wanted == case[3], "vol %s : recherché = %s" % [case, f.wanted])


## Accroupi, le corps et la tête sont plus bas.
func _test_low_body() -> void:
	var drop := Rules.CROUCH_DROP
	_check(Rules.is_head(1.7 - drop, drop) and not Rules.is_head(1.7, drop), "tête accroupie")
	# [hauteur du trait, accroupi, touché]
	for case: Array in [[2.05, false, true], [2.05, true, false], [1.15, true, true]]:
		var a := _arena()
		var b := _server.sim.fighters[1]
		_put(b, _open + Vector2(8, 0))
		b.intent.crouch = case[1]
		_server.sim.step()
		var from := Vector3(a.pos.x, b.pos.y + case[0], a.pos.z)
		var speed := 60.0
		var flat := Vector3(b.pos.x - a.pos.x, 0, b.pos.z - a.pos.z)
		var time := flat.length() / speed
		var dir := (flat.normalized() * speed + Vector3.UP * Rules.ARROW_GRAVITY * time * 0.5).normalized()
		_server.sim._arrows.append({"id": 99, "by": a.id, "weapon": "crossbow", "from": from,
				"dir": dir, "speed": speed, "damage": 10.0, "range": 40.0, "t": 0.0, "done": 0.0})
		var events := _run_for(0.5)
		var hurt := events.filter(func(e: Dictionary) -> bool: return e.t == "hurt" and e.id == b.id)
		_check((not hurt.is_empty()) == case[2], "trait à %.2f m, accroupi = %s" % [case[0], case[1]])
		if case[1] and not hurt.is_empty():
			_check(hurt[0].get("head", false), "la tête accroupie n'est pas reconnue")


func _test_heal_refused() -> void:
	# [PV, bandages, raison attendue]
	for case: Array in [[Rules.MAX_HP, 1, "full"], [50.0, 0, "empty"]]:
		var f := _arena()
		var a := MatchClient.new()
		a.setup(LocalLink.new(_server, 1), _data)
		var told: Array[String] = []
		a.heal_refused.connect(func(why: String) -> void: told.append(why))
		f.hp = case[0]
		f.bandages = case[1]
		a.send_action("heal", 0)
		_server.tick()
		a.update(0.05)
		_check(told.size() == 1 and told[0] == case[2], "soin refusé : %s au lieu de %s" % [told, case[2]])
		_check(Hud.HEAL_REFUSALS.has(case[2]), "pas de message pour %s" % case[2])
	var help := Hud.match_help()
	for kind: String in Rules.CONSUMABLES:
		_check(help.contains(String(Rules.CONSUMABLES[kind].name).to_lower()), "aide sans %s" % kind)
	_check(help.contains("s'accroupir"), "aide sans la touche C")


func _test_player() -> void:
	var press := InputEventKey.new()
	press.physical_keycode = KEY_C
	press.pressed = true
	for promenade: bool in [false, true]:
		var player := Player.new()
		player.allow_fly = promenade
		root.add_child(player)
		player.set_physics_process(false)
		player._unhandled_input(press)
		player._update_crouch(0.2)
		_check(player.crouching != promenade, "touche C, promenade = %s" % promenade)
		if not promenade:
			_check(player._ground_speed() == Rules.CROUCH_SPEED, "vitesse du joueur accroupi")
			_check(player.crouch_blend == 1.0, "pose accroupie")
			player.set_intent(Vector3.FORWARD, false, true)
			player._update_crouch(0.2)
			_check(not player.wants_crouch and not player.crouching, "courir ne relève pas")
		player.free()
