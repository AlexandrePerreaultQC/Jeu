extends Node
## Le serveur se met à jour seul sans couper les parties (docs/serveur.md). Il lit la même
## annonce signée que le jeu, range le pack, lance la nouvelle version dans un second
## processus sur l'autre paire de ports, lui cède les nouveaux arrivants, finit ses parties
## puis dit « drained ». Jamais plus d'un serveur en trop : rien n'est cherché tant que
## l'autre paire est prise. Une version qui ne démarre pas est abandonnée.

const FinderServer := preload("res://src/net/finder_server.gd")
const Updater := preload("res://src/update/updater.gd")
const Boot := preload("res://src/boot/boot.gd")
const ServerBoot := preload("res://src/boot/server_boot.gd")
const FinderRules := preload("res://src/net/finder_rules.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const Version := preload("res://src/update/version.gd")

const EXIT_BUSY := 3 ## ports pris : la version n'est pas en cause, on réessaiera
const READY := "pret-%d"
## Paquets de l'annonce dont le pack « data » convient, le premier présent l'emporte.
const PACKAGES: Array[String] = ["Serveur", "Windows"]

signal drained ## la relève est faite et la dernière partie finie : s'éteindre

var server: RefCounted ## FinderServer
var folder := ""
var base_port := NetRules.DEFAULT_PORT
var pair := 0
var updater: Updater

var _child := 0     ## la nouvelle version, 0 sans
var _deadline := 0
var _busy := false
var _warned := ""   ## version trop neuve pour ce programme, déjà signalée


## Écrit par la nouvelle version quand elle écoute : « version protocole ».
static func say_ready(store: String, on_pair: int) -> void:
	DirAccess.make_dir_recursive_absolute(store)
	var file := FileAccess.open(store.path_join(READY % on_pair), FileAccess.WRITE)
	if file != null:
		file.store_string("%s %d" % [Version.VERSION, NetRules.PROTOCOL])


func _ready() -> void:
	updater = Updater.new()
	updater.store = folder.path_join(ServerBoot.STORE)
	updater.system = PACKAGES[0]
	updater.other_systems.assign(PACKAGES.slice(1))
	add_child(updater)
	if not updater.usable():
		set_process(false)
		return
	var timer := Timer.new()
	timer.wait_time = FinderRules.UPDATE_CHECK_S
	timer.autostart = true
	timer.timeout.connect(check)
	add_child(timer)
	check()


func check() -> void:
	if _busy or _child != 0 or not is_free(1 - pair):
		return
	_busy = true
	if not updater.ready_data:
		_prune()
		await updater.look()
		if updater.data_only():
			await updater.install()
		elif not updater.update.is_empty() and _warned != updater.update.version:
			_warned = updater.update.version
			print(FinderServer.stamped("Version %s publiée : ce serveur doit être remplacé à la main." % _warned))
	if updater.ready_data:
		_launch()
	_busy = false


## Les deux ports d'une paire sont libres.
static func pair_free(port: int, on_pair: int) -> bool:
	for offset: int in [0, NetRules.CERT_PORT_OFFSET]:
		var probe := PacketPeerUDP.new()
		var free := probe.bind(port + on_pair * NetRules.PAIR_OFFSET + offset,
				FinderRules.BIND_IP) == OK
		probe.close()
		if not free:
			return false
	return true


func is_free(on_pair: int) -> bool:
	return pair_free(base_port, on_pair)


## Seul serveur en marche : les packs d'avant ne servent plus.
func _prune() -> void:
	if not DirAccess.dir_exists_absolute(updater.store):
		return
	for name in DirAccess.get_files_at(updater.store):
		if (name.ends_with(".pck") or name.ends_with(".json") or name.ends_with(".sig")
				or name.ends_with(".tmp")) and not name.begins_with(Version.VERSION + "."):
			DirAccess.remove_absolute(updater.store.path_join(name))


func _ready_file() -> String:
	return updater.store.path_join(READY % (1 - pair))


func _launch() -> void:
	DirAccess.remove_absolute(_ready_file())
	var args := PackedStringArray()
	if DisplayServer.get_name() == "headless":
		args.append("--headless")
	args.append("--")
	for arg in OS.get_cmdline_user_args():
		if not arg.begins_with("--paire=") and arg != "--successeur":
			args.append(arg)
	args.append_array(["--paire=%d" % (1 - pair), "--successeur"])
	print(FinderServer.stamped("Version %s reçue : démarrage à côté de celle-ci…" % updater.update.version))
	_child = maxi(OS.create_process(OS.get_executable_path(), args, OS.has_feature("windows")), 0)
	_deadline = Time.get_ticks_msec() + int(FinderRules.SUCCESSOR_TIMEOUT_S * 1000.0)


func _process(_delta: float) -> void:
	if _child == 0:
		return
	var running := OS.is_process_running(_child)
	if server.successor == 0:
		var said := FileAccess.get_file_as_string(_ready_file()).split(" ") \
				if FileAccess.file_exists(_ready_file()) else PackedStringArray()
		if running and said.size() == 2 and said[0] == updater.update.version:
			server.retire(said[1].to_int())
			print(FinderServer.stamped("La version %s prend la relève ; les parties en cours finissent ici." % said[0]))
		elif not running or (said.size() == 2) or Time.get_ticks_msec() > _deadline:
			_give_up(running)
	elif not running:
		server.retire(0)
		_give_up(false)
	elif server.drained():
		set_process(false)
		drained.emit()


## La nouvelle version a échoué : celle-ci continue, et ne la reprendra pas.
func _give_up(running: bool) -> void:
	var code := -1
	if running:
		OS.kill(_child)
	else:
		code = OS.get_process_exit_code(_child)
	_child = 0
	Boot.confirm(updater.store)
	if code == EXIT_BUSY:
		print(FinderServer.stamped("Autre paire de ports occupée : nouvel essai plus tard."))
		return
	var version: String = updater.update.version
	print(FinderServer.stamped("La version %s ne démarre pas : celle-ci continue." % version))
	Boot._write(updater.store.path_join(Boot.BAD), version)
	for suffix: String in [".json", ".sig", ".pck"]:
		DirAccess.remove_absolute(updater.store.path_join(version + suffix))
	updater.ready_data = false
	updater.update = {}
