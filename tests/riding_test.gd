extends "res://tests/creatures_test.gd"
## Chevaux : monter, vitesse, coups, chute, refus et bots.
## godot --headless --path . -s tests/riding_test.gd -- --seed=1

const Riding := preload("res://src/game/riding.gd")
const Player := preload("res://src/player/player.gd")
const Stables := preload("res://src/world/stable_catalog.gd")
const MatchSim := preload("res://src/game/match_sim.gd")


func _tests() -> void:
	_test_kinds()
	_test_mount()
	_test_speed()
	_test_steering()
	_test_claims()
	_test_saddle_limits()
	_test_rider_on_foot_rules()
	_test_shooting()
	_test_blows()
	_test_charge()
	_test_no_held_charge()
	_test_fall()
	_test_refusals()
	_test_ride_messages()
	_test_bot()
	_test_stables()


## Des écuries à chaque ferme et dans les villages, la porte accessible, et devant des
## chevaux de la zone, sur leurs pieds et montables.
func _test_stables() -> void:
	var data := IslandGenerator.generate(1)
	var farms := data.places.filter(func(p: Dictionary) -> bool: return p.kind == "farm")
	for farm: Dictionary in farms:
		_check(data.stables.any(func(s: Dictionary) -> bool: return s.pos.distance_to(farm.pos) < 45.0),
				"ferme sans écurie")
	_check(data.stables.size() >= farms.size() + data.villages.size() * 3 / 4,
			"trop peu d'écuries : %d" % data.stables.size())
	var walk := data.walk_field(data.walk_obstacles())
	var sim := MatchSim.new()
	sim.setup(data, 3, 1)
	for h: Dictionary in sim.ground.homes.list:
		if data.buildings[h.index].kind == Stables.KIND:
			_check(sim.ground.homes.open_cell(data, h.outside, walk) >= 0, "écurie fermée : %s" % h.outside)
	var best := Stables.best(data.stables)
	_check(best.size() == mini(Stables.BEST_STABLES, data.stables.size()), "écuries du centre : %d" % best.size())
	var far := 0.0
	for n: int in best:
		far = maxf(far, data.stables[n].pos.length())
	for n in data.stables.size():
		_check(n in best or data.stables[n].pos.length() >= far, "une écurie plus centrale est oubliée")
	for c: Fighter in sim.population.list: # les meilleures montures : là et nulle part ailleurs
		if c.kind in Stables.BEST:
			_check(best.any(func(n: int) -> bool:
					return data.stables[n].pos.distance_to(Vector2(c.pos.x, c.pos.z)) < 8.0),
					"%s loin des écuries du centre : %s" % [c.kind, c.pos])
	for n in data.stables.size():
		var stable: Dictionary = data.stables[n]
		var kinds: Array = Stables.BEST if n in best \
				else Stables.mounts(data.inland[data.index_at(stable.pos.x, stable.pos.y)])
		var near := sim.population.near(Vector3(stable.pos.x, 0, stable.pos.y), 8.0).filter(
				func(c: Fighter) -> bool: return not Riding.stats(c.kind).is_empty())
		_check(not near.is_empty(), "écurie sans cheval : %s" % stable.pos)
		for horse: Fighter in near:
			if horse.roam_now == Stables.TETHER:
				_check(horse.kind in kinds, "%s hors de sa zone" % horse.kind)
				_check(Riding._rideable(sim, horse.pos) and sim.ground.is_free(horse.pos.x, horse.pos.z)
						and absf(horse.pos.y - data.height_at(horse.pos.x, horse.pos.z)) < 0.1,
						"cheval mal placé : %s" % horse.pos)


func _riders() -> Array:
	return Catalog.KINDS.keys().filter(func(k: String) -> bool: return Catalog.KINDS[k].has("ride"))


## Un combattant en selle au milieu du terrain.
func _rider(kind: String, humans := 2) -> Fighter:
	var f := _arena(humans)
	_put(f, Vector2.ZERO)
	_spawn(kind, Vector2(1.5, 0))
	f.engaged_until = 1e9 # un bot isolé dormirait
	f.intent.mount = true
	_server.sim.step()
	_check(f.mount != null, "impossible de monter %s" % kind)
	return f


