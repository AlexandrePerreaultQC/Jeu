extends "res://tests/creatures_test.gd"
## Défis : données, règles, sauvegarde, compteurs du serveur, et la liste dans la vraie
## scène. Rien n'est écrit dans le fichier du joueur.
## godot --headless --path . -s tests/challenges_test.gd -- --seed=1

const Stats := preload("res://src/game/stats.gd")
const Challenges := preload("res://src/game/challenges.gd")
const ChallengePanel := preload("res://src/ui/challenge_panel.gd")
const EndStats := preload("res://src/ui/end_stats.gd")
const Hud := preload("res://src/ui/hud.gd")

const TEST_PATH := "user://challenges_test.json" ## jamais le fichier du joueur
const RESULT_KEYS := ["rank", "won", "crown_won", "games", "top_ten"]

var _main: Node
var _running := false


func _process(_delta: float) -> bool:
	if _started and not _running:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	if not _started:
		_started = true
		_running = true
		_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	_data = IslandGenerator.generate(_seed)
	_test_data()
	_test_rules()
	_test_bosses()
	_test_file()
	_test_counters()
	_test_message()
	_test_boss_event()
	var errors := _errors.count
	await _test_scene()
	_check(_errors.count == errors, "erreur de script dans la scène")
	print("RÉSUMÉ : défis, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	_running = false
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _test_data() -> void:
	_check(Challenges.LIST.size() >= 15, "seulement %d défis" % Challenges.LIST.size())
	for key: String in Challenges.LIST:
		var c: Dictionary = Challenges.LIST[key]
		_check(c.has("title") and c.has("text") and c.goal > 0, "%s : incomplet" % key)
		if c.has("boss") or c.has("all_bosses"):
			_check(not Challenges.description(key).contains("{"), "%s : texte non rempli" % key)
			continue
		var of: String = c.of
		# Ce que le joueur reçoit : l'issue, une statistique affichée ou un compteur envoyé.
		_check(of in RESULT_KEYS or (Stats.STATS.has(of)
				and (Stats.STATS[of].has("label") or Stats.STATS[of].get("feat", false))),
				"%s : « %s » n'arrive jamais au joueur" % [key, of])
		_check(not c.has("mode") or Rules.MODES.has(c.mode), "%s : mode inconnu" % key)
		_check(not Challenges.description(key).contains("{"), "%s : texte non rempli" % key)
	for key: String in Stats.STATS:
		var place: String = Stats.STATS[key].get("place", "")
		_check(place == "" or _data.places.any(func(p: Dictionary) -> bool: return p.kind == place),
				"%s : lieu « %s » absent de l'île" % [key, place])


func _game(values := {}) -> Dictionary:
	var game := Challenges.result({"survived": 100.0, "kills": 0.0}, {}, 30, false, false)
	game.merge(values, true)
	return game


func _test_rules() -> void:
	var few := Challenges.result({}, {}, 7, false, false, 7)
	_check(few.top_ten == 0 and Challenges.result({}, {}, 10, false, false, 50).top_ten == 1,
			"les 10 premiers avec peu d'équipes")
	var none := Challenges.update(Challenges.empty(), "solo", _game())
	_check(none.done.is_empty(), "défi accompli sans rien faire : %s" % [none.done])
	# En une partie : on garde la meilleure, sans additionner.
	var a := Challenges.update(none.state, "solo", _game({"melee_kills": 2.0}))
	var b := Challenges.update(a.state, "solo", _game({"melee_kills": 2.0}))
	_check(not "hand_to_hand" in b.done and b.state.progress.hand_to_hand == 2.0,
			"deux parties additionnées pour un défi d'une partie")
	var c := Challenges.update(b.state, "solo", _game({"melee_kills": 3.0}))
	_check("hand_to_hand" in c.done and Challenges.is_done(c.state, "hand_to_hand"), "mêlée non validée")
	var again := Challenges.update(c.state, "solo", _game({"melee_kills": 5.0}))
	_check(not "hand_to_hand" in again.done, "défi annoncé deux fois")
	# Totaux : ils s'additionnent d'une partie à l'autre.
	_check(c.state.progress.seasoned_blade == 7.0, "total : %s" % c.state.progress.seasoned_blade)
	_check(Challenges.progress_text(c.state, "seasoned_blade") == "7 / 25", "texte du total")
	_check(Challenges.progress_text(c.state, "hand_to_hand") == "Accompli", "texte accompli")
	# Rang : il faut descendre, et un rang inconnu ne compte pas.
	var rank := Challenges.update(Challenges.empty(), "solo", _game({"rank": 0}))
	_check(not rank.state.progress.has("final_ten"), "rang inconnu compté")
	rank = Challenges.update(rank.state, "solo", _game({"rank": 14}))
	rank = Challenges.update(rank.state, "solo", _game({"rank": 40}))
	_check(rank.state.progress.final_ten == 14.0 and rank.done.is_empty(), "meilleur rang")
	rank = Challenges.update(rank.state, "solo", _game({"rank": 10}))
	_check("final_ten" in rank.done and not "brothers" in rank.done, "dix premiers : %s" % [rank.done])
	_check("brothers" in Challenges.update(rank.state, "duo", _game({"rank": 3})).done, "duo")
	_check(not "brothers" in Challenges.update(rank.state, "solo", _game({"rank": 1})).done,
			"défi de duo accompli en solo")
	var lost := Challenges.result({}, {}, 2, false, true)
	_check(lost.crown_won == 0 and Challenges.result({}, {}, 1, true, true).crown_won == 1, "couronne")
	var given := {"progress": {}, "done": {}}
	Challenges.update(given, "solo", _game({"melee_kills": 9.0}))
	_check(given.progress.is_empty() and given.done.is_empty(), "l'état donné est modifié")
	_check(EndStats.challenge_line([]) == "" and EndStats.challenge_line(["wall"])
			== "Défi accompli : Rien ne passe" and EndStats.challenge_line(["wall", "victory",
			"reign"]).ends_with("et 1 autre"), "annonce")


## Chaque boss a son succès, et celui qui les réunit les compte tous.
func _test_bosses() -> void:
	var listed: Array = []
	var all := 0
	for c: Dictionary in Challenges.LIST.values():
		if c.has("boss"):
			listed.append(c.boss)
		if c.has("all_bosses"):
			all = c.goal
	var kinds: Array = Catalog.KINDS.keys().filter(
			func(k: String) -> bool: return Catalog.KINDS[k].get("boss", false))
	listed.sort()
	kinds.sort()
	_check(listed == kinds, "boss sans succès, ou l'inverse : %s / %s" % [listed, kinds])
	_check(all == kinds.size(), "tous les boss : but %d pour %d boss" % [all, kinds.size()])
	var state := Challenges.empty()
	var first := Challenges.beat_boss(state, "troll")
	_check(first.done == ["boss_troll"] and state == Challenges.empty(), "troll : %s" % [first.done])
	_check(Challenges.beat_boss(first.state, "troll").done.is_empty(), "annoncé deux fois")
	_check(Challenges.progress_text(first.state, "all_bosses") == "1 / %d" % all, "avancement")
	state = first.state
	var news: Array = []
	for kind: String in kinds:
		var up := Challenges.beat_boss(state, kind)
		state = up.state
		news.append_array(up.done)
	_check(news.count("all_bosses") == 1 and Challenges.is_done(state, "all_bosses"), "tous les boss")
	Challenges.save_state(state, TEST_PATH)
	_check(Challenges.load_state(TEST_PATH) == state, "relu avec les boss")
	DirAccess.remove_absolute(TEST_PATH)


## Le dernier coup sur un boss vaut pour toute l'équipe, et rien pour un animal.
func _test_boss_event() -> void:
	var f := _arena()
	var sim := _server.sim
	sim.events.clear()
	sim.population.kill(_spawn("fox", Vector2(0, -3)), f.id)
	sim.population.kill(_spawn("troll", Vector2(0, -6)), f.id)
	var got := sim.events.filter(func(e: Dictionary) -> bool: return e.t == "boss_beaten")
	_check(got.map(func(e: Dictionary) -> int: return e.id) == sim.team_ids(f)
			and got.all(func(e: Dictionary) -> bool: return e.kind == "troll"), "boss abattu : %s" % [got])
	sim.events.clear()
	sim.population.kill(_spawn("lord", Vector2(0, -9)), 0)
	_check(not sim.events.any(func(e: Dictionary) -> bool: return e.t == "boss_beaten"), "boss tombé seul")


func _write(text: String) -> void:
	var file := FileAccess.open(TEST_PATH, FileAccess.WRITE)
	file.store_string(text)


func _test_file() -> void:
	DirAccess.remove_absolute(TEST_PATH)
	_check(Challenges.load_state(TEST_PATH) == Challenges.empty(), "fichier absent")
	var kept := {"progress": {"long_ride": 812.0, "final_ten": 14.0}, "done": {"victory": true}}
	Challenges.save_state(kept, TEST_PATH)
	_check(Challenges.load_state(TEST_PATH) == kept, "relu : %s" % Challenges.load_state(TEST_PATH))
	Challenges.save_state(kept, TEST_PATH) # par-dessus un fichier existant
	_check(Challenges.load_state(TEST_PATH) == kept
			and not FileAccess.file_exists(TEST_PATH + ".tmp"), "réécriture")
	for bad: String in ["", "{", "[1,2]", "n'importe quoi", "é", "x".repeat(40000),
			"{\"progress\":[],\"done\":{}}", "{\"progress\":{\"long_ride\":\"beaucoup\"}}",
			"{\"progress\":{\"long_ride\":-4},\"done\":[3,null,\"inconnu\"]}"]:
		_write(bad)
		_check(Challenges.load_state(TEST_PATH) == Challenges.empty(), "abîmé : %s" % bad.left(40))
	# Un rang 0 n'existe pas : gardé, il accomplirait le défi.
	_write("{\"progress\":{\"final_ten\":0,\"long_ride\":0}}")
	_check(Challenges.load_state(TEST_PATH).progress == {"long_ride": 0.0}, "rang 0 gardé")
	# D'une autre version : sans numéro, défi disparu, champ en plus.
	_write("{\"progress\":{\"long_ride\":50,\"ancien\":3},\"done\":[\"victory\",\"ancien\"],\"autre\":1}")
	_check(Challenges.load_state(TEST_PATH) == {"progress": {"long_ride": 50.0},
			"done": {"victory": true}}, "ancienne version : %s" % Challenges.load_state(TEST_PATH))
	DirAccess.remove_absolute(TEST_PATH)


func _feat(f: Fighter, key: String) -> float:
	return Stats.feats(f)[key]


func _test_counters() -> void:
	var f := _arena()
	var sim := _server.sim
	# Mêlée : une élimination à l'épée compte, à l'arc ou à la brume non.
	sim.events.assign([{"t": "died", "id": 2, "by": f.id, "cause": "sword"},
			{"t": "died", "id": 3, "by": f.id, "cause": "bow"},
			{"t": "died", "id": 4, "by": 0, "cause": "mist"},
			{"t": "died", "id": 5, "by": f.id, "cause": "fists"},
			{"t": "crown", "id": f.id, "from": 2}, {"t": "crown", "id": 0, "from": 3}])
	Stats.read(sim)
	_check(_feat(f, "melee_kills") == 2.0, "mêlée : %.0f" % _feat(f, "melee_kills"))
	_check(_feat(f, "crowns_taken") == 1.0, "couronne prise")
	# Départs : l'arc pour l'arc, les bêtes sans les habitants ni les boss.
	_check(_feat(f, "bow_kills") == 1.0, "arc : %.0f" % _feat(f, "bow_kills"))
	sim.events.assign([{"t": "slain", "by": f.id, "kind": "boar"},
			{"t": "slain", "by": f.id, "kind": "farmer"}, {"t": "slain", "by": f.id, "kind": "troll"}])
	Stats.read(sim)
	_check(_feat(f, "beasts") == 1.0, "bêtes : %.0f" % _feat(f, "beasts"))
	# Coffres : chalet, scierie, et ni l'un ni l'autre dans un village.
	var seen := {}
	for chest: Dictionary in sim.chests.list:
		var kind := Stats._chest_place(sim, chest.id)
		if seen.has(kind):
			continue
		seen[kind] = true
		sim.events.assign([{"t": "opened", "id": f.id, "chest": chest.id}])
		Stats.read(sim)
	_check(seen.has("cabin") and seen.has("sawmill") and seen.has(""), "sortes de coffres : %s" % [seen.keys()])
	_check(_feat(f, "cabin_chests") == 1.0 and _feat(f, "sawmill_chests") == 1.0, "coffres de lieux")
	# Vol : sans témoin il compte comme discret.
	_put(f, Vector2.ZERO)
	sim.population.theft(f)
	_check(_feat(f, "unseen_thefts") == 1.0 and not f.wanted, "vol sans témoin")
	var witness := _spawn("farmer", Vector2(0, -3))
	witness.heading = atan2(witness.pos.x - f.pos.x, witness.pos.z - f.pos.z)
	_check(sim.population.theft_seen(f), "le témoin ne voit rien")
	sim.population.theft(f)
	_check(_feat(f, "unseen_thefts") == 1.0, "vol vu compté comme discret")


## Les compteurs partent avec les statistiques, à part.
func _test_message() -> void:
	var f := _arena()
	var client := MatchClient.new()
	for msg: Dictionary in _server.take_messages(1):
		client._read(msg)
	var sim := _server.sim
	sim.fighters[2].alive = true
	_put(sim.fighters[2], Vector2(-400, 0))
	sim.alive_count = 3
	_put(f, Vector2.ZERO)
	Stats.add(f, "melee_kills", 4.0)
	_check(client.feats.is_empty(), "compteurs reçus avant la mort")
	f.hp = 1.0
	sim._arrows.append({"id": 9999, "by": 2, "weapon": "crossbow", "from": f.pos + Vector3(2, 1.2, 0),
			"dir": Vector3.LEFT, "speed": 60.0, "damage": 90.0, "range": 90.0, "t": 0.0, "done": 0.0})
	_server.tick()
	for msg: Dictionary in _server.take_messages(1):
		client._read(bytes_to_var(var_to_bytes(msg)))
	_check(not client.me.alive and client.feats.get("melee_kills") == 4.0,
			"compteurs reçus à la mort : %s" % [client.feats])


func _press(key: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = true
	Input.parse_input_event(event)


func _frames(count: int) -> void:
	for k in count:
		await process_frame


func _loaded() -> void:
	while _main._thread != null or _main.player == null:
		await process_frame
	await _frames(5)


## Écran de départ, puis une partie perdue : la liste, l'annonce, et rien sur le disque.
func _test_scene() -> void:
	var before := _saved()
	_main = load("res://src/main.tscn").instantiate()
	_main.ask_mode = true
	root.add_child(_main)
	await _frames(3)
	var panel: ChallengePanel = _main._challenge_panel
	_check(_main.challenges == Challenges.empty(), "un test lit le fichier du joueur")
	_press(KEY_J)
	await _frames(2)
	_check(panel.visible, "J sans effet à l'écran de départ")
	_press(KEY_1) # la liste ouverte garde les touches
	await _frames(3)
	_check(_main._menu != null and _main._thread == null, "un mode choisi sous la liste")
	_press(KEY_J)
	await _frames(2)
	_check(not panel.visible, "J ne referme pas la liste")
	_press(KEY_1)
	await _loaded()
	_press(KEY_J)
	await _frames(2)
	_check(not panel.visible, "liste ouverte en pleine partie")

	var sim: RefCounted = _main.server.sim
	sim.tick = roundi(700.0 / Rules.TICK)
	sim.time = 700.0
	var me: Fighter = sim.fighters[0]
	me.hp = 1.0
	me.tally["parries"] = 6.0
	# Un carreau : la mort passe par un tic du serveur, qui envoie statistiques et compteurs.
	sim._arrows.append({"id": 9999, "by": 2, "weapon": "crossbow", "from": me.pos + Vector3(2, 1.2, 0),
			"dir": Vector3.LEFT, "speed": 60.0, "damage": 90.0, "range": 90.0, "t": 0.0, "done": 0.0})
	while not _main._hud.at_end():
		await process_frame
	await _frames(5)
	_check("endure" in _main._hud.new_challenges and "wall" in _main._hud.new_challenges,
			"défis de la partie : %s" % [_main._hud.new_challenges])
	_check(_main._hud._end_stats._feats.visible, "pas d'annonce à l'écran de fin")
	var total: int = _main.challenges.progress.get("seasoned_blade", -1)
	_main._record() # une partie ne compte qu'une fois
	_check(total == 0 and _main.challenges.progress.seasoned_blade == 0.0, "partie comptée deux fois")
	_press(KEY_J)
	await _frames(2)
	_check(panel.visible, "J sans effet à l'écran de fin")
	await create_timer(Hud.END_DELAY + 0.2).timeout
	for key: Key in [KEY_2, KEY_R, KEY_V]:
		_press(key)
	await _frames(10)
	_check(_main._thread == null and _main.match_mode == "solo"
			and _main.client.watch.is_empty(), "une touche passe sous la liste")
	_press(KEY_ESCAPE)
	await _frames(2)
	_check(not panel.visible, "Échap ne referme pas la liste")
	_check(_saved() == before, "un test écrit les fichiers du joueur")


func _saved() -> Array:
	return [Challenges.PATH, "user://records.json"].map(func(path: String) -> String:
		return FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else "-")
