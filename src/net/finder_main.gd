extends Node
## Le serveur de recherche de partie, seul dans son exécutable (docs/serveur.md).
## Aucun réglage obligatoire. Options après « -- » : --port=, --dossier=, --salles=,
## --bots-apres=, --depart-apres=, --par-adresse=, --sans-upnp, --sans-maj. « --paire=1 » et « --successeur »
## sont posées par le serveur lui-même quand il se met à jour (server_update.gd).

const FinderServer := preload("res://src/net/finder_server.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const PortMapper := preload("res://src/net/port_mapper.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const LocalFile := preload("res://src/game/local_file.gd")
const ServerUpdate := preload("res://src/net/server_update.gd")
const Version := preload("res://src/update/version.gd")
const Boot := preload("res://src/boot/boot.gd")
const ServerBoot := preload("res://src/boot/server_boot.gd")

var server := FinderServer.new()
var _port := NetRules.DEFAULT_PORT
var _mapper: PortMapper
var _upnp := true
var _announced := false
var _upnp_age := 0.0
var _status_age := 0.0
var _folder := ""
var _pair := 0       ## 0 ou 1 : la paire de ports écoutée
var _successor := false
var _auto_update := FinderRules.AUTO_UPDATE


func _ready() -> void:
	Engine.max_fps = 100
	_folder = ServerBoot.folder()
	server.beach_choice = not "--sans-barque" in OS.get_cmdline_user_args()
	for arg in OS.get_cmdline_user_args():
		var value := arg.get_slice("=", 1)
		match arg.get_slice("=", 0):
			"--port":
				_port = value.to_int()
			"--paire":
				_pair = clampi(value.to_int(), 0, 1)
			"--successeur":
				_successor = true
			"--sans-maj":
				_auto_update = false
			"--salles":
				server.max_rooms = clampi(value.to_int(), 1, 64)
			"--bots-apres":
				server.bots_after = value.to_float()
			"--depart-apres":
				server.start_after = value.to_float()
			"--par-adresse":
				server.per_address = clampi(value.to_int(), 1, FinderRules.PER_ADDRESS_MAX)
			"--sans-upnp":
				_upnp = false
	var identity := FinderServer.identity(_folder)
	if identity.is_empty():
		_fail("Impossible de lire ou d'écrire serveur.key et serveur.crt dans %s" % _folder)
		return
	# Facultatif : les réglages de partie, comme dans le jeu (docs/reglages.md).
	var chosen := _folder.path_join(MatchSettings.FILE_NAME)
	if FileAccess.file_exists(chosen):
		server.settings = MatchSettings.clean(LocalFile.read(chosen, MatchSettings.MAX_BYTES))
	var port := _listened()
	var store := _folder.path_join(ServerBoot.STORE)
	# Lancé à la main alors qu'un serveur tient l'autre paire (après une relève) : à deux,
	# aucun ne se mettrait plus à jour.
	if not _successor and not ServerUpdate.pair_free(_port, 1 - _pair):
		var other := _port + (1 - _pair) * NetRules.PAIR_OFFSET
		Boot.confirm(store)
		_fail(("Les ports UDP %d et %d sont pris : un serveur tourne sans doute déjà. "
				+ "Arrêtez-le, puis relancez.") % [other, other + NetRules.CERT_PORT_OFFSET],
				ServerUpdate.EXIT_BUSY)
		return
	var opened := port >= 1 and port <= 65534 and server.open(port, identity) == OK
	Boot.confirm(store) # arrivé ici, le pack monté n'est pas en cause
	if not opened:
		_fail("Impossible d'écouter sur les ports UDP %d et %d (serveur déjà lancé ?)"
				% [port, port + NetRules.CERT_PORT_OFFSET], ServerUpdate.EXIT_BUSY)
		return
	_print("Serveur %s prêt : ports UDP %d et %d" % [Version.VERSION, port,
			port + NetRules.CERT_PORT_OFFSET])
	_print("Empreinte : %s" % identity.print.hex_encode())
	if server.per_address != NetRules.PER_ADDRESS:
		_print("Connexions par adresse : %d" % server.per_address)
	if _upnp:
		_print("Ouverture du port sur la box (UPnP)…")
		_open_ports()
	else:
		_announce()
	if _successor:
		ServerUpdate.say_ready(store, _pair)
	if _auto_update:
		var update := ServerUpdate.new()
		update.server = server
		update.folder = _folder
		update.base_port = _port
		update.pair = _pair
		update.drained.connect(func() -> void:
			_print("Dernière partie finie : la nouvelle version continue seule.")
			get_tree().quit())
		add_child(update)


## Les lignes du programme lui-même, horodatées ; celles des joueurs passent par server.say().
func _print(text: String) -> void:
	print(FinderServer.stamped(text))


## Le port de la paire écoutée ; « _port » reste celui qu'on donne aux joueurs.
func _listened() -> int:
	return _port + _pair * NetRules.PAIR_OFFSET


func _fail(why: String, code := 1) -> void:
	printerr(FinderServer.stamped("ÉCHEC : " + why))
	set_process(false)
	# Laisse le temps de lire la fenêtre avant qu'elle se ferme.
	if OS.get_name() == "Windows":
		OS.delay_msec(15000)
	get_tree().quit(code)


func _open_ports() -> void:
	_mapper = PortMapper.new()
	_mapper.open([_listened(), _listened() + NetRules.CERT_PORT_OFFSET] as Array[int])


## L'adresse à donner aux joueurs, à l'écran et dans serveur.txt.
func _announce() -> void:
	_announced = true
	var suffix := "" if _port == NetRules.DEFAULT_PORT else ":%d" % _port
	var lines := PackedStringArray()
	for address: String in IP.get_local_addresses():
		if address.count(".") == 3 and not address.begins_with("127.") \
				and not address.begins_with("169.254."):
			var kind := "par Internet" if PortMapper.public_address(address) else "même réseau"
			lines.append("Adresse (%s) : %s%s" % [kind, address, suffix])
	if _mapper != null and _mapper.ok:
		lines.append("Adresse (par Internet, port ouvert) : %s%s" % [_mapper.external, suffix])
	elif _mapper != null:
		lines.append(PortMapper.FAILURES[_mapper.why])
		lines.append("Pour Internet : ouvrez les ports UDP %d à %d vers cet ordinateur." % [
				_port, _port + NetRules.PAIR_OFFSET + NetRules.CERT_PORT_OFFSET])
	for line in lines:
		_print(line)
	var file := FileAccess.open(_folder.path_join("serveur.txt"), FileAccess.WRITE)
	if file != null:
		file.store_string("\n".join(lines) + "\n")


func _process(delta: float) -> void:
	server.poll()
	server.tick_matches()
	if _mapper != null and not _mapper.done and _mapper.poll():
		if not _announced:
			_announce()
	if _mapper != null and _mapper.done:
		_upnp_age += delta
		if _upnp_age >= FinderRules.UPNP_RENEW_S:
			_upnp_age = 0.0
			_open_ports()
	_status_age += delta
	if _status_age >= FinderRules.STATUS_S:
		_status_age = 0.0
		_print("État : %d joueur(s), %d salle(s), %d partie(s) terminée(s)" % [server.clients.size(),
				server.rooms.size(), server.played])


func _exit_tree() -> void:
	server.close()
	if _mapper != null:
		_mapper.close()
		_mapper.wait()