func _test_kinds() -> void:
	var by_zone := {}
	for kind: String in _riders():
		var ride := Riding.stats(kind)
		_check(ride.run > Rules.RUN_SPEED and ride.walk < ride.run and ride.grip > 0.0, "%s : allures" % kind)
		_check(Catalog.KINDS[kind].temper == "tame", "%s ne se laisse pas approcher" % kind)
		for line in Catalog.WILDLIFE:
			if line.kind == kind:
				by_zone[kind] = line.from
	for kind: String in Stables.BEST: # nulle part en liberté : aux écuries du centre
		_check(not by_zone.has(kind), "%s en liberté" % kind)
		by_zone[kind] = 1.0
	_check(by_zone.size() == _riders().size(), "monture jamais placée")
	for a: String in by_zone: # plus loin des plages : plus rapide et plus solide
		for b: String in by_zone:
			if by_zone[a] < by_zone[b]:
				_check(Riding.stats(a).run < Riding.stats(b).run and Catalog.KINDS[a].hp < Catalog.KINDS[b].hp,
						"%s vaut mieux que %s" % [a, b])
	_check(_riders().any(func(k: String) -> bool: return Catalog.KINDS[k].get("armor", 0) > 0), "aucune armure")


func _test_mount() -> void:
	var f := _rider("horse")
	var horse := f.mount
	_check(horse.rider == f.id and horse.pos == f.pos and f.lift > 0.0, "mal en selle")
	# Un autre ne peut pas la prendre.
	var other := _server.sim.fighters[1]
	_put(other, Vector2(1, 0))
	other.intent.mount = true
	_server.sim.step()
	_check(other.mount == null, "deux cavaliers sur une monture")
	f.intent.mount = true
	_server.sim.step()
	_check(f.mount == null and horse.rider == 0 and f.lift == 0.0 and f.girth == 0.0, "impossible de descendre")
	_check(horse.pos.distance_to(f.pos) > 0.5, "la monture reste sur le cavalier")
	_check(_server.sim.population.near(f.pos, 5.0).has(horse), "la monture a disparu")
	# Trop loin.
	_put(f, Vector2(-15, 0))
	_put(other, Vector2(400, 0))
	f.intent.mount = true
	_server.sim.step()
	_check(f.mount == null, "monté de loin")


## Une monture tourne peu à peu, sans demi-tour sur place, et recule sans se retourner.
func _test_steering() -> void:
	var ride: Dictionary = Riding.stats("horse")
	var north := Vector2(0, -1)
	var velocity := north * float(ride.walk)
	var heading := 0.0
	var one := Riding.steer(ride, heading, velocity, -north, ride.walk, false, 0.05)
	_check(absf(one.heading) < 0.2 and one.speed > 0.0, "pas de demi-tour d'un coup")
	for k in 60: # en trois secondes, elle a fait le tour
		one = Riding.steer(ride, one.heading, one.velocity, -north, ride.walk, false, 0.05)
	_check(absf(angle_difference(one.heading, PI)) < 0.05 and one.velocity.y > 0.0, "elle finit par se retourner")
	one = {"heading": 0.0, "velocity": Vector2.ZERO}
	for k in 60:
		one = Riding.steer(ride, one.heading, one.velocity, -north, ride.run, true, 0.05)
	_check(absf(one.heading) < 0.01 and one.speed < 0.0 and -one.speed <= Riding.BACK_SPEED + 0.01,
			"à reculons, au pas, sans se retourner")
	var side := Vector2(1, 0) - north
	for k in 20:
		one = Riding.steer(ride, one.heading, one.velocity, side.normalized(), ride.walk, true, 0.05)
	_check(absf(one.heading) > 0.3 and one.speed < 0.0, "elle tourne en reculant")
	# Le serveur garde le cap d'un cheval qui recule.
	var f := _rider("horse")
	f.human = true
	f.speed = 1.5
	var was: float = f.mount.heading
	f.pos += Vector3(sin(was), 0, cos(was)) * 0.1
	Riding.carry(_server.sim, f)
	_check(f.mount != null and absf(angle_difference(f.mount.heading, was)) < 0.01, "le serveur la retourne en reculant")


