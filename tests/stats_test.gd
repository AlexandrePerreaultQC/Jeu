extends "res://tests/creatures_test.gd"
## Statistiques d'une partie (comptage, envoi au joueur), records personnels et demandes
## du spectateur.
## godot --headless --path . -s tests/stats_test.gd -- --seed=1

const Stats := preload("res://src/game/stats.gd")
const Records := preload("res://src/game/records.gd")
const LandingRules := preload("res://src/game/landing_rules.gd")

const TEST_PATH := "user://records_test.json" ## jamais le fichier du joueur


func _tests() -> void:
	_test_data()
	_test_beach_chest()
	_test_combat()
	_test_actions()
	_test_messages_stats()
	_test_watch()
	_test_records()
	_test_record_file()


func _of(f: Fighter, key: String) -> float:
	return Stats.report(_server.sim, f)[key]


func _test_data() -> void:
	for key: String in Stats.STATS:
		var stat: Dictionary = Stats.STATS[key]
		_check(stat.has("label") == stat.has("format"), "%s : libellé sans format" % key)
		_check(not stat.has("event") or stat.has("who"), "%s : événement sans « who »" % key)
		for part: String in stat.get("of", []):
			_check(Stats.STATS.has(part), "%s : compteur %s inconnu" % [key, part])
	_check(Stats.text("survived", 125.9) == "2:05" and Stats.text("accuracy", -1.0) == "—"
			and Stats.text("accuracy", 0.5) == "50 %" and Stats.text("on_foot", 12.4) == "12 m",
			"formats")


## Un coffre de plage n'est dans aucune maison : aucun lieu isolé.
func _test_beach_chest() -> void:
	_arena()
	var sim := _server.sim
	sim.chests.add_beach(sim, sim.fighters[0].pos, LandingRules.CHEST_ITEMS[0])
	var id: int = sim.chests.list.size() - 1
	_check(sim.chests.list[id].home == -1 and Stats._chest_place(sim, id) == "",
			"coffre de plage compté dans un lieu")


func _test_combat() -> void:
	var f := _arena()
	var sim := _server.sim
	var other := sim.fighters[1]
	_put(f, Vector2.ZERO)
	_put(other, Vector2(8, 0))
	f.weapons = ["crossbow", ""]
	f.arrows = 5
	other.hp = 1000.0
	_check(_of(f, "accuracy") == -1.0, "précision sans tir")
	# Un carreau qui touche, puis un tiré en l'air.
	for aim: Vector3 in [Vector3.RIGHT, Vector3.UP]:
		f.cooldown = 0.0
		f.recover_left = 0.0
		f.intent.aim = aim
		f.intent.attack = true
		_server.tick()
		f.intent.attack = false
		_run_for(1.5)
	_check(is_equal_approx(_of(f, "accuracy"), 0.5), "précision : %.2f" % _of(f, "accuracy"))
	var lost := 1000.0 - other.hp
	_check(lost > 0.0 and is_equal_approx(_of(f, "damage_dealt"), lost)
			and is_equal_approx(_of(other, "damage_taken"), lost),
			"dégâts : %.1f infligés, %.1f reçus, %.1f perdus" % [_of(f, "damage_dealt"),
					_of(other, "damage_taken"), lost])
	# Coup mortel : on ne compte que la vie qui restait.
	other.hp = 3.0
	sim._damage.clear()
	sim._damage.append({"to": other, "by": f.id, "amount": 500.0, "cause": "sword"})
	sim.events.clear()
	sim._resolve({other.id: 3.0})
	_check(is_equal_approx(_of(f, "damage_dealt"), lost + 3.0), "dégâts au-delà de la vie comptés")
	_check(_of(f, "kills") == 1.0, "élimination non comptée")
	_check(is_equal_approx(_of(other, "survived"), sim.time), "survie du mort")
	# Événements : tête et parade. Le carreau de tout à l'heure a pu toucher la tête, selon le
	# terrain : on compte ce que ces événements ajoutent.
	var heads := _of(f, "headshots")
	sim.events.assign([{"t": "arrow_end", "by": f.id, "hit": true, "head": true},
			{"t": "arrow_end", "arrow": 9, "pos": Vector3.ZERO},
			{"t": "blocked", "id": f.id, "by": 2, "parry": true},
			{"t": "blocked", "id": f.id, "by": 2, "parry": false},
			{"t": "slain", "id": 1001, "by": f.id}])
	Stats.read(sim)
	_check(_of(f, "headshots") == heads + 1.0 and _of(f, "parries") == 1.0 and _of(f, "creatures") == 1.0,
			"tête %d, parades %d, créatures %d" % [_of(f, "headshots"), _of(f, "parries"),
					_of(f, "creatures")])


