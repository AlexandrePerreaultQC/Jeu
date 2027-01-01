extends SceneTree
## Un invité qui se fige (il bâtit l'île, son ordinateur est chargé) ne lit plus rien : l'hôte
## ne doit pas remplir sa réception d'instantanés, sinon les messages importants se perdent.
## godot --headless --path . -s tests/stall_test.gd

const EnetHost := preload("res://src/net/enet_host.gd")
const EnetLink := preload("res://src/net/enet_link.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const Secure := preload("res://src/net/secure.gd")
const Invite := preload("res://src/net/invite.gd")

const PORT := 7990
const FROZEN_MS := 12000   ## l'invité ne lit rien
const SNAP_MS := 50       ## un instantané par tic, comme un hôte à quatre invités
const SNAP_BYTES := 4000  ## partie à 50, une fois comprimée
const EVENTS := 20        ## messages fiables envoyés pendant le gel
const SOON_MS := 1000     ## après le gel, tout doit être là


## Compte les pertes signalées par le moteur.
class Losses extends Logger:
	var full := 0
	var errors := 0
	var _lock := Mutex.new()

	func _log_error(_function: String, _file: String, _line: int, code: String, rationale: String,
			_notify: bool, type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		_lock.lock()
		if (code + rationale).contains("Buffer full"):
			full += 1
		elif type != ERROR_TYPE_WARNING:
			errors += 1
		_lock.unlock()


var _losses := Losses.new()
var _failures := 0
var _host := EnetHost.new()
var _link := EnetLink.new()
var _rng := RandomNumberGenerator.new()
var _events := 0
var _snaps := 0 ## instantanés reçus
var _sent := 0  ## et confiés à l'hôte
var _snap_at := 0
var _move_at := 0
var _quiet := true ## l'invité n'envoie pas ses positions (mort, ou en attente)


func _initialize() -> void:
	_run()


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		print("ÉCHEC : " + what)


## Une image : l'hôte envoie, l'invité lit s'il n'est pas figé.
func _step(id: int, reads: bool) -> void:
	var now := Time.get_ticks_msec()
	_host.poll()
	if id != 0 and now >= _snap_at:
		_snap_at = now + SNAP_MS
		_sent += 1
		_host._put(id, {"k": "snap", "time": 1.0, "teams": 2, "load": _rng.randi(),
				"bytes": Crypto.new().generate_random_bytes(SNAP_BYTES)})
	if reads:
		if not _quiet and _link.is_open() and now >= _move_at:
			_move_at = now + SNAP_MS
			_link.send({"k": "move"})
		for msg in _link.poll():
			if msg.k == "snap":
				_snaps += 1
			else:
				_events += 1
	OS.delay_msec(10)


func _for(id: int, ms: int, reads := true) -> void:
	var end := Time.get_ticks_msec() + ms
	while Time.get_ticks_msec() < end:
		_step(id, reads)


## Un invité qui lit reçoit presque tout.
func _flows(id: int, what: String) -> void:
	_snaps = 0
	_sent = 0
	_for(id, 2000)
	_check(_sent > 0 and _snaps >= _sent * 0.75, "%s : %d instantanés reçus sur %d" % [what, _snaps, _sent])


func _run() -> void:
	OS.add_logger(_losses)
	await process_frame
	var identity := Secure.identity()
	_check(_host.listen(PORT, 4, NetRules.SPARE, identity) == OK, "écoute")
	var invite := {"address": "127.0.0.1", "port": PORT, "print": identity.print}
	_check(_link.connect_invite(invite) == OK, "connexion")
	var end := Time.get_ticks_msec() + 10000
	while not _link.is_open() and Time.get_ticks_msec() < end:
		_step(0, true)
	_link.send({"k": "hello"})
	_for(0, 500)
	var id: int = _host._gates.keys()[0]
	for dead: bool in [false, true]:
		_quiet = dead
		var who := "mort" if dead else "vivant"
		_flows(id, who + ", ligne calme")
		_events = 0
		var full := _losses.full
		for k in EVENTS:
			_host._put(id, {"k": "event", "n": k})
			_for(id, int(float(FROZEN_MS) / EVENTS), false)
		_for(id, SOON_MS)
		print("%s : %d message(s) sur %d après le gel, réception pleine %d fois" % [who, _events, EVENTS,
				_losses.full - full])
		_check(_events == EVENTS, "%s : messages importants en retard après un gel" % who)
		_check(_losses.full == full, "%s : réception de l'invité débordée" % who)
		_flows(id, who + ", après le gel")
	# Un jeu plus ancien ne fait jamais signe : rien n'est retenu, même s'il se tait.
	_host._gates[id].signs = false
	_host._gates[id].heard = _host._now - 10 * NetRules.QUIET_MS
	_check(not _host._holds_back(id), "jeu plus ancien privé d'instantanés")
	_link.close()
	_host.close()
	print("RÉSUMÉ stall_test : %d échec(s), %d erreur(s)" % [_failures, _losses.errors])
	quit(0 if _failures == 0 and _losses.errors == 0 else 1)