func _test_speed() -> void:
	for kind: String in _riders():
		var f := _rider(kind, 0)
		f.awake = true
		var from := f.pos
		for k in 20:
			f.engaged_until = 1e9
			f.intent.run = true
			f.intent.move_dir = Vector3.RIGHT
			f.intent.aim = Vector3.LEFT # le regard ne ralentit pas la monture
			_server.sim.step()
		var gone := Vector2(f.pos.x - from.x, f.pos.z - from.z).length()
		_check(absf(gone - float(Riding.stats(kind).run)) < 0.8, "%s : %.1f m en une seconde" % [kind, gone])
		_check(f.mount != null and f.mount.pos == f.pos, "%s ne suit pas" % kind)


## Le serveur accepte le galop d'un humain, mais pas davantage, et plus rien de tel à pied.
func _test_claims() -> void:
	var f := _rider("horse")
	_run_for(1.0)
	var run: float = Riding.stats("horse").run
	var refused := _claim(f, run, 25)
	_check(refused == 0, "galop refusé %d fois" % refused)
	# Le saut en selle (player.gd) : le serveur l'accepte sans rien avoir à en savoir.
	var hop := Riding.hop_height(Riding.stats("horse"))
	_check(hop > 1.0 and hop < MatchSim.CLAIM_AIR, "hauteur du saut en selle")
	_check(Riding.hop_height(Riding.stats("cart")) == 0.0, "la charrette ne saute pas")
	var jumped := 0
	for k in 21:
		f.intent.has_claim = true
		f.intent.claim = _at(Vector2(f.pos.x + run * Rules.TICK, f.pos.z)) + Vector3.UP * hop * sin(PI * k / 20.0)
		f.intent.aim = Vector3.RIGHT
		_server.sim.step()
		jumped += _server.sim.refused.size()
	_check(jumped == 0 and f.mount != null, "saut en selle refusé %d fois" % jumped)
	f = _rider("horse")
	_check(_claim(f, run * 1.6, 25) > 0, "vitesse impossible acceptée en selle")
	f = _arena()
	_put(f, Vector2.ZERO)
	_check(_claim(f, run, 45) > 0, "galop accepté à pied")


func _claim(f: Fighter, speed: float, ticks: int) -> int:
	var count := 0
	for k in ticks:
		f.intent.has_claim = true
		f.intent.claim = _at(Vector2(f.pos.x + speed * Rules.TICK, f.pos.z))
		f.intent.aim = Vector3.RIGHT
		_server.sim.step()
		count += _server.sim.refused.size()
	return count


func _test_saddle_limits() -> void:
	var f := _rider("horse")
	f.hp = 40.0
	f.supplies["bandage"] = 1
	f.weapons[0] = "bow"
	f.arrows = 10
	var item := _server.sim.add_loot("bandage", "", 1, f.pos)
	f.intent.heal = true
	f.intent.roll = true
	f.intent.pickup = item
	f.intent.block = true
	f.intent.attack = true
	_run_for(0.3)
	_check(f.heal_left == 0.0 and f.roll_left == 0.0 and _server.sim.loot.has(item) and not f.guard,
			"soin, roulade, garde ou ramassage en selle")
	_check(f.draw >= 0.0 and f.aiming and f.arrows == 10, "on ne bande ni ne vise en selle")
	# Monter abandonne un soin en cours.
	f = _arena()
	_put(f, Vector2.ZERO)
	f.hp = 40.0
	f.supplies["bandage"] = 1
	f.intent.heal = true
	_server.sim.step()
	_spawn("horse", Vector2(1.5, 0))
	f.intent.mount = true
	_run_for(4.0)
	_check(f.mount != null and f.hp == 40.0 and f.supplies.bandage == 1, "soin poursuivi en selle")


