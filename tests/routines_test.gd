extends SceneTree
## La journée des habitants et le combat au village : champ, taverne, lit, cloche, abris,
## gardes et retour au calme.
## godot --headless --path . -s tests/routines_test.gd -- --seed=1

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Trading := preload("res://src/game/trading.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Routine := preload("res://src/creatures/routine.gd")
const RoutineCatalog := preload("res://src/creatures/routine_catalog.gd")
const Alarm := preload("res://src/creatures/alarm.gd")
const Dialogue := preload("res://src/dialogue/director.gd")
const BellView := preload("res://src/view/bell_view.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

var _errors := ErrorCounter.new()
var _started := false
var _checks := 0
var _failures := 0
var _seed := 1
var _data: IslandData
var _server: MatchServer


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
	_test_data()
	_test_day()
	_test_walking()
	_test_posts()
	_test_sleep()
	_test_rising()
	_test_alarm()
	_test_messages()
	print("RÉSUMÉ : île %d, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_seed, _checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC île %d : %s" % [_seed, message])


# --- Outils -------------------------------------------------------------------

func _start(humans := 2) -> void:
	_server = MatchServer.new()
	_server.start(_data, 1, humans)
	_server.sim.tick = 400 # la trêve est finie
	_server.sim.time = 400 * Rules.TICK
	# Tout le monde au milieu de l'île, loin des villages : personne ne les regarde.
	for f in _server.sim.fighters:
		_put(f, Vector2(0, 60 + f.id % 7))
	for k in 10:
		_server.sim.tick = 400 + k
		_server.sim.population.update_awake(_server.sim)
	_server.sim.tick = 400
	_hour(12.0)


## Règle l'horloge sans avancer la partie (la brume ne bouge pas).
func _hour(hour: float) -> void:
	var sim := _server.sim
	sim.weather.start_hour = fposmod(hour - sim.time * 24.0 / sim.weather.DAY_SECONDS, 24.0)
	sim.sky = sim.weather.at(sim.time)


## Sans les bots : les autres combattants restent où ils sont.
func _run_for(seconds: float) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	for k in roundi(seconds / Rules.TICK):
		_server.creatures.update()
		_server.sim.step()
		events.append_array(_server.sim.events)
	return events


func _settle() -> void:
	for k in RoutineCatalog.BATCH:
		_server.sim.tick = 400 + k
		_server.sim.population.routine.update(_server.sim)
	_server.sim.tick = 400


func _people() -> Array[Creature]:
	return _server.sim.population.routine.list


func _put(f: Fighter, p: Vector2) -> void:
	f.pos = Vector3(p.x, _server.sim.ground.ground_y(p.x, p.y), p.y)


static func _flat(p: Vector3) -> Vector2:
	return Vector2(p.x, p.z)


# --- Données ------------------------------------------------------------------

func _test_data() -> void:
	for kind: String in RoutineCatalog.DAYS:
		_check(Catalog.KINDS.has(kind) and Catalog.KINDS[kind].temper == "meek", "%s : journée sans habitant" % kind)
		var last := -1.0
		for step: Array in RoutineCatalog.DAYS[kind]:
			_check(float(step[0]) > last and RoutineCatalog.PLACES.has(step[1]), "%s : journée %s" % [kind, step])
			last = step[0]
	for place: String in RoutineCatalog.PLACES:
		var back: String = RoutineCatalog.PLACES[place].get("fallback", "")
		_check(back == "" or RoutineCatalog.PLACES.has(back), "lieu de repli inconnu : %s" % back)
	_check(Routine.place_at("farmer", 12.0) == "field", "fermier à midi")
	_check(Routine.place_at("farmer", 19.0) == "tavern", "fermier le soir")
	_check(Routine.place_at("farmer", 2.0) == "bed", "fermier la nuit")
	_check(Routine.place_at("pedlar", 19.5) == "stall", "colporteur tant qu'il fait jour")


# --- La journée ---------------------------------------------------------------

func _test_day() -> void:
	_start()
	var sim := _server.sim
	var people := _people()
	_check(people.size() > 100, "seulement %d habitants à journée" % people.size())
	for c in people:
		_check(c.stats.temper == "meek" and not c.stats.has("post") and c.village >= 0, "%s ne doit pas avoir de journée" % c.kind)
		for key: String in c.day:
			var at: Vector2 = c.day[key].at
			_check(sim.ground.is_free(at.x, at.y), "%s : place « %s » dans un obstacle" % [c.kind, key])
	var guards := sim.population.list.filter(func(c: Creature) -> bool: return c.stats.temper == "guard")
	var posts := guards.map(func(c: Creature) -> Vector3: return c.pos)
	# Midi : les fermiers des côtes sont aux champs.
	_settle()
	var in_field := 0
	for c in people:
		if c.kind != "farmer" or c.day.field.place != "field":
			continue
		in_field += 1
		var on := _data.buildings.any(func(b: Dictionary) -> bool:
			if b.kind != "field":
				return false
			var local := (_flat(c.pos) - Vector2(b.pos.x, b.pos.z)).rotated(b.rot)
			return absf(local.x) <= b.size.x * 0.5 and absf(local.y) <= b.size.z * 0.5)
		_check(on, "fermier hors de son champ à midi")
	_check(in_field >= 5, "seulement %d fermiers aux champs" % in_field)
	# Vers 18 h 30, tout le monde n'a pas quitté son travail en même temps.
	_hour(18.5)
	_settle()
	var places := {}
	for c in people:
		places[c.place] = places.get(c.place, 0) + 1
	_check(places.get("tavern", 0) > 10 and places.size() > 1, "pas de décalage : %s" % places)
	# Le soir, la taverne.
	_hour(20.0 - RoutineCatalog.SPREAD_HOURS - 0.1)
	_settle()
	var drinking := 0
	for c in people:
		if c.day.has("tavern") and c.day.tavern.place == "tavern" and c.place == "tavern":
			var home := sim.ground.homes.at(c.pos.x, c.pos.z)
			_check(not home.is_empty() and _data.buildings[home.index].kind == "tavern", "%s hors de la taverne le soir" % c.kind)
			drinking += 1
		if c.kind in ["pedlar", "merchant"]:
			_check(c.place == "stall", "marchand parti avant la nuit")
	_check(drinking >= 10, "seulement %d à la taverne" % drinking)
	# La nuit : chez soi, couché.
	_hour(1.0)
	_settle()
	for c in people:
		var home := sim.ground.homes.at(c.pos.x, c.pos.z)
		_check(c.asleep and not home.is_empty() and not home.vacant and c.tall < 1.0, "%s ne dort pas chez lui" % c.kind)
	_check(guards.map(func(c: Creature) -> Vector3: return c.pos) == posts, "les gardes ont quitté leur poste")
	# Le matin, debout.
	_hour(10.0)
	_settle()
	_check(people.all(func(c: Creature) -> bool: return not c.asleep and c.tall > 1.0 and c.place != "bed"), "certains dorment encore à 10 h")


## Près d'un joueur, ils y vont à pied.
func _test_walking() -> void:
	_start()
	var sim := _server.sim
	_settle()
	var goers := _people().filter(func(c: Creature) -> bool:
		return c.kind == "burgher" and c.day.tavern.place == "tavern")
	_check(not goers.is_empty(), "aucun bourgeois pour la taverne")
	if goers.is_empty():
		return
	var village: int = goers[0].village
	goers = goers.filter(func(c: Creature) -> bool: return c.village == village)
	_put(sim.fighters[0], _data.villages[village].pos + Vector2(2, -3))
	sim.population.update_awake(sim)
	_run_for(1.0)
	var before := {}
	for c: Creature in goers:
		before[c.id] = c.pos
	_hour(19.6)
	var jumps := 0
	var last := before.duplicate()
	for k in 90:
		_run_for(0.5)
		for c: Creature in goers:
			jumps += int(c.pos.distance_to(last[c.id]) > 5.0)
			last[c.id] = c.pos
	var arrived := goers.filter(func(c: Creature) -> bool:
		return _flat(c.pos).distance_to(c.home) <= float(c.roam_now) + 3.0)
	_check(jumps == 0, "%d saut(s) sous les yeux d'un joueur" % jumps)
	_check(arrived.size() * 10 >= goers.size() * 7, "%d/%d arrivés à la taverne en 45 secondes" % [arrived.size(), goers.size()])


## À son poste, un artisan va jusqu'au bout de son chemin : ses outils doivent toucher l'ouvrage.
func _test_posts() -> void:
	for place: String in ["forge", "shore"]:
		_start()
		var sim := _server.sim
		_hour(11.0)
		_settle()
		var crew := _people().filter(func(c: Creature) -> bool: return c.day.get("craft", {}).get("place", "") == place)
		_check(not crew.is_empty(), "personne au poste : %s" % place)
		if crew.is_empty():
			continue
		var c: Creature = crew[0]
		_put(sim.fighters[0], c.home + Vector2(20, 0))
		for k in 8:
			var from := c.home + Vector2.from_angle(k * TAU / 8) * 3.0
			if _server.nav.straight_clear(from, c.home):
				c.pos = Vector3(from.x, sim.ground.ground_y(from.x, from.y), from.y)
				break
		_check(_flat(c.pos).distance_to(c.home) > 2.0, "%s : aucun sol dégagé autour" % place)
		sim.population.update_awake(sim)
		_run_for(12.0)
		_check(_flat(c.pos).distance_to(c.home) < 0.15, "%s : arrêté à %.2f m" % [place, _flat(c.pos).distance_to(c.home)])


func _test_sleep() -> void:
	_start()
	var sim := _server.sim
	_hour(1.0)
	_settle()
	var sleeper: Creature = _people()[0]
	var f := sim.fighters[0]
	_put(f, _flat(sleeper.pos) + Vector2(1.0, 0))
	sim.population.update_awake(sim)
	_check(not sim.population.seen(f, 3.0, null) or sim.population.near(f.pos, 3.0).any(
			func(c: Creature) -> bool: return not c.asleep), "un dormeur est témoin")
	_run_for(0.5)
	_check(sleeper.asleep, "il se réveille sans raison")
	var infos := sim.population.infos(f.pos, 10.0).filter(func(i: Dictionary) -> bool: return i.id == sleeper.id)
	_check(infos.size() == 1 and infos[0].get("sleep", false), "les clients ne voient pas qu'il dort")
	var talk := Dialogue.new()
	_check(not talk.free_to_talk(infos[0]), "un dormeur parle")
	sleeper.last_hurt_by = f.id
	sleeper.last_hurt_time = sim.time
	_run_for(0.5)
	_check(not sleeper.asleep and sleeper.tall > 1.0, "frappé, il dort toujours")


## Le matin, il a le temps de se lever de son lit, puis il part ; un coup, lui, le met debout tout de suite.
func _test_rising() -> void:
	for struck: bool in [false, true]:
		_start()
		var sim := _server.sim
		_hour(1.0)
		_settle()
		var farmer: Creature = _people().filter(func(c: Creature) -> bool: return c.kind == "farmer" and c.asleep)[0]
		var f := sim.fighters[0]
		_put(f, _flat(farmer.pos) + Vector2(0, 30)) # on le voit : il doit marcher
		sim.population.update_awake(sim)
		_run_for(1.0)
		var bed := _flat(farmer.pos)
		if struck:
			farmer.last_hurt_by = f.id
			farmer.last_hurt_time = sim.time
		else:
			_hour(9.5)
		var waited := 0.0
		while farmer.asleep and waited < 3.0:
			_run_for(Rules.TICK)
			waited += Rules.TICK
		_check(not farmer.asleep, "le fermier dort encore")
		_run_for(RoutineCatalog.GET_UP - 0.3)
		var gone := _flat(farmer.pos).distance_to(bed)
		_check(gone > 1.0 if struck else gone < 0.3, "%s, il est à %.2f m de son lit" % ["frappé" if struck else "le temps de se lever", gone])
		_run_for(3.0)
		_check(_flat(farmer.pos).distance_to(bed) > 2.0, "levé, il ne part pas (%.2f m)" % _flat(farmer.pos).distance_to(bed))


# --- Le combat au village -----------------------------------------------------

func _test_alarm() -> void:
	_start()
	var sim := _server.sim
	_settle()
	var alarm: Alarm = sim.population.alarm
	var village := -1
	for index in _data.villages.size():
		if _data.villages[index].tier == 2:
			village = index
			break
	var centre: Vector2 = _data.villages[village].pos
	var residents := _people().filter(func(c: Creature) -> bool: return c.village == village)
	var guards := sim.population.list.filter(func(c: Creature) -> bool:
		return c.village == village and c.stats.temper == "guard")
	# Deux joueurs se battent sur la place : ce n'est pas un crime.
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	var spot := Vector2.INF
	for k in 60:
		var p := centre + Vector2.from_angle(k * 0.7) * (4.0 + k * 0.2)
		if sim.ground.is_free(p.x, p.y) and sim.ground.is_free(p.x + 1.2, p.y) \
				and sim.ground.line_clear(Vector3(p.x, sim.ground.ground_y(p.x, p.y) + 1.2, p.y),
						Vector3(p.x + 1.2, sim.ground.ground_y(p.x + 1.2, p.y) + 1.2, p.y)) \
				and sim.population.near(Vector3(p.x, 0, p.y), 3.0).is_empty():
			spot = p
			break
	_put(a, spot)
	_put(b, spot + Vector2(1.2, 0))
	a.weapons[a.active_slot] = "dagger"
	sim.population.update_awake(sim)
	_check(alarm.states.is_empty(), "alerte sans combat")
	a.intent.aim = Vector3.RIGHT
	a.intent.attack = true
	var events := _run_for(0.3)
	a.intent.attack = false
	events.append_array(_run_for(0.5))
	_check(b.hp < Rules.MAX_HP, "le coup n'a pas porté")
	_check(alarm.states.has(village), "le combat n'alerte pas le village")
	if not alarm.states.has(village):
		return
	var state: Dictionary = alarm.states[village]
	_check(state.ringer != null and state.ringer.duty == "ring", "personne ne court à la cloche")
	_check(not guards.is_empty() and guards.any(func(g: Creature) -> bool: return g.duty == "look"), "aucun garde ne vient voir")
	_check(residents.any(func(c: Creature) -> bool: return c.duty == "hide"), "personne ne réagit près du combat")
	for k in 40:
		events.append_array(_run_for(0.5))
	var bells := events.filter(func(e: Dictionary) -> bool: return e.t == "bell")
	_check(bells.size() == RoutineCatalog.ALARM.rings, "%d coup(s) de cloche" % bells.size())
	_check(not a.wanted and not b.wanted, "un combat de joueurs rend recherché")
	for g: Creature in guards:
		_check(g.foe == 0, "un garde devient hostile à un joueur sans crime")
	var sheltered := 0
	for c: Creature in residents:
		if not c.alive or c == state.ringer:
			continue
		_check(c.duty == "hide", "%s reste dehors après la cloche" % c.kind)
		var home := sim.ground.homes.at(c.pos.x, c.pos.z)
		sheltered += int(not home.is_empty() and not home.vacant)
	_check(sheltered * 10 >= residents.size() * 6, "%d/%d à l'abri" % [sheltered, residents.size()])
	_check(residents.any(func(c: Creature) -> bool: return c.cowering), "personne ne se tapit")
	# Marchand caché : pas de troc.
	for c: Creature in residents:
		if not c.deals.is_empty() and c.duty == "hide":
			_put(b, _flat(c.pos))
			var partner := Trading.partner(sim, b)
			_check(partner == null or partner.duty == "", "un marchand à l'abri fait du troc")
	_put(b, spot + Vector2(1.2, 0))
	# Le calme revenu, chacun reprend sa journée.
	_run_for(float(RoutineCatalog.ALARM.calm) + 2.0)
	_check(not alarm.states.has(village), "l'alerte ne cesse pas")
	_check(residents.all(func(c: Creature) -> bool: return c.duty == "" and not c.cowering), "des consignes restent")
	_check(guards.all(func(g: Creature) -> bool: return g.duty == ""), "un garde reste en alerte")


func _test_messages() -> void:
	_start()
	var sim := _server.sim
	var village := 0
	var bell := Alarm.bell_pos(_data, village)
	var near := sim.fighters[0]
	var far := sim.fighters[1]
	_put(near, _flat(bell) + Vector2(200, 0))
	_put(far, _flat(bell) + Vector2(600, 0))
	_check(_server._concerns({"t": "bell", "pos": bell}, near), "la cloche ne s'entend pas à 200 m")
	_check(not _server._concerns({"t": "bell", "pos": bell}, far), "la cloche s'entend à 600 m")
	var client := MatchClient.new()
	client.data = _data
	var heard := []
	client.bell_rung.connect(func(pos: Vector3) -> void: heard.append(pos))
	var view := BellView.new()
	view.setup(_data, client)
	client._read({"k": "event", "e": {"t": "bell", "pos": bell, "village": village}})
	_check(heard == [bell], "le client n'annonce pas la cloche")
	view._process(0.1)
	_check(view._bells[village].rotation.x != 0.0, "la cloche ne bouge pas")
	view.free()
