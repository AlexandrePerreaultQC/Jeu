extends SceneTree
## Serveur et deux clients ENet dans un seul processus.
## godot --headless --path . -s tests/net_test.gd -- --seed=1 --match=3 --port=7791

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const EnetHost := preload("res://src/net/enet_host.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const Wire := preload("res://src/net/wire.gd")
const SnapshotPace := preload("res://src/net/snapshot_pace.gd")
const BowGuess := preload("res://src/net/bow_guess.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const LINE_Z := 35.0 ## bande dégagée de la cour du château

var _errors := ErrorCounter.new()
var _island_seed := 1
var _match_seed := 3
var _port := 7791
var _failures := 0
var _checks := 0
var _started := false

var _host := EnetHost.new()
var _server: MatchServer
var _links: Array[EnetLink] = []
var _clients: Array[MatchClient] = []


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	_run()
	return false


func _check(ok: bool, message: String) -> bool:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC île %d partie %d : %s" % [_island_seed, _match_seed, message])
	return ok


func _finish() -> void:
	for link in _links:
		link.close()
	_host.close()
	print("RÉSUMÉ : île %d, partie %d, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_island_seed, _match_seed, _checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


## Attend (au plus 5 s) que la condition soit vraie, en faisant tourner le réseau.
func _wait(condition: Callable, game := false) -> bool:
	var end := Time.get_ticks_msec() + 5000
	while Time.get_ticks_msec() < end:
		_pump(game)
		if condition.call():
			return true
		OS.delay_msec(5)
	return false


func _pump(game: bool) -> void:
	_host.poll()
	if game:
		_server.tick()
		_host.flush()
	for client in _clients:
		client.update(0.05)


func _ticks(count: int) -> void:
	for k in count:
		_pump(true)
		OS.delay_msec(2)


## Un gros instantané coupé se recolle dans le désordre ; un morceau perdu ne bloque pas le suivant.
func _check_pieces() -> void:
	var big := Crypto.new().generate_random_bytes(NetRules.PIECE_BYTES * 2 + 300)
	var pieces := Wire.Pieces.new()
	var cut := Wire.cut(big, 1)
	_check(cut.size() == 3, "%d morceaux au lieu de 3" % cut.size())
	_check(pieces.take(cut[2]).is_empty() and pieces.take(cut[0]).is_empty()
			and pieces.take(cut[1]) == big, "morceaux mal recollés")
	pieces.take(Wire.cut(big, 2)[0]) # la suite de celui-ci est perdue
	var next := Wire.cut(big, 3)
	_check(pieces.take(next[0]).is_empty() and pieces.take(Wire.cut(big, 2)[1]).is_empty()
			and pieces.take(next[1]).is_empty() and pieces.take(next[2]) == big,
			"une perte bloque l'instantané suivant")
	var other := Wire.cut(big, 4)
	pieces.take(other[0])
	var liar := other[1].duplicate()
	liar.encode_u16(10, 2) # le même instantané, annoncé en deux morceaux
	_check(pieces.take(liar).is_empty() and pieces.take(other[1]).is_empty()
			and pieces.take(other[2]) == big, "nombre de morceaux changé en route accepté")
	var small := PackedByteArray([1, 2, 3])
	_check(pieces.take(Wire.cut(small, 5)[0]) == small, "petit instantané abîmé")


## Le retard d'affichage reste court sur une ligne calme et couvre la gigue d'une mauvaise.
func _check_pace() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for jitter: float in [0.0, 0.03]:
		var pace := SnapshotPace.new(0.15)
		var worst := 0.0
		for k in range(1, 400):
			var arrival := rng.randf() * jitter
			pace.advance(arrival)
			pace.arrived(k * Rules.TICK)
			if k > 40:
				worst = maxf(worst, absf(pace.late - arrival))
			pace.advance(Rules.TICK - arrival)
		_check(worst < 0.01, "gigue mal mesurée : %.3f s d'écart" % worst)
		_check(pace.delay >= Rules.TICK * 2.0 + jitter * 0.9 and pace.delay < 0.18,
				"retard d'affichage de %.3f s" % pace.delay)


## L'arc montré d'avance : tension au clic, tir au relâchement, et le serveur garde le dernier mot.
func _check_bow() -> void:
	var me := {"alive": true, "weapons": ["bow", "sword"], "slot": 0, "arrows": 3, "stamina": 100.0,
			"cooldown": 0.0, "recover": 0.0, "windup": 0.0, "stagger": 0.0, "roll_left": 0.0, "draw": -1.0}
	var bow := BowGuess.new()
	bow.step(0.05, me, true, 1.0)
	_check(bow.draw == 0.0, "la tension attend le serveur")
	for k in 12:
		me.draw = maxf(k * 0.05 - 0.2, -1.0) if k > 3 else -1.0
		bow.step(0.05, me, true, 1.0)
	var power := bow.step(0.05, me, false, 1.0)
	_check(absf(power - Rules.draw_power(0.6)) < 0.01 and bow.draw < 0.0, "tir au relâchement : %.2f" % power)
	bow.step(0.05, me, true, 1.0) # le serveur le dit encore bandé, et le délai court toujours
	_check(bow.draw < 0.0, "un second arc bandé pendant le délai")
	_check(bow.answered(false) and bow.answered(true) and not bow.answered(true), "tir annoncé mal reconnu")
	bow = BowGuess.new() # l'annonce du tir devance l'instantané : l'arc y est encore bandé
	me.draw = -1.0
	bow.step(0.05, me, true, 1.0)
	me.draw = 1.2
	for k in 25:
		bow.step(0.05, me, true, 2.0)
	_check(bow.step(0.05, me, false, 2.0) >= 0.0 and bow.answered(true, 2.1), "tir non montré")
	for k in 4:
		_check(bow.step(0.05, me, false, 2.0) < 0.0 and bow.draw < 0.0, "second tir fantôme")
	bow = BowGuess.new()
	bow.answered(true, 2.1)
	me.cooldown = 0.5
	bow.step(0.05, me, true, 2.0)
	_check(bow.draw < 0.0, "un état d'avant le tir rebande l'arc")
	bow.step(0.05, me, true, 2.15)
	_check(bow.draw >= 0.0, "un arc bandé après le tir n'est pas montré")
	me.cooldown = 0.0
	bow = BowGuess.new()
	me.draw = -1.0
	for k in int(NetRules.GUESS_SECONDS / 0.05) + 3: # jamais confirmé
		bow.step(0.05, me, true, 1.0)
	_check(bow.draw < 0.0 and bow.step(0.05, me, false, 1.0) < 0.0, "tension gardée sans l'accord du serveur")
	bow = BowGuess.new()
	bow.step(0.05, me, true, 1.0)
	me.draw = 0.05
	bow.step(0.05, me, true, 1.0)
	me.draw = -1.0 # abaissé par le serveur : vacillement, souffle…
	bow.step(0.05, me, true, 1.0)
	_check(bow.draw < 0.0 and bow.step(0.05, me, false, 1.0) < 0.0, "un arc abaissé par le serveur tire quand même")
	for key: String in ["arrows", "stamina"]:
		var poor := me.duplicate()
		poor[key] = 0
		bow = BowGuess.new()
		bow.step(0.05, poor, true, 1.0)
		_check(bow.draw < 0.0, "tension montrée sans « %s »" % key)


func _run() -> void:
	_check_pieces()
	_check_pace()
	_check_bow()
	OS.add_logger(_errors)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			_island_seed = arg.substr(7).to_int()
		elif arg.begins_with("--match="):
			_match_seed = arg.substr(8).to_int()
		elif arg.begins_with("--port="):
			_port = arg.substr(7).to_int()
	var data := IslandGenerator.generate(_island_seed)
	if not _check(_host.listen(_port, 2) == OK, "écoute impossible sur le port %d" % _port):
		_finish()
		return
	for k in 2:
		var link := EnetLink.new()
		_check(link.connect_to("127.0.0.1", _port) == OK, "connexion impossible")
		var client := MatchClient.new()
		client.setup(link, data)
		_links.append(link)
		_clients.append(client)
		_check(_wait(func() -> bool: return _host.humans() == k + 1 and link.is_open()),
				"le client %d ne se connecte pas" % (k + 1))

	_server = MatchServer.new()
	_server.start(data, _match_seed, _host.humans())
	# L'outil d'images remplit « mon état » à la main : rien ne doit lui manquer.
	var fake: Dictionary = load("res://tools/capture_match.gd").fake_me()
	for key: String in _server._snapshot(_server.sim.fighters[0]).me:
		_check(fake.has(key), "capture_match : « %s » manque à l'état factice" % key)
	_host.begin(_server)
	_host.flush()
	var a := _clients[0]
	var b := _clients[1]
	if not _check(_wait(func() -> bool: return a.fix_pos != null and b.fix_pos != null), "pas d'accueil"):
		_finish()
		return
	var sim := _server.sim
	_check(a.my_id == 1 and b.my_id == 2 and a.island_seed == _island_seed
			and a.match_seed == _match_seed, "accueil : %d et %d, île %d" % [a.my_id, b.my_id, a.island_seed])
	_check(a.fix_pos == sim.fighters[0].pos, "position de départ non reçue")

	# Une troisième connexion, partie commencée, est refusée.
	var late := EnetLink.new()
	late.connect_to("127.0.0.1", _port)
	_check(_wait(func() -> bool:
			late.poll()
			return late.failed), "arrivée tardive acceptée")

	# Mouvement : le serveur suit la position proposée.
	var start: Vector3 = a.fix_pos
	var toward := Vector3(-start.x, 0.0, -start.z).normalized()
	var goal := start + toward * 0.6
	goal.y = sim.ground.ground_y(goal.x, goal.z)
	a.send_move(toward, false, toward, false, goal)
	_check(_wait(func() -> bool: return sim.fighters[0].pos.distance_to(goal) < 0.01, true),
			"mouvement non appliqué : %s au lieu de %s" % [sim.fighters[0].pos, goal])
	a.send_move(toward, true, toward, false, goal + toward * 30.0)
	a.fix_pos = null
	_check(_wait(func() -> bool: return a.fix_pos != null, true)
			and sim.fighters[0].pos.distance_to(goal) < 0.01, "saut de 30 m non corrigé")

	# Coup reçu : les deux joueurs face à face dans la cour, après la trêve.
	sim.tick = 400
	sim.time = 400 * Rules.TICK
	var fa := sim.fighters[0]
	var fb := sim.fighters[1]
	fa.pos = Vector3(30.0, sim.ground.ground_y(30, LINE_Z), LINE_Z)
	fb.pos = Vector3(31.2, sim.ground.ground_y(31.2, LINE_Z), LINE_Z)
	fb.heading = PI * 0.5 # vers l'autre : le cap de sa plage de départ dépend de l'île
	fa.weapons = ["sword", ""]
	var hurt := [0.0]
	var swings := [0]
	var mine := [a.my_id, b.my_id] # les lambdas ne retiennent pas les clients
	b.fighter_hurt.connect(func(id: int, by: int, amount: float) -> void:
			if id == mine[1] and by == mine[0]:
				hurt[0] += amount)
	b.fighter_attacked.connect(func(id: int, _weapon: String) -> void:
			swings[0] += int(id == mine[0]))
	a.send_move(Vector3.ZERO, false, Vector3.RIGHT, true, fa.pos)
	_ticks(2)
	a.send_move(Vector3.ZERO, false, Vector3.RIGHT, false, fa.pos) # un clic : tenir chargerait
	_wait(func() -> bool: return hurt[0] > 0.0, true)
	_ticks(20)
	_check(hurt[0] == 28.0 and swings[0] == 1, "coup reçu : %.0f dégâts, %d attaque(s) vue(s)" % [hurt[0], swings[0]])
	_check(_wait(func() -> bool: return b.me.hp == 72.0 and b.fighters.has(a.my_id), true),
			"l'instantané de la victime : %.0f PV" % b.me.hp)

	# Coup chargé : le serveur mesure la tenue et la montre à l'autre joueur.
	_ticks(30)
	fa.stamina = Rules.MAX_STAMINA
	fb.hp = Rules.MAX_HP
	hurt[0] = 0.0
	a.send_move(Vector3.ZERO, false, Vector3.RIGHT, true, fa.pos)
	var seen := func() -> bool:
		var other: Dictionary = b.fighters.get(mine[0], {})
		return float(other.get("charge", -1.0)) >= float(Rules.CHARGE.full)
	_check(_wait(seen, true), "la charge de l'autre n'est pas vue")
	a.send_move(Vector3.ZERO, false, Vector3.RIGHT, false, fa.pos)
	_wait(func() -> bool: return hurt[0] > 0.0, true)
	_check(is_equal_approx(hurt[0], 28.0 * Rules.CHARGE.damage), "coup chargé : %.0f" % hurt[0])

	# Geste : changement d'arme.
	a.send_action("slot", 1)
	_check(_wait(func() -> bool: return fa.active_slot == 1 and a.me.slot == 1, true), "changement d'arme")

	_test_combat(fa, fb)
	_test_bow(fa)

	# Messages invalides : rien ne bouge, rien ne plante.
	var before := [fa.pos, fa.active_slot, fa.intent.move_dir, fa.intent.attack, fa.intent.pickup]
	for msg: Dictionary in [{}, {"k": 3}, {"k": "move"}, {"k": "act", "a": "slot", "v": 7},
			{"k": "act", "a": "slot", "v": "0"}, {"k": "act", "a": "triche", "v": 0},
			{"k": "move", "dir": "nord", "run": true, "aim": Vector3.FORWARD, "attack": true, "pos": Vector3.ZERO},
			{"k": "move", "dir": Vector3(NAN, 0, 0), "run": true, "aim": Vector3.FORWARD, "attack": true, "pos": fa.pos},
			{"k": "move", "dir": Vector3.RIGHT, "run": true, "aim": Vector3.ZERO, "attack": true, "pos": fa.pos},
			{"k": "welcome", "id": 2}, {"k": "act", "a": "roll", "v": 360, "n": 99},
			{"k": "act", "a": "roll", "v": -1, "n": 99},
			{"k": "act", "a": "roll", "v": 90.0, "n": 99}, {"k": "act", "a": "roll", "v": 90}, {"k": "act", "a": "roll", "v": 90, "n": 0},
			{"k": "move", "dir": Vector3.RIGHT, "run": true, "aim": Vector3.FORWARD, "attack": true,
					"pos": fa.pos, "block": 1}]:
		_links[0].send(msg)
	_ticks(20)
	_check(before == [fa.pos, fa.active_slot, fa.intent.move_dir, fa.intent.attack, fa.intent.pickup]
			and not fa.intent.block and fa.roll_left == 0.0,
			"un message invalide a eu un effet")

	# Le joueur 2 part : un bot le remplace et la partie continue.
	_links[1].close()
	_clients.remove_at(1)
	_check(_wait(func() -> bool: return not fb.human, true), "départ non remplacé par un bot")
	var tick := sim.tick
	_ticks(30)
	_check(sim.tick == tick + 30 and fa.human and _host.humans() == 1, "la partie ne continue pas")
	_finish()


## Arc bandé puis relâché par ENet ; la puissance et l'arme au dos sont transmises.
func _test_bow(fa: RefCounted) -> void:
	var a := _clients[0]
	var b := _clients[1]
	var held: Array[String] = fa.weapons.duplicate()
	var slot: int = fa.active_slot
	fa.weapons.assign(["sword", "bow"])
	fa.active_slot = 1
	fa.arrows = 3
	_ticks(40)
	var shots := []
	var seen := func(_arrow: int, by: int, _from: Vector3, _dir: Vector3, speed: float, _weapon: String) -> void:
		shots.append([by, speed])
	b.arrow_fired.connect(seen)
	var id := a.my_id
	# Répété comme le fait le joueur à chaque image : un envoi non fiable peut se perdre.
	_check(_wait(func() -> bool:
			a.send_move(Vector3.ZERO, false, Vector3.BACK, true, fa.pos)
			return a.me.draw > Rules.DRAW_FULL and b.fighters.has(id) and b.fighters[id].draw > Rules.DRAW_FULL,
			true), "arc bandé non transmis")
	_check(b.fighters.has(a.my_id) and b.fighters[a.my_id].stowed == "sword" and shots.is_empty(),
			"arme au dos ou tir trop tôt : %s" % [shots])
	_check(_wait(func() -> bool:
			a.send_move(Vector3.ZERO, false, Vector3.BACK, false, fa.pos)
			return not shots.is_empty(), true) and fa.arrows == 2
			and is_equal_approx(shots[0][1], Rules.WEAPONS.bow.speed), "tir au relâchement : %s" % [shots])
	_ticks(30)
	fa.weapons.assign(held)
	fa.active_slot = slot


## Garde, roulade, échange et « tired » par ENet.
func _test_combat(fa: RefCounted, fb: RefCounted) -> void:
	var sim := _server.sim
	var a := _clients[0]
	var b := _clients[1]
	var rolls := []
	var tired := [0, 0]
	b.fighter_rolled.connect(func(id: int, dir: Vector3) -> void: rolls.append([id, dir]))
	a.too_tired.connect(func() -> void: tired[0] += 1)
	b.too_tired.connect(func() -> void: tired[1] += 1)
	_ticks(30)
	var id := a.my_id
	_check(_wait(func() -> bool:
			a.send_move(Vector3.ZERO, false, Vector3.RIGHT, false, fa.pos, true)
			return fa.guard and a.me.guard and b.fighters[id].guard, true),
			"garde non levée par le réseau")
	_check(_wait(func() -> bool:
			a.send_move(Vector3.ZERO, false, Vector3.RIGHT, false, fa.pos)
			return not fa.guard and not a.me.guard, true), "garde non baissée")
	var stamina: float = fa.stamina
	a.send_action("roll", 90)
	_check(_wait(func() -> bool: return not rolls.is_empty(), true), "roulade non vue")
	_check(not rolls.is_empty() and rolls[0][0] == a.my_id
			and (rolls[0][1] as Vector3).is_equal_approx(Vector3.LEFT)
			and fa.stamina < stamina, "roulade : %s" % [rolls])
	_ticks(20)
	# Son message se perd : les positions la portent, une seule fois.
	rolls.clear()
	fa.stamina = Rules.MAX_STAMINA
	var link: RefCounted = a._link
	a._link = null
	a.send_action("roll", 180)
	a._link = link
	var still := func() -> bool:
		a.send_move(Vector3.ZERO, false, Vector3.RIGHT, false, fa.pos)
		return not rolls.is_empty()
	_check(_wait(still, true), "roulade perdue avec son message")
	for k in 30:
		still.call()
		_ticks(1)
	_check(rolls.size() == 1 and (rolls[0][1] as Vector3).is_equal_approx(Vector3.BACK),
			"roulade portée par les positions : %s" % [rolls])
	fa.stamina = Rules.MAX_STAMINA
	fa.stamina_wait = 0.0
	a.send_action("swap", 0)
	_check(_wait(func() -> bool: return fa.active_slot == 0 and a.me.slot == 0, true), "échange")
	_ticks(20)
	fa.stamina = 0.0
	fa.stamina_wait = 5.0
	a.send_action("roll", 0)
	_check(_wait(func() -> bool: return tired[0] > 0, true), "« tired » non reçu")
	_ticks(5)
	_check(tired == [1, 0] and fb.alive, "« tired » reçu : %s" % [tired])
	fa.stamina = Rules.MAX_STAMINA
	fa.stamina_wait = 0.0
	a.send_action("swap", 0)
	_check(_wait(func() -> bool: return fa.active_slot == 1 and a.me.slot == 1, true), "second échange")