## En selle : pas accroupi ni caché ; le galop ne coûte rien, même blessé et à bout de souffle.
func _test_rider_on_foot_rules() -> void:
	var f := _rider("horse", 0)
	f.awake = true
	f.hp = 10.0
	f.stamina = 0.0
	f.winded = true
	var from := f.pos
	for k in 20:
		f.engaged_until = 1e9
		f.intent.crouch = true
		f.intent.run = true
		f.intent.move_dir = Vector3.RIGHT
		_server.sim.step()
		_check(not f.crouched and not f.running, "accroupi ou essoufflé par le galop")
	var gone := Vector2(f.pos.x - from.x, f.pos.z - from.z).length()
	_check(absf(gone - float(Riding.stats("horse").run)) < 0.8, "cavalier blessé : %.1f m" % gone)
	_check(f.stamina > 0.0, "l'endurance ne revient pas en selle")
	f.intent.run = false
	f.intent.move_dir = Vector3.ZERO
	_run_for(4.0)
	_check(not f.crouched and not _server.sim.is_hidden(f), "cavalier accroupi ou caché")


## Arc et arbalète en selle : le trait part de la hauteur en selle, et s'écarte plus au
## galop. Avec une autre arme, pas de garde.
func _test_shooting() -> void:
	for weapon: String in ["bow", "crossbow"]:
		for gallop: bool in [false, true]:
			var f := _rider("horse", 1)
			f.weapons[0] = weapon
			f.arrows = 5
			var events: Array[Dictionary] = []
			var height := 0.0 ## du départ, au-dessus des pieds
			for k in 40:
				f.intent.aim = Vector3.RIGHT
				f.intent.block = true
				f.intent.attack = k < 24
				f.intent.run = gallop
				f.intent.move_dir = Vector3.RIGHT if gallop else Vector3.ZERO
				if gallop: # un humain avance par les positions qu'il propose
					f.intent.has_claim = true
					f.intent.claim = _at(Vector2(f.pos.x + float(Riding.stats("horse").run) * Rules.TICK, f.pos.z))
				_server.sim.step()
				for e: Dictionary in _server.sim.events:
					if e.t == "arrow":
						events.append(e)
						height = (e.from as Vector3).y - f.pos.y
			_check(events.size() == 1 and f.arrows == 4, "%s en selle : %d trait(s)" % [weapon, events.size()])
			if events.is_empty():
				continue
			_check(absf(height - Rules.SHOT_HEIGHT - float(Riding.stats("horse").saddle)) < 0.05,
					"%s : départ à %.2f m" % [weapon, height])
			var straight := Rules.zeroed(Vector3.RIGHT, events[0].speed)
			var off: float = rad_to_deg((events[0].dir as Vector3).angle_to(straight))
			if gallop:
				_check(off > 0.001 and off <= Riding.GALLOP_SPREAD * 1.5, "%s au galop : écart %.2f°" % [weapon, off])
			else:
				_check(off < 0.001, "%s à l'arrêt en visant : écart %.2f°" % [weapon, off])
	var f := _rider("horse")
	f.weapons[0] = "sword"
	f.intent.block = true
	_run_for(0.3)
	_check(not f.guard, "garde en selle")
	# Les autres voient où regarde la monture, pour les jambes du cavalier.
	var other := _server.sim.fighters[1]
	_put(other, Vector2(8, 0))
	_server.take_messages(2)
	_run_for(0.2)
	var theirs := MatchClient.new()
	theirs.my_id = 2
	for m in _server.take_messages(2):
		if m.k == "snap":
			theirs._read(m)
	_check(theirs.fighters[1].has("mount_heading"), "cap de la monture absent")