## La partie seule, sans les bots qui reprendraient la main sur l'intention.
func _steps(seconds: float) -> void:
	for k in roundi(seconds / Rules.TICK):
		_server.sim.step()


func _test_actions() -> void:
	var f := _arena()
	var sim := _server.sim
	_put(f, Vector2.ZERO)
	f.human = false
	f.awake = true
	f.intent.move_dir = Vector3.RIGHT
	_steps(1.0)
	f.intent.move_dir = Vector3.ZERO
	var walked := f.pos.distance_to(_at(_place))
	_check(walked > 2.0 and absf(_of(f, "on_foot") - walked) < 0.1 and _of(f, "on_horse") == 0.0,
			"distance à pied : %.1f pour %.1f m" % [_of(f, "on_foot"), walked])
	var horse := _spawn("pony", f.pos.distance_to(_at(_place)) * Vector2.RIGHT + Vector2(1, 0))
	f.intent.mount = true
	_steps(Rules.TICK)
	var from := f.pos
	f.intent.move_dir = Vector3.RIGHT
	_steps(1.0)
	f.intent.move_dir = Vector3.ZERO
	_check(f.mount == horse and absf(_of(f, "on_horse") - f.pos.distance_to(from)) < 0.3,
			"distance à cheval : %.1f m" % _of(f, "on_horse"))
	f.intent.mount = true
	_steps(Rules.TICK)
	# Ramasser, et voler.
	var id := sim.add_loot("bandage", "", 1, f.pos)
	sim.events.clear()
	sim.take(f, id)
	Stats.read(sim)
	_check(_of(f, "picked") == 1.0 and _of(f, "thefts") == 0.0, "ramassage")
	id = sim.add_loot("food", "", 1, f.pos, 0)
	sim.events.clear()
	sim.take(f, id)
	Stats.read(sim)
	_check(_of(f, "picked") == 2.0 and _of(f, "thefts") == 1.0, "vol")


func _test_messages_stats() -> void:
	var f := _arena()
	var client := MatchClient.new()
	for msg: Dictionary in _server.take_messages(1):
		client._read(msg)
	var sim := _server.sim
	# Trois combattants debout : la mort de l'un ne finit pas la partie.
	sim.fighters[2].alive = true
	_put(sim.fighters[2], Vector2(-400, 0))
	sim.alive_count = 3
	_put(f, Vector2.ZERO)
	_server.tick()
	for msg: Dictionary in _server.take_messages(1):
		client._read(msg)
	_check(client.stats.is_empty(), "statistiques avant la mort")
	f.hp = 1.0
	sim._arrows.append({"id": 9999, "by": 2, "weapon": "crossbow", "from": f.pos + Vector3(2, 1.2, 0),
			"dir": Vector3.LEFT, "speed": 60.0, "damage": 90.0, "range": 90.0, "t": 0.0, "done": 0.0})
	_server.tick()
	for msg: Dictionary in _server.take_messages(1):
		client._read(bytes_to_var(var_to_bytes(msg)))
	_check(not client.me.alive and client.stats.size() == Stats.shown().size(),
			"statistiques non reçues à la mort : %s" % [client.stats.keys()])
	_check(sim.events.all(func(e: Dictionary) -> bool: return not e.has("stats")),
			"statistiques laissées dans l'événement du serveur, lu par d'autres")


