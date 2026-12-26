extends Node
## Le serveur de recherche de partie, seul dans son exécutable (docs/serveur.md).
## Aucun réglage obligatoire. Options après « -- » : --port=, --dossier=, --salles=,
## --bots-apres=, --depart-apres=, --sans-upnp.

const FinderServer := preload("res://src/net/finder_server.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const PortMapper := preload("res://src/net/port_mapper.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const LocalFile := preload("res://src/game/local_file.gd")

var server := FinderServer.new()
var _port := NetRules.DEFAULT_PORT
var _mapper: PortMapper
var _upnp := true
var _announced := false
var _upnp_age := 0.0
var _status_age := 0.0
var _folder := ""


func _ready() -> void:
	Engine.max_fps = 100
	_folder = OS.get_executable_path().get_base_dir()
	server.beach_choice = not "--sans-barque" in OS.get_cmdline_user_args()
	for arg in OS.get_cmdline_user_args():
		var value := arg.get_slice("=", 1)
		match arg.get_slice("=", 0):
			"--port":
				_port = value.to_int()
			"--dossier":
				_folder = value
			"--salles":
				server.max_rooms = clampi(value.to_int(), 1, 64)
			"--bots-apres":
				server.bots_after = value.to_float()
			"--depart-apres":
				server.start_after = value.to_float()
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
	if _port < 1 or _port > 65534 or server.open(_port, identity) != OK:
		_fail("Impossible d'écouter sur les ports UDP %d et %d (serveur déjà lancé ?)"
				% [_port, _port + NetRules.CERT_PORT_OFFSET])
		return
	print("Serveur prêt : ports UDP %d et %d" % [_port, _port + NetRules.CERT_PORT_OFFSET])
	print("Empreinte : %s" % identity.print.hex_encode())
	if _upnp:
		print("Ouverture du port sur la box (UPnP)…")
		_open_ports()
	else:
		_announce()


func _fail(why: String) -> void:
	printerr("ÉCHEC : " + why)
	set_process(false)
	# Laisse le temps de lire la fenêtre avant qu'elle se ferme.
	if OS.get_name() == "Windows":
		OS.delay_msec(15000)
	get_tree().quit(1)


func _open_ports() -> void:
	_mapper = PortMapper.new()
	_mapper.open([_port, _port + NetRules.CERT_PORT_OFFSET] as Array[int])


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
		lines.append("Pour Internet : ouvrez les ports UDP %d et %d vers cet ordinateur." % [
				_port, _port + NetRules.CERT_PORT_OFFSET])
	print("\n".join(lines))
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
		print("État : %d joueur(s), %d salle(s), %d partie(s) terminée(s)" % [server.clients.size(),
				server.rooms.size(), server.played])


func _exit_tree() -> void:
	server.close()
	if _mapper != null:
		_mapper.close()
		_mapper.wait()