## Un coup à hauteur d'homme touche le cavalier, un coup bas la monture.
func _test_blows() -> void:
	for low: bool in [false, true]:
		var f := _rider("horse")
		var horse := f.mount
		var foe := _server.sim.fighters[1]
		foe.weapons[0] = "sword"
		_put(foe, Vector2(0, 1.7))
		foe.intent.aim = Vector3(0, -0.6 if low else 0.0, -1).normalized()
		foe.intent.attack = true
		_run_for(0.5)
		_check((f.hp < Rules.MAX_HP) != low, "coup %s : cavalier à %.0f PV" % ["bas" if low else "droit", f.hp])
		_check((horse.hp < float(horse.stats.hp)) == low, "coup %s : monture à %.0f PV" % ["bas" if low else "droit", horse.hp])
		# Touché au torse ou plus haut, on tombe ; sur la monture, on reste en selle.
		_check((f.mount == null) == (not low) and (horse.rider == 0) == (not low),
				"coup %s : en selle ou à terre" % ("bas" if low else "droit"))
		# Et une flèche, tirée bien à plat à la hauteur voulue.
		f = _rider("horse")
		horse = f.mount
		foe = _server.sim.fighters[1]
		foe.arrows = 5
		_put(foe, Vector2(0, 8))
		var target := f.pos + Vector3.UP * (0.8 if low else 1.9)
		_server.sim._shoot(foe, "crossbow", Rules.shot("crossbow"),
				(target - foe.pos - Vector3.UP * Rules.SHOT_HEIGHT).normalized())
		_run_for(0.5)
		_check((f.hp < Rules.MAX_HP) != low and (horse.hp < float(horse.stats.hp)) == low,
				"flèche %s : cavalier %.0f, monture %.0f" % ["basse" if low else "haute", f.hp, horse.hp])
		_check((f.mount == null) == (not low), "flèche %s : en selle ou à terre" % ("basse" if low else "haute"))
	# Un coup droit porté à pied désarçonne de toutes les montures.
	for kind: String in Catalog.KINDS:
		if Catalog.KINDS[kind].has("ride"):
			_check(Riding.unseats(_rider(kind), Rules.SHOT_HEIGHT), "%s : un coup droit ne désarçonne pas" % kind)
	# La cuisse du cavalier : touchée, mais pas désarçonnée.
	var rider := _rider("warhorse")
	_check(Riding.part(_server.sim, rider, 1.25) == rider and not Riding.unseats(rider, 1.25),
			"un coup à la cuisse désarçonne")


func _test_charge() -> void:
	var taken: Array[float] = []
	for gallop: bool in [false, true]:
		var f := _rider("horse", 1)
		f.weapons[0] = "sword"
		var foe := _server.sim.fighters[1]
		_put(foe, Vector2(0, -1.8))
		f.intent.aim = (foe.pos + Vector3.UP - f.pos - Vector3.UP * (Rules.SHOT_HEIGHT + f.lift)).normalized()
		f.speed = Riding.stats("horse").run if gallop else 0.0
		f.swing = "sword"
		_server.sim._damage.clear()
		_server.sim._hits.clear()
		_server.sim._impact(f)
		_check(_server.sim._hits.size() == 1, "le cavalier ne touche pas")
		taken.append(_server.sim._hits[0].damage if not _server.sim._hits.is_empty() else 0.0)
	_check(is_equal_approx(taken[1], taken[0] * Riding.CHARGE), "charge : %s" % [taken])


## En selle, tenir le clic ne charge pas : le coup part au même instant.
func _test_no_held_charge() -> void:
	var f := _rider("horse", 1)
	f.weapons[0] = "sword"
	f.intent.aim = Vector3.RIGHT
	f.intent.attack = true
	f.intent.hold = true
	var charged := false
	var swung := false
	for k in 12:
		_server.sim.step()
		swung = swung or f.swing != ""
		charged = charged or f.charge >= 0.0
	_check(swung and not charged and f.swing == "", "charge en selle : %s, %.2f" % [f.swing, f.charge])


