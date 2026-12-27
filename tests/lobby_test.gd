extends SceneTree
## Salle d'attente, sécurité et parties en réseau : des pairs ENet sur 127.0.0.1, dont des
## pairs hostiles, dans un seul processus.
## godot --headless --path . -s tests/lobby_test.gd -- --port=7793 [--fil]

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchServer := preload("res://src/net/match_server.gd")
const MatchClient := preload("res://src/net/match_client.gd")
## Textes complets, comme le serveur les renvoie (cosmetics.gd).
static var TEST_LOOKS := ["azur/tour/noire", "soleil/aucun/noire", "ivoire/lune/grise"].map(_whole)
const Room := preload("res://src/net/room.gd")
const RoomClient := preload("res://src/net/room_client.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const Codec := preload("res://src/net/codec.gd")
const Names := preload("res://src/net/names.gd")
const LobbyScreen := preload("res://src/ui/lobby_screen.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

var _errors := ErrorCounter.new()
var _port := 7793
var _failures := 0
var _checks := 0
var _started := false
var _data: IslandData
var _room := Room.new()
var _players: Array[RoomClient] = []  ## l'hôte d'abord
var _matches: Array = []              ## leurs MatchClient, pendant une partie


static func _whole(code: String) -> String:
	var cosmetics: GDScript = load("res://src/game/cosmetics.gd")
	return cosmetics.encode(cosmetics.decode(code))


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
		print("ÉCHEC : %s" % message)
	return ok


func _finish() -> void:
	for player in _players:
		player.close()
	_room.close()
	print("RÉSUMÉ : salle et sécurité, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _pump(game := false) -> void:
	_room.poll()
	if game:
		_room.tick()
	_room.flush()
	for player in _players:
		player.update()
	for client: MatchClient in _matches:
		client.update(0.05)


func _wait(condition: Callable, game := false) -> bool:
	var end := Time.get_ticks_msec() + 6000
	while Time.get_ticks_msec() < end:
		_pump(game)
		if condition.call():
			return true
		OS.delay_msec(3)
	return false


func _spin(count: int, game := false) -> void:
	for k in count:
		_pump(game)
		OS.delay_msec(2)


func _join(name: String) -> RoomClient:
	var link := EnetLink.new()
	link.connect_to("127.0.0.1", _port)
	var player := RoomClient.new(link, name, TEST_LOOKS[0])
	_players.append(player)
	return player


## Un pair hostile : ENet seul, il envoie les octets qu'il veut.
func _raw() -> ENetMultiplayerPeer:
	var peer := ENetMultiplayerPeer.new()
	peer.create_client("127.0.0.1", _port)
	_wait(func() -> bool:
		peer.poll()
		return peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED)
	for k in 10: # l'accusé de connexion part au poll suivant
		peer.poll()
		_pump()
		OS.delay_msec(3)
	return peer


func _put(peer: ENetMultiplayerPeer, bytes: PackedByteArray) -> void:
	if peer.get_connection_status() != MultiplayerPeer.CONNECTION_CONNECTED:
		return
	peer.set_target_peer(MultiplayerPeer.TARGET_PEER_SERVER)
	peer.transfer_mode = MultiplayerPeer.TRANSFER_MODE_RELIABLE
	peer.put_packet(bytes)


func _dropped(peer: ENetMultiplayerPeer) -> bool:
	return _wait(func() -> bool:
		if peer.get_connection_status() != MultiplayerPeer.CONNECTION_DISCONNECTED:
			peer.poll()
		while peer.get_available_packet_count() > 0:
			peer.get_packet()
		return peer.get_connection_status() == MultiplayerPeer.CONNECTION_DISCONNECTED)


func _run() -> void:
	_room.thread.threaded = "--fil" in OS.get_cmdline_user_args() # les tics sur un autre cœur
	OS.add_logger(_errors)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			_port = arg.substr(7).to_int()
	_test_names()
	_test_codec()
	_data = IslandGenerator.generate(1)
	if not _check(_room.open(_port) == OK, "écoute impossible sur le port %d" % _port):
		_finish()
		return
	_test_lobby()
	_test_hostile_lobby()
	_test_chosen_id()
	_test_profiles_and_kick()
	_test_client_checks()
	_test_match()
	_test_walls()
	_test_stall()
	_test_return_and_leave()
	_finish()


func _test_names() -> void:
	_check(Names.clean("  Zoé   d'Arc  ") == "Zoé d'Arc", "nom : %s" % Names.clean("  Zoé   d'Arc  "))
	_check(Names.clean("A\n\t\u202ELix[b]") == "ALixb", "caractères spéciaux : %s" % Names.clean("A\n\t\u202ELix[b]"))
	_check(Names.clean("x".repeat(5000)).length() == NetRules.NAME_MAX, "nom trop long")
	for bad: Variant in ["", "   ", 12, null, "Combattant 3", "Vous"]:
		_check(Names.clean(bad) == NetRules.NAME_DEFAULT, "nom refusé : %s" % [bad])
	_check(Names.clean("Alix", ["alix", "Alix 2"]) == "Alix 3", "nom en double")
	_check(LobbyScreen.parse_address("192.168.1.4") == ["192.168.1.4", NetRules.DEFAULT_PORT]
			and LobbyScreen.parse_address("pc:8000") == ["pc", 8000]
			and LobbyScreen.parse_address("a:b").is_empty() and LobbyScreen.parse_address("").is_empty(),
			"lecture des adresses")


func _test_codec() -> void:
	var good := {"k": "move", "dir": Vector3.RIGHT, "run": true, "n": 3, "big": 1 << 40, "f": 0.5,
			"s": "éléphant"}
	_check(Codec.read(var_to_bytes(good)) == good, "message valable refusé")
	var bad: Array[PackedByteArray] = [PackedByteArray(), "abcdefgh".to_ascii_buffer(),
			var_to_bytes(5), var_to_bytes({}), var_to_bytes({1: 2}), var_to_bytes({"a": [1]}),
			var_to_bytes({"a": {"b": 1}}), var_to_bytes({"a": null}), var_to_bytes({"a": "x".repeat(500)}),
			var_to_bytes({"a": PackedByteArray([1])}), var_to_bytes_with_objects({"a": RefCounted.new()}),
			var_to_bytes(good).slice(0, 40), var_to_bytes(good) + PackedByteArray([0, 0, 0, 0])]
	var broken := var_to_bytes({"a": "bb"})
	broken[broken.size() - 4] = 0xFF # UTF-8 invalide
	bad.append(broken)
	for k in bad.size():
		_check(Codec.read(bad[k]).is_empty(), "message %d accepté" % k)
	# Du bruit, et un bon message abîmé : jamais d'erreur du moteur.
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var base := var_to_bytes(good)
	for k in 4000:
		var bytes := base.duplicate()
		for j in rng.randi_range(1, 6):
			bytes[rng.randi_range(8 if k % 2 == 0 else 0, bytes.size() - 1)] = rng.randi_range(0, 255)
		Codec.read(bytes)
	_check(_errors.count == 0, "le décodage d'octets abîmés fait des erreurs : %d" % _errors.count)


func _test_lobby() -> void:
	var host := RoomClient.new(_room.local_link(), "Hôtesse", "")
	# « hôte » est réservé au début d'un nom seulement.
	host.set_profile("Alix", _whole("grenat/croix/noire"))
	_players.append(host)
	var bob := _join("Alix")
	var zoe := _join("Zoé\u0007")
	_check(_wait(func() -> bool: return (_room.members.size() == 3 and zoe.players.size() == 3)),
			"salle : %d membre(s)" % _room.members.size())
	var names := zoe.players.map(func(p: Dictionary) -> String: return p.name)
	_check(names == ["Alix", "Alix 2", "Zoé"] and zoe.me == 2 and host.me == 0, "noms : %s" % [names])
	_check(zoe.players[1].look == TEST_LOOKS[0], "apparence : %s" % zoe.players[1].look)
	bob.send({"k": "mode", "v": "duo"}) # un invité ne décide rien
	bob.send({"k": "start"})
	_spin(30)
	_check(_room.mode == "solo" and _room.state == Room.State.LOBBY, "un invité a changé la salle")
	host.send({"k": "mode", "v": "triche"})
	host.send({"k": "mode", "v": "duo"})
	_check(_wait(func() -> bool: return bob.mode == "duo" and _room.mode == "duo"), "mode duo non transmis")


## Un numéro de pair négatif choisi par le client : coupé à l'arrivée.
func _test_chosen_id() -> void:
	var before := _room.members.size()
	var odd := ENetConnection.new()
	odd.create_host(1)
	odd.connect_to_host("127.0.0.1", _port, 0, -5)
	var seen := {"cut": false}
	_check(_wait(func() -> bool:
		if odd.service()[0] == ENetConnection.EVENT_DISCONNECT:
			seen.cut = true
		return seen.cut), "un numéro de pair négatif n'est pas coupé")
	_check(_room.members.size() == before, "le pair négatif a changé la salle")
	odd.destroy()


func _test_hostile_lobby() -> void:
	var before := _errors.count
	# Muet : expulsé au bout du délai (horloge avancée à la main).
	var mute := _raw()
	_spin(10)
	var later := Time.get_ticks_msec() + NetRules.HELLO_MS + 100
	_room.poll(later)
	_check(_dropped(mute), "un pair muet n'est pas expulsé")
	# Bruit, objets, paquets énormes : expulsé.
	var noisy := _raw()
	for k in 40:
		_put(noisy, var_to_bytes_with_objects({"k": "hello", "o": RefCounted.new()}))
		_put(noisy, "bruit du tout".to_ascii_buffer())
		_put(noisy, var_to_bytes({"k": "hello", "name": "x".repeat(3000)}))
	var big := PackedByteArray()
	big.resize(300000)
	_put(noisy, big)
	_check(_dropped(noisy), "un pair bruyant n'est pas expulsé")
	# Déluge de messages valables avant et après s'être présenté.
	var flood := _raw()
	_put(flood, var_to_bytes({"k": "hello", "v": NetRules.PROTOCOL, "name": "Flot", "look": ""}))
	_wait(func() -> bool: return _room.members.size() == 4)
	var start := Time.get_ticks_msec()
	for k in 3000:
		_put(flood, var_to_bytes({"k": "hello", "v": NetRules.PROTOCOL, "name": "Flot%d" % (k % 7), "look": ""}))
		if k % 300 == 0:
			_pump()
	_check(_dropped(flood), "un déluge n'est pas expulsé")
	_check(Time.get_ticks_msec() - start < 8000, "le serveur a été bloqué par le déluge")
	_check(_wait(func() -> bool: return (_room.members.size() == 3 and _players[1].players.size() == 3)),
			"l'expulsé reste dans la salle")
	# Types faux dans la salle : rien ne bouge.
	var wrong := _raw()
	for msg: Dictionary in [{"k": "hello"}, {"k": "hello", "v": "1", "name": "a"},
			{"k": "hello", "v": 1, "name": 4}, {"k": 9}, {"k": "start"}, {"k": "move"}]:
		_put(wrong, var_to_bytes(msg))
	_spin(30)
	_check(_room.members.size() == 3 and _room.state == Room.State.LOBBY, "types faux acceptés")
	wrong.close()
	# Mauvaise version : refus expliqué.
	var old := _raw()
	_put(old, var_to_bytes({"k": "hello", "v": 999, "name": "Vieux", "look": ""}))
	_check(_dropped(old), "version différente acceptée")
	_check(_room.members.size() == 3, "version différente dans la salle")
	_check(_errors.count == before, "les pairs hostiles provoquent %d erreur(s)" % (_errors.count - before))
	# Nombre de connexions limité : au-delà, rien ne passe.
	var many: Array[ENetMultiplayerPeer] = []
	for k in NetRules.PER_ADDRESS + 4:
		var peer := ENetMultiplayerPeer.new()
		peer.create_client("127.0.0.1", _port)
		many.append(peer)
		for j in 6:
			_pump()
			for other in many:
				if other.get_connection_status() != MultiplayerPeer.CONNECTION_DISCONNECTED:
					other.poll()
			OS.delay_msec(2)
	_spin(20)
	_check(_room._gates.size() <= NetRules.PER_ADDRESS, "%d connexions d'une adresse" % _room._gates.size())
	for peer in many:
		peer.close()
	_check(_wait(func() -> bool: return _room._gates.size() == 2), "connexions non libérées : %d" % _room._gates.size())


## Changements de nom en rafale : un par seconde au plus, annonces groupées, dernier
## choix gardé ; puis l'hôte retire un joueur.
func _test_profiles_and_kick() -> void:
	var host := _players[0]
	var zoe := _players[2]
	var renamer := _join("Ren")
	var other := _join("Autre")
	_check(_wait(func() -> bool: return host.players.size() == 5), "arrivées")
	var seen := [0]
	var count := func() -> void: seen[0] += 1
	host.lobby_changed.connect(count)
	var start := Time.get_ticks_msec()
	var k := 0
	while Time.get_ticks_msec() - start < 700:
		k += 1
		renamer.set_profile("N%d" % (k % 2), "")
		_pump()
		OS.delay_msec(20)
	renamer.set_profile("Dernier", "")
	_check(seen[0] <= 2, "%d annonces pour des changements de nom en rafale" % seen[0])
	_check(_wait(func() -> bool: return host.players[3].name == "Dernier"), "dernier nom perdu")
	host.lobby_changed.disconnect(count)
	# Les boutons de l'écran restent les mêmes d'une annonce à l'autre.
	var screen := LobbyScreen.new()
	root.add_child(screen)
	screen.show_room(host.players, 0, "solo", _port)
	var buttons := screen.find_children("*", "Button", true, false)
	screen.show_room(host.players.slice(0, 4), 0, "duo", _port)
	screen.show_room(host.players, 0, "solo", _port)
	var after := screen.find_children("*", "Button", true, false)
	_check(buttons.slice(0, 3).all(func(b: Node) -> bool: return b in after)
			and after.filter(func(b: Button) -> bool: return b.text == "Expulser").size() == 4
			and after.any(func(b: Button) -> bool: return b.text == "Lancer la partie" and b in buttons),
			"boutons recréés")
	var kicked := []
	screen.kick_requested.connect(func(id: int) -> void: kicked.append(id))
	var row: Dictionary = screen._room.rows[host.players[4].id]
	row.row.get_child(2).pressed.emit()
	_check(kicked == [host.players[4].id], "bouton Expulser : %s" % [kicked])
	screen.queue_free()
	zoe.send({"k": "kick", "id": host.players[1].id}) # un invité n'expulse personne
	host.send({"k": "kick", "id": host.players[0].id}) # ni l'hôte lui-même
	_spin(20)
	_check(_room.members.size() == 5, "expulsion non permise : %d membres" % _room.members.size())
	host.send({"k": "kick", "id": host.players[4].id})
	_check(_wait(func() -> bool: return other.refused == "kicked" and host.players.size() == 4),
			"expulsion : « %s »" % other.refused)
	_players.erase(other)
	other.close()
	_test_expelled()
	# Deux départs dans la même image : aucun envoi à un pair déjà coupé.
	var late := _join("Aussi")
	_check(_wait(func() -> bool: return host.players.size() == 5), "arrivée")
	late.close()
	renamer.close()
	_players.erase(late)
	_players.erase(renamer)
	OS.delay_msec(50)
	_check(_wait(func() -> bool: return host.players.size() == 3) and _errors.count == 0,
			"départs groupés : %d erreur(s)" % _errors.count)


## L'expulsé ne revient pas avec la même adresse ; il faut une adresse de la machine autre
## que la boucle locale (celle de l'hôte n'est jamais exclue).
func _test_expelled() -> void:
	var here := ""
	for a: String in IP.get_local_addresses():
		if a.count(".") == 3 and not a.begins_with("127."):
			here = a
	if here == "":
		print("Exclusion non essayée : pas d'autre adresse que la boucle locale.")
		return
	var host := _players[0]
	var join := func(name: String) -> RefCounted:
		var link := EnetLink.new()
		link.connect_to(here, _port)
		var player := RoomClient.new(link, name, "")
		_players.append(player)
		return player
	_spin(20) # le départ précédent est vu
	var before: int = _room.members.size()
	var bad: RefCounted = join.call("Intrus")
	_check(_wait(func() -> bool: return host.players.size() == before + 1), "arrivée par " + here)
	host.send({"k": "kick", "id": host.players[-1].id})
	_check(_wait(func() -> bool: return bad.refused == "kicked"), "intrus non expulsé")
	var again: RefCounted = join.call("Autre nom")
	_check(_wait(func() -> bool: return again.refused == "kicked")
			and _room.members.size() == before, "expulsé revenu : « %s »" % again.refused)
	for p: RefCounted in [bad, again]:
		_players.erase(p)
		p.close()


## Ce que dit un hôte trafiqué : place hors liste, mode inconnu ; et l'ancienne partie se tait.
func _test_client_checks() -> void:
	var guest := RoomClient.new(_room.HostLink.new(), "x", "")
	for you: int in [-1, 1, 999999]:
		guest._read({"k": "lobby", "ids": [1], "names": ["a"], "looks": [""], "you": you, "mode": "solo"})
	_check(guest.players.is_empty(), "place hors liste acceptée")
	guest._read({"k": "welcome", "id": 1, "seed": 1, "match_seed": 1, "mode": "triche"})
	var link := guest.match_link()
	var client := MatchClient.new()
	client.setup(link, null)
	client.update(0.0)
	_check(client.mode == Rules.DEFAULT_MODE and client.my_id == 1, "mode inconnu : %s" % client.mode)
	guest._read({"k": "welcome", "id": 2, "seed": 2, "match_seed": 2, "mode": "solo"})
	client.update(0.0)
	_check(client.my_id == 1 and link.poll().is_empty() and guest.poll().size() == 1,
			"l'ancienne partie lit le nouvel accueil")


## Après un gel de l'hôte en partie, le temps perdu est rendu aux joueurs.
func _test_stall() -> void:
	var sim: RefCounted = _room.server.sim
	sim._grace.clear()
	_room.poll(Time.get_ticks_msec() + 2000)
	_check(sim._grace.size() == 3 and sim._grace[2] > 10.0, "gel non rendu : %s" % sim._grace)
	sim._grace.clear()
	_room.poll()


func _start_match() -> bool:
	_players[0].send({"k": "start"})
	_check(_room.state == Room.State.STARTING and _room.humans() == _players.size(), "lancement")
	var server := MatchServer.new()
	server.start(_data, 3, _room.humans(), _room.mode)
	_room.begin(server)
	_matches.clear()
	if not _check(_wait(func() -> bool: return _players.all(
			func(p: RoomClient) -> bool: return p.in_match)), "accueil non reçu"):
		return false
	for player in _players:
		var client := MatchClient.new()
		client.setup(player, _data)
		client.my_look = TEST_LOOKS[_matches.size() % TEST_LOOKS.size()]
		_matches.append(client)
	return _check(_wait(func() -> bool: return _matches.all(
			func(c: MatchClient) -> bool: return c.fix_pos != null and c.names.size() == _players.size())),
			"positions ou noms non reçus")


func _test_match() -> void:
	if not _start_match():
		return
	var sim: RefCounted = _room.server.sim
	_check(_matches[0].my_id == 1 and _matches[1].my_id == 2 and _matches[2].my_id == 3
			and _matches[2].mode == "duo" and _matches[1].is_ally(1), "numéros et équipes")
	_check(_matches[2].title(2) == "Alix 2", "nom en partie : %s" % _matches[2].title(2))
	_spin(20, true)
	_check(sim.tick == 0, "la partie commence avant que tous soient prêts")
	# Chaque joueur voit la tenue choisie par les autres.
	for client: MatchClient in _matches:
		for k in _matches.size():
			_check(client.looks.get(k + 1, "") == _matches[k].my_look,
					"le joueur %d ne voit pas la tenue du joueur %d" % [client.my_id, k + 1])
	for player in _players:
		player.send({"k": "ready"})
	_check(_wait(func() -> bool: return sim.tick > 5, true), "la partie ne commence pas")
	# Arrivée pendant la partie : refus expliqué.
	var late := _join("Tard")
	_check(_wait(func() -> bool: return late.refused == "running", true), "arrivée tardive : « %s »" % late.refused)
	_players.erase(late)
	late.close()
	# Messages hostiles d'un joueur en partie : ignorés, puis expulsion au déluge.
	var f: RefCounted = sim.fighters[1]
	var at: Vector3 = f.pos
	for msg: Dictionary in [{"k": "move", "dir": Vector3(NAN, 0, 0), "run": true, "aim": Vector3.FORWARD,
			"attack": true, "pos": at}, {"k": "move", "dir": Vector3.ZERO, "run": false,
			"aim": Vector3.FORWARD, "attack": false, "pos": Vector3(INF, 0, 0)},
			{"k": "move", "dir": Vector3.ZERO, "run": false, "aim": Vector3.FORWARD, "attack": false,
			"pos": Vector3(1e30, 0, 1e30)}, {"k": "move", "dir": Vector3.ZERO, "run": false,
			"aim": Vector3.FORWARD, "attack": false, "pos": at + Vector3(400, 0, 0)},
			{"k": "act", "a": "drop", "v": 9999999}, {"k": "watch", "v": 0}, {"k": "start"}]:
		_players[1].send(msg)
	_spin(20, true)
	_check(f.pos.distance_to(at) < 0.01 and f.alive, "position hostile acceptée : %s" % f.pos)


## Positions proposées à travers un mur, une porte close, ou vers le ciel.
func _test_walls() -> void:
	var sim: RefCounted = _room.server.sim
	var f: RefCounted = sim.fighters[0]
	var kept: Vector3 = f.pos
	var tried := 0
	var passed := 0
	for b: Dictionary in _data.buildings:
		if tried >= 30:
			break
		if b.kind != "house":
			continue
		# Du fond (sans porte) vers l'intérieur.
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		for side: Vector3 in [Vector3(b.size.x * 0.5 + 0.5, 0, 0), Vector3(-b.size.x * 0.5 - 0.5, 0, 0)]:
			var out: Vector3 = xf * side
			var inside: Vector3 = xf * (side * ((b.size.x * 0.5 - 0.7) / absf(side.x)))
			out.y = sim.ground.ground_y(out.x, out.z)
			inside.y = sim.ground.ground_y(inside.x, inside.z)
			if not sim.ground.is_free(out.x, out.z):
				continue
			tried += 1
			f.pos = out
			sim._budget[f.id] = 5.0
			sim._footing.erase(f.id)
			sim._apply_claim(f, inside)
			passed += int(f.pos.distance_to(inside) < 0.01)
	_check(tried >= 10 and passed == 0, "à travers un mur de maison : %d sur %d" % [passed, tried])
	# La porte close elle-même, battants au fond de l'arche : ni par dedans ni par dehors.
	for b: Dictionary in _data.buildings:
		if b.kind != "castle_gate":
			continue
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		for ends: Array in [[2.4, 0.9], [0.9, 2.4]]:
			var from: Vector3 = xf * Vector3(0.5, 0, ends[0])
			var to: Vector3 = xf * Vector3(0.5, 0, ends[1])
			from.y = sim.ground.ground_y(from.x, from.z)
			to.y = sim.ground.ground_y(to.x, to.z)
			_check(sim._through_wall(from, to), "battants traversés en %s" % from)
	# La porte close du château (z positif ou négatif, x = 0) : de dehors vers dedans.
	var half := IslandData.CASTLE_HALF
	for side: Vector2 in [Vector2(0, 1), Vector2(0, -1), Vector2(1, 0), Vector2(-1, 0)]:
		var out := Vector3(side.x * (half + 2.4), 0, side.y * (half + 2.4))
		var into := Vector3(side.x * (half - 0.8), 0, side.y * (half - 0.8))
		out.y = sim.ground.ground_y(out.x, out.z)
		into.y = sim.ground.ground_y(into.x, into.z)
		f.pos = out
		sim._budget[f.id] = 5.0
		sim._apply_claim(f, into)
		_check(f.pos == out, "porte close traversée (%s)" % side)
	# Monter par petits pas dans le vide.
	f.pos = kept
	sim._footing.erase(f.id)
	for k in 40:
		sim._budget[f.id] = 3.0
		sim._apply_claim(f, f.pos + Vector3(0.0, 0.9, 0.0))
	_check(f.pos.y <= kept.y + 2.1, "vol par petits pas : %.1f m" % (f.pos.y - kept.y))
	# Du haut d'une tente, un vrai saut passe, mais pas davantage.
	var tents := 0
	for home: Dictionary in sim.ground.homes.list:
		for box: AABB in home.solids:
			if _data.buildings[home.index].kind != "bandit_camp" or box.end.y < 1.2 or box.end.y > 2.0:
				continue
			var middle := box.get_center()
			if home.solids.any(func(other: AABB) -> bool: return other.end.y > box.end.y and \
					Rect2(other.position.x, other.position.z, other.size.x, other.size.z).grow(0.35) \
							.has_point(Vector2(middle.x, middle.z))):
				continue # le faîte seulement : plus bas, on peut encore monter d'une marche
			tents += 1
			var top: Vector3 = home.xf * Vector3(box.get_center().x, box.end.y, box.get_center().z)
			f.pos = top
			sim._footing[f.id] = top.y - box.end.y # dernier appui connu : le sol
			sim._budget[f.id] = 3.0
			sim._apply_claim(f, top)
			for k in 40:
				sim._budget[f.id] = 3.0
				sim._apply_claim(f, f.pos + Vector3(0.0, 0.3, 0.0))
			var rise: float = f.pos.y - top.y
			_check(rise > 1.1 and rise <= 2.6, "saut depuis une tente : %.1f m" % rise)
	_check(tents > 0, "aucune tente essayée")
	f.pos = kept
	sim.refused.clear()


func _test_return_and_leave() -> void:
	var sim: RefCounted = _room.server.sim
	# Un joueur part : un bot prend sa place, les autres sont prévenus.
	var gone := []
	_matches[0].fighter_left.connect(func(id: int, who: String) -> void: gone.append([id, who]))
	_players[2].close()
	_players.remove_at(2)
	_matches.remove_at(2)
	_check(_wait(func() -> bool: return not sim.fighters[2].human and not gone.is_empty(), true)
			and gone == [[3, "Zoé"]], "départ : %s" % [gone])
	# Fin de partie, puis retour à la salle ; le gagnant y gagne la couronne.
	for other in sim.fighters:
		other.alive = other.id == 2
	sim.alive_count = 1
	sim._check_end()
	if sim.winner_id == 0:
		sim.winner_id = 2
	_room.tick()
	for k in int(NetRules.END_SECONDS / Rules.TICK) + 2:
		_room.tick()
	_matches.clear()
	_check(_wait(func() -> bool: return (_room.state == Room.State.LOBBY and not _players[1].in_match
			and _players[1].players.size() == 2)), "retour à la salle")
	if not _start_match():
		return
	_check(_room.server.sim.crown.has(2) and _room.server.sim.crown.has(1),
			"la couronne ne suit pas les deux gagnants du duo : %s" % [_room.server.sim.crown.bearers])
	for player in _players:
		player.send({"k": "ready"})
	_check(_wait(func() -> bool: return _room.server.sim.tick > 3, true), "seconde partie bloquée")
	# L'hôte s'en va.
	var guest := _players[1]
	_room.close()
	_check(_wait(func() -> bool: return guest.closed or guest.lost), "le départ de l'hôte n'est pas vu")