func _test_watch() -> void:
	var f := _arena()
	var sim := _server.sim
	for id in [3, 4]:
		sim.fighters[id - 1].alive = true
		_put(sim.fighters[id - 1], Vector2(-400, id * 20.0))
	for bad: Dictionary in [{"k": "watch", "v": 0}, {"k": "watch", "v": 1}]:
		_server.receive(1, bad)
	_check(_server._snapshot(f).watch.is_empty() and _server._viewpoint(f) == f.pos,
			"un vivant obtient une autre vue")
	f.alive = false
	f.killed_by = 3
	_check(_server._snapshot(f).watch.is_empty(), "suivi sans demande")
	for bad: Dictionary in [{"k": "watch"}, {"k": "watch", "v": "1"}, {"k": "watch", "v": 5},
			{"k": "watch", "v": 0.0}, {"k": "watch", "v": 1}]: # suivant avant d'avoir demandé
		_server.receive(1, bad)
	_check(_server._snapshot(f).watch.is_empty(), "demande mal formée acceptée")
	_server.receive(1, {"k": "watch", "v": 0})
	var snap: Dictionary = _server._snapshot(f)
	_check(snap.watch.id == 3 and _server._viewpoint(f) == sim.fighters[2].pos, "tueur non suivi")
	_check(snap.fighters.any(func(o: Dictionary) -> bool: return o.id == 3),
			"celui qu'on regarde manque à l'instantané")
	var far := sim.fighters[1]
	_check(not snap.fighters.any(func(o: Dictionary) -> bool: return o.id == far.id),
			"un combattant loin du suivi est envoyé")
	_server.tick()
	_check(sim.watched().has(sim.fighters[2]) and sim.fighters[2].awake,
			"le monde dort autour du combattant suivi")
	for step: Array in [[1, 4], [1, 2], [-1, 4]]:
		_server.receive(1, {"k": "watch", "v": step[0]})
		_check(_server._snapshot(f).watch.id == step[1], "pas %d : %d" % [step[0], _server._snapshot(f).watch.id])
	# Il tombe par la brume : le plus proche.
	sim.fighters[3].alive = false
	_check(_server._snapshot(f).watch.id == 3, "repli sur le plus proche : %d" % _server._snapshot(f).watch.id)


func _test_records() -> void:
	var first := Records.update({}, "solo", {"rank": 14, "kills": 2, "won": false})
	_check(first.news.is_empty() and first.records.games == 1 and first.records.rank_solo == 14
			and first.records.kills == 2 and first.records.wins == 0, "première partie : %s" % first)
	var worse := Records.update(first.records, "solo", {"rank": 30, "kills": 1, "won": false})
	_check(worse.news.is_empty() and worse.records.rank_solo == 14 and worse.records.games == 2,
			"moins bonne partie : %s" % worse)
	var best := Records.update(worse.records, "solo", {"rank": 1, "kills": 5, "won": true})
	_check(best.news.size() == 2 and best.records.rank_solo == 1 and best.records.kills == 5
			and best.records.wins == 1, "record : %s" % best)
	var duo := Records.update(best.records, "duo", {"rank": 9, "kills": 0, "won": false})
	_check(duo.news.is_empty() and duo.records.rank_duo == 9 and duo.records.rank_solo == 1,
			"rang par mode : %s" % duo)
	_check(Records.summary(duo.records, "duo").contains("meilleur rang : 9"), "résumé")
	_check(Records.summary({}, "solo") == "", "résumé vide")


func _write(text: String) -> void:
	var file := FileAccess.open(TEST_PATH, FileAccess.WRITE)
	file.store_string(text)


func _test_record_file() -> void:
	DirAccess.remove_absolute(TEST_PATH)
	_check(Records.load_records(TEST_PATH).is_empty(), "fichier absent")
	var kept := {"games": 3, "wins": 1, "rank_solo": 2, "kills": 4}
	Records.save_records(kept, TEST_PATH)
	_check(Records.load_records(TEST_PATH) == kept, "relu : %s" % Records.load_records(TEST_PATH))
	for bad: String in ["", "{", "[1,2]", "n'importe quoi", "{\"games\":\"trois\"}",
			"{\"games\":-1,\"autre\":5}", "é", "x".repeat(10000)]:
		_write(bad)
		_check(Records.load_records(TEST_PATH).is_empty(), "abîmé : %s" % bad.left(30))
	# Aucune élimination est un vrai record ; un rang 0 n'existe pas.
	_write("{\"kills\":0,\"rank_solo\":0}")
	_check(Records.load_records(TEST_PATH) == {"kills": 0}, "zéros : %s" % Records.load_records(TEST_PATH))
	DirAccess.remove_absolute(TEST_PATH)