## Monture tuée : le cavalier tombe et vacille. Cavalier mort : la monture reste.
func _test_fall() -> void:
	var f := _rider("horse")
	var horse := f.mount
	horse.hp = 1.0
	var foe := _server.sim.fighters[1]
	foe.weapons[0] = "sword"
	_put(foe, Vector2(0, 1.7))
	foe.intent.aim = Vector3(0, -0.6, -1).normalized()
	foe.intent.attack = true
	_run_for(0.5)
	_check(not horse.alive and f.mount == null and f.stagger_left > 0.0 and f.lift == 0.0, "pas de chute")
	f = _rider("horse")
	horse = f.mount
	_server.sim.alive_count = 5
	f.hp = 0.0
	_server.sim._die(f, 0, "mist")
	_check(f.mount == null and horse.rider == 0 and horse.alive, "la monture d'un mort est perdue")


## Ni maison, ni mer.
func _test_refusals() -> void:
	var f := _rider("horse")
	var horse: Creature = f.mount
	var home: Dictionary = _server.sim.ground.homes.list[0]
	var inside: Vector3 = home.xf.origin
	f.pos = _at(Vector2(inside.x, inside.z))
	var left := horse.pos
	_server.sim.step()
	_check(f.mount == null and horse.pos.distance_to(left) < 0.01, "à cheval dans une maison")
	horse.pos = f.pos
	_server.sim.population.moved(horse)
	_check(Riding.available(_server.sim, f) == null, "monture proposée à travers un mur")
	f.intent.mount = true
	_server.sim.step()
	_check(f.mount == null, "monté dans une maison")
	f = _rider("horse")
	f.pos = Vector3(IslandData.HALF - 10.0, Player.SWIM_Y, 0)
	_server.sim.step()
	_check(f.mount == null, "à cheval dans la mer")


func _test_ride_messages() -> void:
	var f := _rider("pony")
	var foe := _server.sim.fighters[1]
	_put(foe, Vector2(10, 0))
	_server.take_messages(1)
	_server.take_messages(2)
	_run_for(0.2)
	var mine := MatchClient.new()
	mine.my_id = 1
	for m in _server.take_messages(1):
		if m.k == "snap":
			mine._read(m)
	_check(mine.me.mount == "pony" and mine.me.mount_hp == f.mount.hp, "monture absente de « me »")
	_check(not f.pos in mine.bodies() and foe.pos in mine.bodies(), "ma monture me gêne")
	_check(mine.me.mount_near == "", "monture occupée proposée")
	var theirs := MatchClient.new()
	theirs.my_id = 2
	for m in _server.take_messages(2):
		if m.k == "snap":
			theirs._read(m)
	_check(theirs.fighters[1].mount == "pony", "cavalier vu à pied")
	f.mount.rider = 0
	_server.receive(1, {"k": "act", "a": "mount", "v": 0})
	_check(f.intent.mount, "demande de monter ignorée")


## Un bot prend la monture voisine pour un long trajet, puis met pied à terre pour se battre.
func _test_bot() -> void:
	var f := _arena(0)
	_server.sim.fighters[1].human = true # immobile, au loin
	f.awake = true
	_put(f, Vector2.ZERO)
	f.weapons[0] = "sword"
	for id: int in _server.sim.loot.keys():
		_server.sim.remove_loot(id)
	var horse := _spawn("horse", Vector2(12, 0))
	var from := f.pos
	_server.tick()
	for index in _data.villages.size(): # plus de village à voir : il part vers le centre
		_server.bots.brains[f.id]._visited[index] = true
	for k in 200:
		_server.tick()
		if f.mount != null:
			break
	_check(f.mount == horse, "le bot ignore le cheval")
	_run_for(5.0)
	_check(f.pos.distance_to(from) > 30.0, "le bot n'avance pas à cheval (%.0f m)" % f.pos.distance_to(from))
	# Après une longue chevauchée, il remonte sur le cheval qu'il vient de quitter.
	_run_for(12.0)
	if f.mount != null and f.pos.length() > 200.0:
		f.intent.mount = true
		_run_for(6.0)
		_check(f.mount != null, "le bot abandonne son cheval")
	var foe := _server.sim.fighters[1]
	foe.pos = _at(Vector2(f.pos.x + 5.0, f.pos.z))
	foe.hp = 1000.0
	_run_for(3.0)
	_check(f.mount == null, "le bot se bat en selle")
