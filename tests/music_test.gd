extends "res://tests/creatures_test.gd"
## La taverne, le musicien, le luth et les airs.
## godot --headless --path . -s tests/music_test.gd -- --seed=1

const Creatures := preload("res://src/creatures/creature_catalog.gd")
const Styles := preload("res://src/world/island_styles.gd")
const Tunes := preload("res://src/audio/tunes.gd")
const MusicLibrary := preload("res://src/audio/music_library.gd")
const MusicSounds := preload("res://src/audio/music_sounds.gd")
const Recordings := preload("res://src/audio/music_catalog.gd")
const MusicDirector := preload("res://src/audio/music_director.gd")
const Synth := preload("res://src/audio/synth.gd")
const Trading := preload("res://src/game/trading.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const Director := preload("res://src/dialogue/director.gd")
const BotBrain := preload("res://src/bots/bot_brain.gd")


func _tests() -> void:
	_test_tunes()
	_test_recordings()
	_test_taverns()
	_test_stop_and_resume()
	_test_killed()
	_test_lute_is_no_weapon()
	_test_playing()
	_test_bots()
	_test_network()


# --- Les airs -----------------------------------------------------------------

func _test_tunes() -> void:
	var tavern := Tunes.of("tavern")
	var traveller := Tunes.of("traveller")
	_check(tavern.size() >= 4, "moins de 4 airs au musicien : %d" % tavern.size())
	_check(traveller.size() >= 2 and traveller.size() <= 3, "airs du joueur : %d" % traveller.size())
	_check(is_equal_approx(Tunes.frequency("A4"), 440.0) and is_equal_approx(Tunes.frequency("A3"), 220.0),
			"hauteur des notes")
	for k in Tunes.TUNES.size():
		var entry: Dictionary = Tunes.TUNES[k]
		_check(is_equal_approx(Tunes.beats(entry.melody), Tunes.beats(entry.bass)),
				"%s : les voix n'ont pas la même durée" % entry.name)
		var samples := MusicLibrary.render(k)
		var peak := 0.0
		var sum := 0.0
		for v in samples:
			peak = maxf(peak, absf(v))
			sum += v * v
		var rms := sqrt(sum / samples.size())
		_check(peak <= Synth.TOP + 0.001, "%s : crête %.3f" % [entry.name, peak])
		_check(rms > 0.08 and rms < 0.16, "%s : niveau efficace %.3f" % [entry.name, rms])
		# Au raccord, pas plus d'écart qu'entre deux échantillons ordinaires.
		var seam := absf(samples[0] - samples[-1])
		_check(seam < 0.05, "%s : saut au raccord de la boucle %.3f" % [entry.name, seam])
		_check(absf(samples.size() / float(MusicLibrary.RATE) - Tunes.seconds(k)) < 0.001,
				"%s : durée de boucle" % entry.name)
	# Fabrication à la demande, hors du démarrage.
	var library := MusicLibrary.new()
	_check(library.stream(0) == null, "l'air est prêt avant d'avoir été demandé")
	library.finish()
	var sound := library.stream(0)
	_check(sound != null and sound.loop_mode == AudioStreamWAV.LOOP_FORWARD
			and sound.loop_end == sound.data.size() / 2, "l'air ne boucle pas")


# --- Les morceaux enregistrés ------------------------------------------------

func _test_recordings() -> void:
	_check(Recordings.TUNE_FILES.size() == Tunes.TUNES.size(), "un air sans enregistrement")
	var files := Recordings.TUNE_FILES.duplicate()
	for mood: String in Recordings.MOODS:
		files.append_array(Recordings.MOODS[mood].tracks)
		_check(Recordings.MOODS[mood].fallback < Tunes.TUNES.size(), "%s : air de repli" % mood)
	for file: String in files:
		_check(Recordings.recording(file, true) != null, "morceau manquant : %s" % file)
	_check(Recordings.recording("absent", true) == null, "un fichier absent donne un son")
	var here := {"playing": true, "island": true, "alive": true}
	for line: Array in [[{}, "menu"], [{"island": true}, "day"], [here, "day"],
			[here.merged({"night": 1.0}), "night"], [here.merged({"final": true}), "final"],
			[here.merged({"final": true, "combat": true}), "combat"],
			[here.merged({"combat": true, "boss": true}), "boss"],
			[here.merged({"boss": true, "dragon": true}), "dragon"],
			[here.merged({"alive": false}, true), "defeat"],
			[here.merged({"over": true}), "defeat"],
			[here.merged({"over": true, "won": true}), "victory"]]:
		_check(Recordings.mood(line[0]) == line[1], "situation %s : %s" % [line[0], Recordings.mood(line[0])])
	for kind: String in Creatures.KINDS:
		if Creatures.KINDS[kind].get("boss", false):
			_check(Recordings.BOSS_TRACKS.has(kind), "boss sans musique propre : %s" % kind)
	for kind: String in Recordings.BOSS_TRACKS:
		_check(Creatures.KINDS.has(kind), "musique d'un boss inconnu : %s" % kind)
		_check(Recordings.recording(Recordings.BOSS_TRACKS[kind], true) != null,
				"musique de boss manquante : %s" % kind)
		_check(Recordings.tracks("boss", kind) == [Recordings.BOSS_TRACKS[kind]], "musique de %s" % kind)
		_check(Recordings.tracks("combat", kind) == Recordings.MOODS.combat.tracks, "hors combat de boss")
	_check(Recordings.tracks("boss", "nouveau") == ["boss"], "un boss sans entrée perd la musique générique")
	var library := MusicLibrary.new()
	var director := MusicDirector.new()
	root.add_child(director)
	director.setup(library)
	director._process(0.1)
	_check(director.mood == "menu" and director.current().playing, "pas de musique au menu")
	# La musique d'un boss ne part que pour un boss proche qui a une cible.
	var seen := MatchClient.new()
	director._client = seen
	seen.creatures = {1: {"kind": "troll", "pos": Vector3(10, 0, 0)}}
	_check(director._engaged(Vector3.ZERO).is_empty(), "un boss tranquille s'entend")
	seen.creatures[1]["fight"] = true
	_check(director._engaged(Vector3.ZERO).keys() == ["troll"], "le troll combattu ne s'entend pas")
	_check(director._engaged(Vector3(200, 0, 0)).is_empty(), "un boss lointain s'entend")
	director._client = null
	root.remove_child(director)
	director.free()
	library.finish()


# --- La taverne ---------------------------------------------------------------

func _taverns(data: IslandData) -> Array:
	return data.buildings.filter(func(b: Dictionary) -> bool: return b.kind == "tavern")


## Une taverne par haute ville, et une par hameau qui touche la plage ; les villages côtiers ont leur grande salle.
func _has_tavern(data: IslandData, i: int) -> bool:
	var village := data.villages[i]
	return village.tier == 3 or village.tier == 1 and not village.has("coast") and Styles.of_village(data, i) == Styles.SEA


## Une partie avec ses seuls habitués de taverne, et un seul combattant (humain).
func _tavern_scene(humans := 1) -> Fighter:
	_server = MatchServer.new()
	_server.start(_data, 1, humans)
	var sim := _server.sim
	for c in sim.population.list:
		if not c.stats.has("post"):
			sim.population.remove(c)
	for f in sim.fighters:
		f.alive = f.id <= humans
	sim.alive_count = 5 # la partie ne se termine pas faute d'adversaires
	sim.tick = roundi(START / Rules.TICK)
	sim.time = START
	return sim.fighters[0]


func _musician() -> Creature:
	for c in _server.sim.population.list:
		if c.kind == "musician" and c.alive:
			return c
	return null


func _home_of(c: Creature) -> Dictionary:
	for home: Dictionary in _server.sim.ground.homes.list:
		if home.village == c.village and _data.buildings[home.index].kind == "tavern":
			return home
	return {}


## Devant la porte de la taverne, assez près pour que tout le monde reste éveillé.
func _wait_outside(f: Fighter, home: Dictionary) -> void:
	var out: Vector3 = home.xf * Vector3(home.plan.door_x, 0, float(home.plan.door_z) + 12.0)
	f.pos = _at(Vector2(out.x, out.z))


func _test_taverns() -> void:
	for seed_value in [_seed, _seed + 1, _seed + 6]:
		var data := _data if seed_value == _seed else IslandGenerator.generate(seed_value)
		for i in data.villages.size():
			var count := _taverns(data).filter(func(b: Dictionary) -> bool: return b.village == i).size()
			_check(count == int(_has_tavern(data, i)),
					"île %d, village %d (niveau %d) : %d taverne(s)" % [seed_value, i, data.villages[i].tier, count])
	_tavern_scene()
	var sim := _server.sim
	var seen := 0
	for home: Dictionary in sim.ground.homes.list:
		if _data.buildings[home.index].kind != "tavern":
			continue
		seen += 1
		_check(not home.vacant, "taverne abandonnée")
		_check(sim.ground.homes.walk_clear(home.outside, home.inside), "porte de taverne bouchée")
		var plan: Dictionary = home.plan
		var kinds: Array = plan.furniture.map(func(item: Dictionary) -> String: return item.kind)
		for wanted: String in ["counter", "table", "bench", "barrel", "hearth"]:
			_check(wanted in kinds, "taverne sans %s" % wanted)
		_check(plan.has("stage"), "taverne sans estrade")
		var crew: Array = sim.population.list.filter(func(c: Creature) -> bool:
				return c.alive and c.village == home.village and c.stats.has("post"))
		var players := crew.filter(func(c: Creature) -> bool: return c.kind == "musician")
		_check(players.size() == 1 and crew.size() >= 2 and crew.size() <= 3,
				"taverne : %d habitués dont %d musicien(s)" % [crew.size(), players.size()])
		if players.is_empty():
			continue
		var c: Creature = players[0]
		var local: Vector3 = home.inv * c.pos
		var stage: AABB = plan.stage
		_check(local.x > stage.position.x and local.x < stage.end.x and local.z > stage.position.z
				and local.z < stage.end.z and c.lift > 0.0, "le musicien n'est pas sur l'estrade")
		_check(c.tune in Tunes.of("tavern"), "le musicien ne joue pas un air de taverne")
		_check(not _server.nav.path(home.outside, c.home).is_empty()
				or _server.nav.straight_clear(home.outside, c.home), "pas de chemin de la porte à l'estrade")
	var due := range(_data.villages.size()).filter(func(i: int) -> bool: return _has_tavern(_data, i)).size()
	_check(seen == due and seen >= 3, "%d tavernes au lieu de %d" % [seen, due])


func _test_stop_and_resume() -> void:
	var f := _tavern_scene()
	var sim := _server.sim
	var c := _musician()
	var home := _home_of(c)
	_wait_outside(f, home)
	_run_for(3.0)
	_check(c.tune >= 0, "il s'arrête alors que rien ne se passe")
	var first := c.tune
	_run_for(Tunes.seconds(first) * float(c.stats.loops) + 1.0)
	_check(c.tune >= 0 and c.tune != first, "il ne change jamais d'air")
	# Frappé : la musique s'arrête au tic même, il s'écarte, et c'est un crime.
	f.weapons[0] = "sword"
	f.pos = c.pos + (home.xf.basis.z as Vector3) * 1.6
	f.intent.aim = (c.pos - f.pos).normalized()
	f.intent.attack = true
	var hp := c.hp
	var stopped_at_once := false
	for k in 30:
		_server.tick()
		if c.hp < hp:
			stopped_at_once = c.tune < 0
			break
	f.intent.attack = false
	_check(c.hp < hp, "le musicien n'a pas été touché")
	_check(stopped_at_once, "la musique continue après le coup")
	_run_for(1.5)
	_check(f.wanted, "frapper le musicien n'est pas un crime")
	_check(Vector2(c.pos.x, c.pos.z).distance_to(c.home) > 1.0, "frappé, il ne bouge pas")
	_check(c.tune < 0, "il rejoue aussitôt")
	_wait_outside(f, home)
	f.wanted = false
	_run_for(8.0)
	_check(c.tune < 0, "il rejoue avant d'être calmé")
	_run_for(float(c.stats.calm) + 20.0)
	_check(c.tune >= 0 and Vector2(c.pos.x, c.pos.z).distance_to(c.home) < 1.0,
			"au calme, il ne revient pas jouer (air %d, à %.1f m)" % [c.tune,
			Vector2(c.pos.x, c.pos.z).distance_to(c.home)])
	# Des coups tout près, sans qu'on le touche : il s'arrête aussi.
	var patron: Creature = sim.population.list.filter(func(o: Creature) -> bool:
			return o.alive and o.kind == "patron" and o.village == c.village)[0]
	patron.last_hurt_by = f.id
	patron.last_hurt_time = sim.time
	_run_for(0.5)
	_check(c.tune < 0, "on frappe à côté et il joue toujours")


func _test_killed() -> void:
	var f := _tavern_scene()
	var sim := _server.sim
	var c := _musician()
	f.pos = c.pos + (_home_of(c).xf.basis.z as Vector3) * 1.5
	sim.population.kill(c, f.id)
	var lutes: Array = sim.loot.values().filter(func(item: Dictionary) -> bool:
			return item.kind == "weapon" and item.item == "lute" and item.pos.distance_to(c.pos) < 3.0)
	_check(lutes.size() == 1, "le musicien tué laisse %d luth(s)" % lutes.size())
	if lutes.is_empty():
		return
	f.weapons = ["sword", ""]
	f.pos = lutes[0].pos
	f.intent.pickup = lutes[0].id
	_server.tick()
	_check(f.weapons.has("lute") and f.weapons.has("sword"), "le luth ne prend pas la case libre : %s" % [f.weapons])
	f.active_slot = f.weapons.find("lute")
	f.intent.drop = f.active_slot
	_run_for(1.0)
	_check(not f.weapons.has("lute") and sim.loot.values().any(func(item: Dictionary) -> bool:
			return item.item == "lute"), "on ne peut pas jeter le luth")


# --- Le luth ------------------------------------------------------------------

func _test_lute_is_no_weapon() -> void:
	var f := _arena()
	var sim := _server.sim
	var other := sim.fighters[1]
	other.human = true
	_put(f, Vector2.ZERO)
	_put(other, Vector2(1.0, 0))
	f.weapons = ["lute", ""]
	f.shield = 2
	f.intent.aim = Vector3.RIGHT
	var events: Array[Dictionary] = []
	for k in 6:
		f.intent.attack = k % 2 == 0
		events.append_array(_run_for(1.0))
	_check(other.hp == Rules.MAX_HP, "le luth blesse : %.1f PV" % other.hp)
	_check(not events.any(func(e: Dictionary) -> bool: return e.t in ["attack", "hurt", "blocked"]),
			"le luth lance un coup")
	_check(not Rules.can_guard("lute", 2) and Rules.usable_shield("lute", 2) == 0, "le luth garde")
	# Bouton de garde tenu : aucun coup arrêté ni paré.
	f.intent.attack = false
	f.intent.block = true
	other.weapons = ["sword", ""]
	other.intent.aim = Vector3.LEFT
	other.intent.attack = true
	events = _run_for(2.0)
	other.intent.attack = false
	f.intent.block = false
	_check(not f.guard and f.hp < Rules.MAX_HP, "le luth protège")
	_check(not events.any(func(e: Dictionary) -> bool: return e.t == "blocked"), "le luth pare")
	var deal := {"left": 1, "give": ["weapon", "", 1], "get": ["food", "", 1]}
	var me := {"weapons": ["lute", ""], "slot": 0, "arrows": 0, "supplies": {}, "armor": 0, "shield": 0}
	_check(Trading.problem(deal, me) != "", "un marchand accepte le luth comme arme")
	_check(not Director._weapon_on_back(me) and Director._weapon_on_back(
			{"weapons": ["lute", "bow"], "slot": 0}), "arme au dos mal jugée")


func _test_playing() -> void:
	var f := _arena()
	var sim := _server.sim
	_put(f, Vector2.ZERO)
	f.weapons = ["lute", "sword"]
	var press := func() -> void:
		f.intent.attack = true
		_run_for(0.3)
		f.intent.attack = false
		_run_for(0.3)
	var songs := Tunes.of("traveller")
	press.call()
	_check(f.tune == songs[0], "le clic ne lance pas l'air : %d" % f.tune)
	_check(not sim.is_hidden(f), "caché en jouant")
	# Ni course ni accroupissement.
	f.intent.move_dir = Vector3.RIGHT
	f.intent.aim = Vector3.RIGHT
	f.intent.run = true
	f.intent.crouch = true
	f.human = false # le serveur le déplace
	for k in 10:
		sim.step() # sans le cerveau des bots, qui reprendrait la main
	_check(f.speed <= Rules.WALK_SPEED + 0.01 and f.speed > 0.0 and not f.running and not f.crouched,
			"en jouant : %.2f m/s, accroupi %s" % [f.speed, f.crouched])
	f.intent.move_dir = Vector3.ZERO
	f.intent.run = false
	f.intent.crouch = false
	f.human = true
	press.call()
	_check(f.tune < 0, "le second clic n'arrête pas")
	press.call()
	_check(f.tune == songs[1], "les airs ne tournent pas : %d" % f.tune)
	f.intent.slot = 1
	_run_for(0.5)
	_check(f.tune < 0, "changer d'arme n'arrête pas la musique")
	f.intent.slot = 0
	_run_for(0.8)
	press.call()
	f.intent.roll = true
	_run_for(0.3)
	_check(f.tune < 0, "rouler n'arrête pas la musique")
	_run_for(1.5)
	press.call()
	_check(f.tune >= 0, "il ne rejoue pas après la roulade")
	sim._damage.clear()
	var enemy := sim.fighters[1]
	_put(f, Vector2.ZERO) # la roulade l'a déplacé
	_put(enemy, Vector2(1.2, 0))
	enemy.weapons = ["sword", ""]
	enemy.intent.aim = Vector3.LEFT
	enemy.intent.attack = true
	var hp := f.hp
	for k in 30:
		_server.tick()
		if f.hp < hp:
			break
	_check(f.hp < hp and f.tune < 0, "frappé, il joue encore")


func _test_bots() -> void:
	var man := _arena()
	var sim := _server.sim
	var bot := sim.fighters[1]
	bot.human = false
	_put(man, Vector2(600, 0))
	_put(bot, Vector2.ZERO)
	var id := sim.add_loot("weapon", "lute", 0, _at(_place + Vector2(3, 0)))
	_run_for(5.0)
	_check(sim.loot.has(id) and not bot.weapons.has("lute"), "un bot ramasse le luth")
	sim.remove_loot(id)
	# À la place d'une vraie arme : jamais.
	bot.weapons = ["dagger", "bow"]
	_put(bot, Vector2.ZERO)
	id = sim.add_loot("weapon", "lute", 0, bot.pos)
	_run_for(3.0)
	_check(sim.loot.has(id) and bot.weapons == ["dagger", "bow"], "un bot troque une arme contre le luth")
	sim.remove_loot(id)
	# Repris à un joueur parti : il le pose, et ne se croit pas armé avec.
	bot.weapons = ["lute", ""]
	var brain: BotBrain = _server.bots.brains[bot.id]
	_check(not brain._armed() and brain._slot_for("lute") == -1, "le bot se croit armé d'un luth")
	_run_for(3.0)
	_check(not bot.weapons.has("lute"), "le bot garde le luth : %s" % [bot.weapons])
	# Il entend qu'on joue, sans voir le joueur.
	bot.weapons = ["sword", ""]
	man.weapons = ["lute", ""]
	_put(bot, Vector2.ZERO)
	_put(man, Vector2(Rules.MUSIC_BOT_HEARING - 10.0, 0))
	man.tune = Tunes.of("traveller")[0]
	man.tune_since = sim.time
	brain._din_until = 0.0
	brain._listen(sim)
	_check(brain._din_until > sim.time, "le bot n'entend pas la musique")
	brain._din_until = 0.0
	man.tune = -1
	brain._listen(sim)
	_check(brain._din_until == 0.0, "le bot entend un luth muet")


# --- Réseau --------------------------------------------------------------------

func _test_network() -> void:
	_check(NetRules.PROTOCOL >= 6, "le protocole n'a pas changé")
	var f := _arena()
	var sim := _server.sim
	var other := sim.fighters[1]
	other.human = true
	_server._queues[2] = []
	_put(f, Vector2.ZERO)
	_put(other, Vector2(30, 0))
	f.weapons = ["lute", ""]
	var move := {"k": "move", "dir": Vector3.ZERO, "run": false, "aim": Vector3.RIGHT, "attack": true,
			"pos": f.pos}
	# Messages faux : rien ne se met à jouer.
	for bad: Dictionary in [{"k": "play", "v": 0}, {"k": "act", "a": "play", "v": 1},
			{"k": "move", "attack": 1}, move.merged({"attack": "oui"}, true), {"k": "air", "air": 2}]:
		_server.receive(1, bad)
		_server.tick()
	_check(f.tune < 0, "un message invalide lance un air")
	_server.receive(1, move.merged({"air": 2, "tune": 2}, true))
	_server.tick()
	_check(f.tune == Tunes.of("traveller")[0], "c'est le client qui choisit l'air : %d" % f.tune)
	_server.receive(1, move.merged({"attack": false}, true))
	_server.take_messages(2)
	_run_for(0.3)
	var client := MatchClient.new()
	for msg: Dictionary in _server.take_messages(2):
		if msg.k == "snap":
			client._read(msg)
	var heard: Dictionary = client.fighters.get(1, {})
	_check(heard.get("air", -1) == f.tune and is_equal_approx(heard.get("air_t", -1.0), f.tune_since),
			"l'autre client n'entend pas : %s" % [heard])
	var mine: Array = _server.take_messages(1).filter(func(m: Dictionary) -> bool: return m.k == "snap")
	_check(not mine.is_empty() and mine[-1].me.get("air", -1) == f.tune, "le joueur ne sait pas qu'il joue")
	# Son lecteur : démarré quand le son est prêt, coupé net quand l'air cesse.
	var library := MusicLibrary.new()
	var sounds := MusicSounds.new()
	root.add_child(sounds)
	sounds.setup(client, null, library)
	sounds.listener = other.pos
	client.me = {"alive": true}
	sounds._process(0.05)
	library.finish()
	sounds._process(0.05)
	_check(sounds.playing().has(1), "aucun lecteur pour le joueur entendu")
	client.fighters[1].erase("air")
	sounds._process(0.05)
	_check(sounds.playing().is_empty(), "la musique ne s'arrête pas")
	sounds.queue_free()
	# Le musicien, vu par un client.
	_tavern_scene()
	var c := _musician()
	var info: Array = _server.sim.population.infos(c.pos, 20.0).filter(
			func(i: Dictionary) -> bool: return i.id == c.id)
	_check(info.size() == 1 and info[0].air == c.tune and info[0].lift > 0.0, "musicien mal transmis")
