extends SceneTree
## Code d'invitation, entrée dans une salle chiffrée (bon et mauvais codes, blocage) et
## ouverture du port sur la box, avec une fausse box.
## godot --headless --path . -s tests/invite_test.gd -- --port=7840

const Invite := preload("res://src/net/invite.gd")
const Secure := preload("res://src/net/secure.gd")
const Room := preload("res://src/net/room.gd")
const RoomClient := preload("res://src/net/room_client.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const PortMapper := preload("res://src/net/port_mapper.gd")
const NetRules := preload("res://src/net/net_rules.gd")

## Des erreurs de chiffrement du moteur sont attendues (mauvais certificat, coupures).
class Errors extends "res://tests/error_counter.gd":
	func _log_error(function: String, file: String, line: int, code: String, rationale: String,
			editor_notify: bool, error_type: int, backtraces: Array[ScriptBacktrace]) -> void:
		if not file.begins_with("modules/mbedtls") and not code.begins_with("TLS handshake"):
			super._log_error(function, file, line, code, rationale, editor_notify, error_type,
					backtraces)


## La box : ce qu'elle répond, et ce qu'on lui demande.
class Box extends RefCounted:
	var devices := 1
	var add_results: Array = [] ## une réponse par demande, puis 0
	var address := "93.184.216.34"
	var mapped := {}            ## port -> durée
	var delay_ms := 0

	func discover(_timeout: int) -> int:
		OS.delay_msec(delay_ms)
		return 0

	func get_device_count() -> int:
		return devices

	func get_gateway() -> Box:
		return self

	func is_valid_gateway() -> bool:
		return true

	func add_port_mapping(port: int, _inside: int, _name: String, _proto: String, lease: int) -> int:
		var result: int = add_results.pop_front() if not add_results.is_empty() else 0
		if result == 0:
			mapped[port] = lease
		return result

	func delete_port_mapping(port: int, _proto: String) -> int:
		mapped.erase(port)
		return 0

	func query_external_address() -> String:
		return address


var _errors := Errors.new()
var _port := 7840
var _failures := 0
var _checks := 0
var _room := Room.new()
var _players: Array[RoomClient] = []
var _started := false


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


func _wait(condition: Callable, seconds := 25.0) -> bool:
	var end := Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end:
		_room.poll()
		_room.flush()
		for player in _players:
			if not player.over():
				player.update()
		if condition.call():
			return true
		OS.delay_msec(3)
	return false


func _join(code: String, secret := "") -> RoomClient:
	var invite := Invite.decode(code)
	var link := EnetLink.new()
	link.connect_invite(invite)
	var player := RoomClient.new(link, "Ami", "")
	player.secret = secret if secret != "" else str(invite.secret)
	_players.append(player)
	return player


func _run() -> void:
	OS.add_logger(_errors)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--port="):
			_port = arg.substr(7).to_int()
	_test_codes()
	_test_mapper()
	_test_late_close()
	_test_room()
	_test_half_open()
	_test_beacon()
	_test_screens()
	for player in _players:
		player.close()
	_room.close()
	print("RÉSUMÉ : code d'invitation et box, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _test_codes() -> void:
	var secret := PackedByteArray([1, 2, 3, 250, 255])
	var print := PackedByteArray([9, 8, 7, 6, 5, 4, 3, 2])
	var code := Invite.encode("93.184.216.34", 7777, secret, print)
	var read := Invite.decode(code)
	_check(read.get("address") == "93.184.216.34" and read.get("port") == 7777
			and read.get("secret") == "010203faff" and read.get("print") == print, "code : %s" % [read])
	_check(code.length() == 40, "longueur du code : %s" % code)
	for letter in "ILOU":
		_check(not letter in code, "lettre ambiguë dans %s" % code)
	_check(Invite.decode(" " + code.to_lower().replace("-", " ") + "\r\n") == read,
			"code recopié en minuscules et avec des espaces")
	_check(Invite.decode(code.replace("0", "O").replace("1", "l")) == read, "O et l tapés pour 0 et 1")
	var wrong := 0
	for k in code.length():
		if code[k] != "-":
			var other := "2" if code[k] != "2" else "3"
			wrong += int(not Invite.decode(code.left(k) + other + code.substr(k + 1)).is_empty())
	_check(wrong <= 1, "%d codes à une faute acceptés" % wrong)
	for bad: String in ["", "bonjour", code.left(-1), code + "2", "U".repeat(34), "7".repeat(5000)]:
		_check(Invite.decode(bad).is_empty(), "faux code accepté : %s" % bad.left(50))
	_check(Invite.decode(Invite.encode("", 7777, secret, print)).address == "", "code sans adresse")


func _open(box: Box) -> PortMapper:
	var mapper := PortMapper.new(func() -> Box: return box)
	mapper.open([7777, 7778] as Array[int])
	var end := Time.get_ticks_msec() + 5000
	while not mapper.poll() and Time.get_ticks_msec() < end:
		OS.delay_msec(5)
	return mapper


func _test_mapper() -> void:
	var box := Box.new()
	var mapper := _open(box)
	_check(mapper.ok and mapper.external == "93.184.216.34"
			and box.mapped == {7777: NetRules.UPNP_LEASE_S, 7778: NetRules.UPNP_LEASE_S},
			"ouverture : %s %s" % [mapper.why, box.mapped])
	mapper.close()
	mapper.wait()
	_check(box.mapped.is_empty(), "ports laissés ouverts : %s" % box.mapped)
	for case: Array in [["no_upnp", "devices", 0], ["private", "address", "100.72.1.2"],
			["private", "address", "192.168.0.10"], ["private", "address", "10.0.0.1"],
			["unknown", "address", ""], ["conflict", "add_results", [13]],
			["refused", "add_results", [0, 1]]]:
		box = Box.new()
		box.set(case[1], case[2])
		mapper = _open(box)
		_check(not mapper.ok and mapper.why == case[0] and box.mapped.is_empty(),
				"%s attendu : « %s », ports %s" % [case, mapper.why, box.mapped])
		mapper.wait()
	box = Box.new()
	box.add_results = [15]
	mapper = _open(box)
	_check(mapper.ok and box.mapped.get(7777) == 0, "box sans durée limitée : %s" % box.mapped)
	mapper.close()
	mapper.wait()
	# Salle fermée pendant que la box cherche encore : rien ne reste ouvert.
	box = Box.new()
	box.delay_ms = 200
	mapper = PortMapper.new(func() -> Box: return box)
	mapper.open([7777] as Array[int])
	var before := Time.get_ticks_msec()
	mapper.close()
	_check(Time.get_ticks_msec() - before < 100, "la fermeture fige l'écran")
	mapper.wait()
	_check(box.mapped.is_empty(), "port ouvert après la fermeture : %s" % box.mapped)


## Fermeture pendant que le fil finit : la redirection gardée est tout de même retirée.
class SlowEnd extends "res://src/net/port_mapper.gd":
	func _work() -> Dictionary:
		var result := super._work()
		OS.delay_msec(300)
		return result


func _test_late_close() -> void:
	var box := Box.new()
	var mapper := SlowEnd.new(func() -> Box: return box)
	mapper.open([7777] as Array[int])
	var end := Time.get_ticks_msec() + 2000
	while box.mapped.is_empty() and Time.get_ticks_msec() < end:
		OS.delay_msec(2)
	OS.delay_msec(50) # le fil a pris sa décision mais n'est pas fini
	mapper.close()
	mapper.wait()
	_check(box.mapped.is_empty(), "fermé pendant la fin du fil : %s" % box.mapped)


## Une demande de connexion ENet que personne n'achèvera.
func _connect_packet(k: int) -> PackedByteArray:
	var b := StreamPeerBuffer.new()
	b.big_endian = true
	b.put_u16(0x8FFF)
	b.put_u16(1)
	b.put_u8(0x82)
	b.put_u8(0xFF)
	b.put_u16(1)
	b.put_u16(k)
	b.put_u16(0xFFFF)
	for v: int in [1392, 65536, 3, 0, 0, 5000, 2, 2, 1000 + k, 0]:
		b.put_u32(v)
	return b.data_array


## Une seule session chiffrée et des dizaines de demandes inachevées : les amis entrent.
func _test_half_open() -> void:
	var identity := Secure.identity()
	var secret := Invite.new_secret()
	_room = Room.new()
	_players.clear()
	if not _check(_room.open(_port + 2, {"secret": secret.hex_encode(), "identity": identity}) == OK,
			"ouverture"):
		return
	_players.append(RoomClient.new(_room.local_link(), "Hôtesse", ""))
	var udp := PacketPeerUDP.new()
	udp.connect_to_host("127.0.0.1", _port + 2)
	var dtls := PacketPeerDTLS.new()
	dtls.connect_to_peer(udp, "x", TLSOptions.client_unsafe())
	_check(_wait(func() -> bool:
			dtls.poll()
			return dtls.get_status() == PacketPeerDTLS.STATUS_CONNECTED), "session d'attaque")
	for k in 100:
		dtls.put_packet(_connect_packet(k))
		if k % 10 == 9:
			_wait(func() -> bool: return false, 0.05)
	var friend := _join(Invite.encode("127.0.0.1", _port + 2, secret, identity.print))
	_check(_wait(func() -> bool: return friend.players.size() == 2, 12.0),
			"100 connexions inachevées empêchent un ami d'entrer")
	dtls.disconnect_from_peer()
	# Reliés mais jamais présentés : leur nombre est plafonné, le plus ancien part.
	_room.max_waiting = 2
	var idle: Array[ENetMultiplayerPeer] = []
	for k in 4:
		var peer := ENetMultiplayerPeer.new()
		peer.create_client("127.0.0.1", _port + 2)
		peer.host.dtls_client_setup("x", TLSOptions.client_unsafe())
		idle.append(peer)
		_wait(func() -> bool:
				for other in idle:
					if other.get_connection_status() != MultiplayerPeer.CONNECTION_DISCONNECTED:
						other.poll()
				return false, 0.6)
	var alive := idle.map(func(o: ENetMultiplayerPeer) -> bool:
		return o.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED)
	_check(_room._waiting.size() == 2 and alive == [false, false, true, true],
			"plafond : %d en attente, %s" % [_room._waiting.size(), alive])
	for peer in idle:
		peer.close()
	for player in _players:
		player.close()
	_players.clear()
	_room.close()


## Le certificat : quelques réponses par seconde et par adresse, pas plus.
func _test_beacon() -> void:
	var identity := Secure.identity()
	var beacon := Secure.Beacon.new()
	_check(beacon.listen(_port + 4, identity.pem) == OK, "certificat : écoute")
	var asking: Array[PacketPeerUDP] = []
	var request := Secure.MAGIC.to_utf8_buffer()
	request.resize(NetRules.CERT_REQUEST)
	for k in NetRules.CERT_PER_ADDRESS * 3:
		var udp := PacketPeerUDP.new()
		udp.connect_to_host("127.0.0.1", _port + 4)
		udp.put_packet(request)
		asking.append(udp)
	OS.delay_msec(50)
	beacon.poll(5000)
	OS.delay_msec(50)
	var got := 0
	for udp in asking:
		got += udp.get_available_packet_count()
		udp.close()
	_check(got == NetRules.CERT_PER_ADDRESS, "%d certificats à une seule adresse" % got)
	beacon.close()


## Les écrans : adresse jamais préremplie, code gardé, portée du code dite à l'hôte.
func _test_screens() -> void:
	_check(PortMapper.reach("93.184.216.34") == "internet" and PortMapper.reach("192.168.1.4") == "local"
			and PortMapper.reach("") == "local" and PortMapper.reach("26.1.2.3") == "radmin", "portée")
	var screen: CanvasLayer = load("res://src/ui/lobby_screen.gd").new()
	root.add_child(screen)
	screen.show_form(false)
	_check(screen._address_field.text == "", "adresse préremplie")
	screen._code_field.text = "ABCDE-FGHJK"
	screen.submit(false)
	screen.show_waiting("…")
	screen.show_form(false, "échec")
	_check(screen._code_field.text == "ABCDE-FGHJK", "code perdu après un échec")
	screen.queue_free()
	var main: Node = load("res://src/main.tscn").instantiate()
	root.add_child(main)
	main.host_game("Hôtesse", _port + 6)
	main.lobby.show_room([], 0, "solo", _port + 6)
	for case: Array in [["192.168.1.20", "RÉSEAU LOCAL SEULEMENT"], ["93.184.999", "mal saisie"],
			["93.184.216.34", "Code pour Internet"], ["26.4.5.6", "Radmin"]]:
		main._on_address_typed(case[0])
		var status: String = main.lobby._room.status.text
		_check(case[1] in status, "« %s » : %s" % [case[0], status])
		_check((case[0] == "93.184.999") == ("mal saisie" in status), "signalement : %s" % status)
	main.leave_network()
	main.queue_free()


func _test_room() -> void:
	var identity := Secure.identity()
	var secret := Invite.new_secret()
	if not _check(_room.open(_port, {"secret": secret.hex_encode(), "identity": identity}) == OK,
			"ouverture"):
		return
	var host := RoomClient.new(_room.local_link(), "Hôtesse", "")
	_players.append(host)
	var code := Invite.encode("127.0.0.1", _port, secret, identity.print)
	var friend := _join(code)
	_check(_wait(func() -> bool: return friend.players.size() == 2), "un ami avec le code n'entre pas")
	# En clair, sans le certificat : ENet seul n'atteint pas la salle.
	var clear := EnetLink.new()
	clear.connect_to("127.0.0.1", _port)
	var stranger := RoomClient.new(clear, "Intrus", "")
	_players.append(stranger)
	_check(not _wait(func() -> bool: return _room.members.size() > 2, 2.0), "entrée en clair")
	stranger.close()
	_players.erase(stranger)
	# Un autre certificat que celui du code (intermédiaire) : on ne s'y fie pas.
	var fooled := _join(Invite.encode("127.0.0.1", _port, secret, Secure.identity().print))
	fooled._link._until = Time.get_ticks_msec() + 2000
	_check(_wait(func() -> bool: return fooled.lost) and fooled.lost_why.begins_with("Ce code")
			and _room.members.size() == 2, "certificat étranger : « %s »" % fooled.lost_why)
	# Mauvais secret : refusé, puis l'adresse est bloquée, même avec le bon.
	for k in NetRules.BAD_CODES:
		var guess := _join(code, "0000000000")
		var expected := "blocked" if k == NetRules.BAD_CODES - 1 else "code"
		_check(_wait(func() -> bool: return guess.over()) and guess.refused == expected,
				"mauvais secret : « %s »" % guess.refused)
		guess.close()
	var late := _join(code)
	_check(_wait(func() -> bool: return late.over()) and late.refused == "blocked"
			and str(NetRules.BLOCK_MS / 60000) + " minutes" in NetRules.REFUSALS.blocked
			and _room.members.size() == 2,
			"adresse non bloquée après %d essais" % NetRules.BAD_CODES)
	_check(not friend.over() and friend.players.size() == 2, "l'ami déjà entré est coupé")
	_room.close()
	_check(_wait(func() -> bool: return friend.over(), 5.0), "l'ami n'apprend pas la fermeture")
