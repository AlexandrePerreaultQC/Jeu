extends SceneTree
## Une partie comme par Internet : salle chiffrée et code d'invitation, relais qui retarde,
## mélange et perd les paquets (tools/udp_relay.gd), invités avec le vrai personnage, dont un
## lent à générer son île. De la salle à la fin, puis retour. Vérifie : aucun joueur honnête
## repoussé, aucune déconnexion, coups et flèches comptés, débit montant de l'hôte.
## Court (test.sh) ; à la main, plus dur :
## godot --headless --path . -s tests/internet_test.gd -- --guests=7 --seconds=90 --delay=100 --loss=0.05

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Player := preload("res://src/player/player.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Room := preload("res://src/net/room.gd")
const RoomClient := preload("res://src/net/room_client.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const Secure := preload("res://src/net/secure.gd")
const Invite := preload("res://src/net/invite.gd")
const Relay := preload("res://tools/udp_relay.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")


## Des paquets perdus font échouer des chiffrements, que le jeu recommence : comptés à part.
class LinkErrors extends "res://tests/error_counter.gd":
	var handshake := 0

	func _log_error(function: String, file: String, line: int, code: String, rationale: String,
			editor_notify: bool, error_type: int, backtraces: Array[ScriptBacktrace]) -> void:
		if file.begins_with("modules/mbedtls") or code.begins_with("TLS handshake"):
			handshake += 1
			return
		super._log_error(function, file, line, code, rationale, editor_notify, error_type,
				backtraces)

var _errors := LinkErrors.new()
var _port := 7820
var _guests := 4
var _seconds := 20.0
var _relay := Relay.new()
var _room := Room.new()
var _seats: Array = [] ## {name, session, client, player, frozen_until, fixes, dir, turn}
var _late := 0.0
var _failures := 0
var _checks := 0
var _rng := RandomNumberGenerator.new()
var _counting := false
var _refusals := 0
var _snap_max := [0, 0] ## plus gros instantané : brut, comprimé


func _initialize() -> void:
	_run()


func _check(ok: bool, message: String) -> bool:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)
	return ok


func _retries() -> int:
	var total := 0
	for seat: Dictionary in _seats:
		if seat.link is EnetLink:
			total += seat.link.retries
	return total


func _finish() -> void:
	_relay.stop()
	for seat: Dictionary in _seats:
		seat.session.close()
	_room.close()
	print("liaisons recommencées à l'entrée : %d ; %d erreur(s) de chiffrement du moteur" % [
			_retries(), _errors.handshake])
	print("RÉSUMÉ : partie par Internet simulé, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


## Une image : l'hôte, puis chaque joueur comme le ferait main.gd.
func _frame() -> void:
	await physics_frame
	var delta := 1.0 / Engine.physics_ticks_per_second
	_room.poll()
	if _room.server != null:
		_late = minf(_late + delta, Rules.TICK * 3)
		while _late >= Rules.TICK and _room.state != Room.State.LOBBY:
			_late -= Rules.TICK
			_room.tick()
			if _counting and _room.server != null:
				for id: int in _room.server.sim.refused:
					_refusals += 1
	var now := Time.get_ticks_msec()
	for seat: Dictionary in _seats:
		if now < seat.frozen_until:
			continue
		seat.session.update()
		var client: MatchClient = seat.client
		if client == null:
			continue
		var player: Player = seat.player
		if player != null:
			var me: Dictionary = client.me
			player.controls_enabled = me.alive and client.winner_id == 0 and client.time > 0.0
			player.healing = me.heal_left > 0.0
			player.combat = me.duplicate()
			if player.controls_enabled:
				var aim: Vector3 = seat.aim if seat.aim != Vector3.ZERO \
						else (player.move_dir if player.move_dir != Vector3.ZERO else Vector3.FORWARD)
				client.send_move(player.move_dir, player.wants_run, aim, player.wants_attack,
						player.global_position, player.wants_block, player.crouching)
		client.update(delta)


func _play(seconds: float, each := Callable()) -> void:
	var end := Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end:
		if each.is_valid():
			each.call()
		await _frame()


func _until(condition: Callable, seconds: float, what: String) -> bool:
	var end := Time.get_ticks_msec() + int(seconds * 1000.0)
	while not condition.call():
		if Time.get_ticks_msec() > end:
			return _check(false, "trop long : " + what)
		await _frame()
	return true


func _seat(name: String, link: RefCounted, secret: String) -> Dictionary:
	var session := RoomClient.new(link, name, "")
	session.secret = secret
	var seat := {"name": name, "session": session, "link": link, "client": null, "player": null,
			"frozen_until": 0, "fixes": 0, "dir": Vector3.FORWARD, "turn": 0, "aim": Vector3.ZERO}
	_seats.append(seat)
	return seat


## Un joueur remuant : court jusqu'à l'essoufflement, tourne, saute, pare, roule, frappe,
## se soigne.
func _wander() -> void:
	var now := Time.get_ticks_msec()
	for seat: Dictionary in _seats:
		var player: Player = seat.player
		if now >= seat.turn:
			seat.turn = now + _rng.randi_range(700, 3000)
			seat.dir = Vector3.FORWARD.rotated(Vector3.UP, _rng.randf() * TAU)
		player.set_intent(seat.dir, _rng.randf() < 0.01, true)
		player.wants_attack = (now / 1000) % 7 == 1
		player.wants_block = (now / 1000) % 9 == 4
		if _rng.randf() < 0.004:
			player.request_roll()
		if _rng.randf() < 0.004:
			seat.client.send_action("heal", 0)


func _args() -> void:
	for arg in OS.get_cmdline_user_args():
		var value := arg.get_slice("=", 1)
		match arg.get_slice("=", 0):
			"--port": _port = value.to_int()
			"--guests": _guests = value.to_int()
			"--seconds": _seconds = value.to_float()
			"--delay": _relay.delay_ms = value.to_float()
			"--jitter": _relay.jitter_ms = value.to_float()
			"--loss": _relay.loss = value.to_float()


func _run() -> void:
	OS.add_logger(_errors)
	_args()
	_rng.seed = 11
	await process_frame
	var data := IslandGenerator.generate(1)
	var view := IslandView.new()
	root.add_child(view)
	view.build(data)

	# La salle, et les invités qui entrent par le code, à travers le relais.
	var identity := Secure.identity()
	var secret := Invite.new_secret()
	if not _check(_room.open(_port, {"secret": secret.hex_encode(), "identity": identity}) == OK
			and _relay.start({_port + 10: _port, _port + 11: _port + 1}) == OK, "ouverture"):
		_finish()
		return
	_seat("Hôte", _room.local_link(), "")
	var invite := Invite.decode(Invite.encode("127.0.0.1", _port + 10, secret, identity.print))
	for k in _guests:
		var link := EnetLink.new()
		link.connect_invite(invite)
		_seat("Ami %d" % (k + 1), link, invite.secret)
	if not await _until(func() -> bool: return _seats.all(func(s: Dictionary) -> bool:
			return s.session.players.size() == _guests + 1), 40.0, "entrée dans la salle"):
		_finish()
		return

	# Lancement ; le dernier invité met plus de 25 s à bâtir son île, dont 12 s figé.
	_seats[0].session.send({"k": "start"})
	if not await _until(func() -> bool: return _room.state == Room.State.STARTING, 10.0, "lancement"):
		_finish()
		return
	var server := MatchServer.new()
	server.start(data, 3, _room.humans(), _room.mode)
	_room.begin(server)
	if not await _until(func() -> bool: return _seats.all(func(s: Dictionary) -> bool:
			return s.session.in_match), 20.0, "accueil"):
		_finish()
		return
	for seat: Dictionary in _seats:
		var client := MatchClient.new()
		client.setup(seat.session.match_link(), data)
		seat.client = client
	if not await _until(func() -> bool: return _seats.all(func(s: Dictionary) -> bool:
			return s.client.fix_pos != null), 20.0, "positions de départ"):
		_finish()
		return
	for seat: Dictionary in _seats:
		var player := Player.new()
		player.local_control = false
		player.data = data
		root.add_child(player)
		player.place(seat.client.fix_pos + Vector3.UP * 0.3, Vector3.ZERO)
		seat.player = player
		var client: MatchClient = seat.client
		player.action_requested.connect(client.send_action)
		client.position_fixed.connect(func(pos: Vector3) -> void:
			seat.fixes += int(_counting)
			player.global_position = pos + Vector3.UP * 0.1
			player.velocity = Vector3.ZERO)
	var slow: Dictionary = _seats[-1]
	for seat: Dictionary in _seats.slice(0, -1):
		seat.session.send({"k": "ready"})
	await _play(14.0)
	# L'hôte se fige 7 s (il bâtit sa vue) pendant que le retardataire renvoie son message,
	# puis c'est lui qui se fige 6 s : 13 s sans accusé lu. Il ne doit pas être tenu pour parti.
	slow.session.send({"k": "attente"})
	var thaw := Time.get_ticks_msec() + 7000
	while Time.get_ticks_msec() < thaw:
		slow.session.update() # seul lui tourne : l'hôte ne répond pas
		OS.delay_msec(10)
	slow.frozen_until = Time.get_ticks_msec() + 6000
	await _play(7.0) # il a repris depuis une seconde : une coupure se verrait
	_check(_seats.all(func(x: Dictionary) -> bool: return not x.session.over()),
			"coupé pendant la génération de l'île")
	_check(server.sim.tick == 0, "la partie commence sans le retardataire")
	slow.session.send({"k": "ready"})
	if not await _until(func() -> bool: return _seats.all(func(s: Dictionary) -> bool:
			return s.client.time > 0.5), 10.0, "début de partie"):
		_finish()
		return

	# Chacun va son chemin : rien ne doit être refusé.
	var sim: RefCounted = server.sim
	for c in sim.population.list:
		c.alive = false
	sim.population._cells.clear()
	for f in sim.fighters.slice(_guests + 1):
		f.pos = Vector3(900.0, data.height_at(900.0, 900.0), 900.0) # les bots au loin
		f.alive = f.id == _guests + 2
	for f in sim.fighters.slice(0, _guests + 1):
		f.bandages = 5
	for f in sim.fighters.slice(0, _guests + 1):
		f.hp = 60.0 # de quoi se soigner
	# Les places dans l'ordre des combattants (les amis se présentent dans un ordre libre).
	_seats.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
			return a.client.my_id < b.client.my_id)
	_counting = true
	var start_bytes := _relay.from_host()
	var started := Time.get_ticks_msec()
	var slowed := [0, 0]
	await _play(_seconds, func() -> void:
		_wander()
		for f in sim.fighters.slice(1, _guests + 1):
			f.hp = maxf(f.hp, 45.0) # blessé parfois, jamais mort
			slowed[0] += int(f.winded)
			slowed[1] += int(f.heal_left > 0.0))
	_counting = false
	var fixes := 0
	for seat: Dictionary in _seats:
		fixes += seat.fixes
	var spread := (_relay.from_host() - start_bytes) * 8.0 / (Time.get_ticks_msec() - started)
	print("chemin : %d refus, %d replacement(s), essoufflés %d tics, en soin %d tics" % [
			_refusals, fixes, slowed[0], slowed[1]])
	_check(_refusals == 0, "%d positions honnêtes refusées" % _refusals)
	_check(slowed[0] > 0, "personne ne s'est essoufflé : le cas n'est pas éprouvé")

	await _fight(data, sim)

	# Tous au même endroit : le pire débit.
	for seat: Dictionary in _seats:
		seat.aim = Vector3.ZERO
	start_bytes = _relay.from_host()
	started = Time.get_ticks_msec()
	await _play(8.0)
	var crowded := (_relay.from_host() - start_bytes) * 8.0 / (Time.get_ticks_msec() - started)
	_snapshot_sizes(server)
	print("débit montant de l'hôte, %d invité(s) : %.0f kbit/s dispersés, %.0f kbit/s regroupés ; " % [
			_guests, spread, crowded] + "instantané le plus gros %d octets, %d comprimé ; %d paquets perdus" % [
			_snap_max[0], _snap_max[1], _relay.lost])
	_check(crowded < 250.0 * _guests, "débit trop fort : %.0f kbit/s" % crowded)

	# Victoire, puis retour à la salle : tous sont encore là.
	_check(_room.members.size() == _guests + 1, "%d membres avant la fin" % _room.members.size())
	for f in sim.fighters:
		if f.id != 2:
			f.alive = false
	sim.alive_count = 1
	await _until(func() -> bool: return _seats.all(func(s: Dictionary) -> bool:
			return s.client.winner_id == 2), 10.0, "victoire annoncée à tous")
	_room._end_left = 0.2
	await _until(func() -> bool: return _seats.all(func(s: Dictionary) -> bool:
			return not s.session.in_match and s.session.players.size() == _guests + 1), 10.0,
			"retour à la salle")
	_check(_seats.all(func(s: Dictionary) -> bool: return not s.session.over()), "un joueur a été coupé")
	_finish()


## Place les joueurs côte à côte ; l'invité 1 frappe l'invité 2, puis lui tire des flèches.
func _fight(data: IslandData, sim: RefCounted) -> void:
	var at := Vector3(0, 0, 35.0) # bande dégagée de la cour du château
	at.y = data.height_at(at.x, at.z)
	sim.gate_time = 0.0
	sim.time = maxf(sim.time, Rules.TRUCE + 1.0) # après la trêve du début
	for k in _seats.size():
		var spot := at + Vector3(-6.0 + 3.0 * k, 0, 8.0)
		if k == 1:
			spot = at
		elif k == 2:
			spot = at + Vector3(0, 0, -1.4)
		spot.y = sim.ground.ground_y(spot.x, spot.z)
		var f: RefCounted = sim.fighters[k]
		f.pos = spot
		sim._footing.erase(f.id)
		_seats[k].player.global_position = spot + Vector3.UP * 0.1
		_seats[k].player.velocity = Vector3.ZERO
		_seats[k].player.set_intent(Vector3.ZERO, false, false)
		_seats[k].player.wants_attack = false
		_seats[k].player.wants_block = false
	await _play(1.5)
	var attacker: RefCounted = sim.fighters[1]
	var target: RefCounted = sim.fighters[2]
	_seats[1].aim = Vector3.FORWARD
	var hurt := [0]
	_seats[2].client.fighter_hurt.connect(func(id: int, by: int, _amount: float) -> void:
		hurt[0] += int(id == target.id and by == attacker.id))
	for weapon: String in ["fists", "bow"]:
		if weapon == "bow":
			target.pos = at + Vector3(0, 0, -12.0)
			target.pos.y = sim.ground.ground_y(target.pos.x, target.pos.z)
			sim._footing.erase(target.id)
			_seats[2].player.global_position = target.pos + Vector3.UP * 0.1
			attacker.weapons[attacker.active_slot] = "bow"
			attacker.arrows = 20
			_seats[1].aim = (target.pos - attacker.pos).normalized() + Vector3.UP * 0.03
			await _play(1.0)
		var hits := 0
		var before: int = hurt[0]
		for shot in 6:
			target.hp = Rules.MAX_HP
			attacker.stamina = Rules.MAX_STAMINA
			var hp: float = target.hp
			_seats[1].player.wants_attack = true
			await _play(1.1 if weapon == "bow" else 0.15) # un arc se bande, puis on relâche
			_seats[1].player.wants_attack = false
			await _play(1.4)
			hits += int(target.hp < hp)
		print("%s : %d coup(s) sur 6, %d annoncé(s) à la victime" % [weapon, hits, hurt[0] - before])
		_check(hits >= 5, "%s : %d coups comptés sur 6" % [weapon, hits])
		_check(hurt[0] - before == hits, "%s : la victime n'apprend pas tous les coups" % weapon)


## Taille des instantanés des invités, tels qu'envoyés.
func _snapshot_sizes(server: MatchServer) -> void:
	for f in server.sim.fighters.slice(0, _guests + 1):
		var snap: Dictionary = server._snapshot(f)
		_snap_max[0] = maxi(_snap_max[0], var_to_bytes(snap).size())
		_snap_max[1] = maxi(_snap_max[1], preload("res://src/net/wire.gd").pack(snap).size())
