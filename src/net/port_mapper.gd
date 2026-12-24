extends RefCounted
## Ouvre sur la box les ports UDP de la salle (UPnP), dans un fil, et les referme.
## open(), puis poll() à chaque image jusqu'à « done » ; close() en quittant la salle,
## wait() avant de quitter le jeu. L'adresse publique est celle que la box annonce.

const NetRules := preload("res://src/net/net_rules.gd")

## Pourquoi les amis ne pourront pas entrer (textes à l'écran).
const FAILURES := {
	"no_upnp": "Votre box ne répond pas à l'ouverture automatique (UPnP désactivé ou absent).",
	"refused": "Votre box a refusé d'ouvrir le port.",
	"conflict": "Ce port est déjà attribué à un autre appareil par votre box.",
	"private": "La box n'a pas d'adresse publique (double box, ou abonnement CGNAT) : " \
			+ "ouvrir le port ne suffit pas.",
	"unknown": "La box n'indique pas son adresse publique.",
}
const ONLY_PERMANENT := [15, 19] ## la box ne sait pas limiter la durée
const CONFLICT := 13

var done := false
var ok := false
var why := ""      ## clé de FAILURES
var external := "" ## adresse publique annoncée par la box ("" si aucune utilisable)

var _make: Callable ## fabrique l'objet UPNP (remplacée par les tests)
var _ports: Array[int] = []
var _thread: Thread
var _lock := Mutex.new()
var _wanted := true
var _settled := false ## le fil a gardé ses redirections : c'est à close() de les retirer
var _upnp: Object
var _mapped: Array[int] = []


func _init(make := Callable()) -> void:
	_make = make


func open(ports: Array[int]) -> void:
	_ports = ports
	_thread = Thread.new()
	_thread.start(_work)


func poll() -> bool:
	if not done and _thread != null and not _thread.is_alive():
		var result: Dictionary = _thread.wait_to_finish()
		_thread = null
		ok = result.why == ""
		why = result.why
		external = result.external
		done = true
	return done


## Ne bloque pas : un fil occupé referme lui-même ce qu'il vient d'ouvrir.
func close() -> void:
	_lock.lock()
	var first := _wanted
	var settled := _settled
	_wanted = false
	_lock.unlock()
	if first and (settled or _thread == null or not _thread.is_alive()):
		if _thread != null:
			_thread.wait_to_finish()
		_thread = Thread.new()
		_thread.start(_remove)


func wait() -> void:
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null


## Jusqu'où porte un code avec cette adresse : "internet", "radmin" ou "local" (ou aucune).
static func reach(address: String) -> String:
	if address.begins_with(NetRules.RADMIN_PREFIX):
		return "radmin"
	return "internet" if public_address(address) else "local"


## Privée, partagée (CGNAT, 100.64/10) ou absente : personne n'entrerait par là.
static func public_address(address: String) -> bool:
	var parts := address.split(".")
	if parts.size() != 4 or not address.is_valid_ip_address():
		return false
	var a := parts[0].to_int()
	var b := parts[1].to_int()
	return not (a == 0 or a == 10 or a == 127 or a >= 224 or (a == 100 and b >= 64 and b <= 127)
			or (a == 169 and b == 254) or (a == 172 and b >= 16 and b <= 31) or (a == 192 and b == 168))


func _work() -> Dictionary:
	var result := _map()
	_lock.lock()
	var wanted := _wanted
	_settled = wanted and result.why == ""
	_lock.unlock()
	if not wanted or result.why != "":
		_remove() # fermé entre-temps, ou inutile
	return result


func _map() -> Dictionary:
	_upnp = _make.call() if _make.is_valid() else UPNP.new()
	if _upnp.discover(NetRules.UPNP_WAIT_MS) != 0 or _upnp.get_device_count() == 0:
		return {"why": "no_upnp", "external": ""}
	var gateway: Object = _upnp.get_gateway()
	if gateway == null or not gateway.is_valid_gateway():
		return {"why": "no_upnp", "external": ""}
	for port in _ports:
		var err: int = _upnp.add_port_mapping(port, port, NetRules.UPNP_NAME, "UDP",
				NetRules.UPNP_LEASE_S)
		if err in ONLY_PERMANENT:
			err = _upnp.add_port_mapping(port, port, NetRules.UPNP_NAME, "UDP", 0)
		if err != 0:
			return {"why": "conflict" if err == CONFLICT else "refused", "external": ""}
		_mapped.append(port)
	var address: String = _upnp.query_external_address()
	if address == "":
		return {"why": "unknown", "external": ""}
	if not public_address(address):
		return {"why": "private", "external": ""}
	return {"why": "", "external": address}


func _remove() -> Dictionary:
	for port in _mapped:
		_upnp.delete_port_mapping(port, "UDP")
	_mapped.clear()
	return {"why": "", "external": ""}
