extends RefCounted
## Relais UDP local qui imite Internet : latence, gigue (donc désordre) et pertes, dans son
## propre fil. Sert aux essais (tests/internet_test.gd) ; compte ce que l'hôte envoie.

const IP_UDP := 28 ## octets d'en-têtes IPv4 et UDP par paquet, comptés dans le débit

var delay_ms := 80.0  ## un sens
var jitter_ms := 40.0 ## ajouté au hasard, de 0 à cette valeur
var loss := 0.03      ## part des paquets perdus, dans chaque sens
var lost := 0

var _servers: Array = []  ## {server, target}
var _pairs: Array = []    ## {front, back}
var _queue: Array = []    ## [instant, PacketPeerUDP, octets]
var _rng := RandomNumberGenerator.new()
var _thread := Thread.new()
var _lock := Mutex.new()
var _running := false
var _from_host := 0       ## octets partis de l'hôte, en-têtes compris


## « routes » : port écouté -> port de l'hôte.
func start(routes: Dictionary, host := "127.0.0.1") -> Error:
	_rng.seed = 7
	for port: int in routes:
		var server := UDPServer.new()
		server.max_pending_connections = 64
		var err := server.listen(port, "127.0.0.1")
		if err != OK:
			return err
		_servers.append({"server": server, "host": host, "target": routes[port]})
	_running = true
	_thread.start(_run)
	return OK


func from_host() -> int:
	_lock.lock()
	var total := _from_host
	_lock.unlock()
	return total


func stop() -> void:
	_running = false
	if _thread.is_started():
		_thread.wait_to_finish()


func _run() -> void:
	while _running:
		var now := Time.get_ticks_usec() / 1000.0
		for route: Dictionary in _servers:
			var server: UDPServer = route.server
			server.poll()
			while server.is_connection_available():
				var front := server.take_connection()
				var back := PacketPeerUDP.new()
				back.connect_to_host(route.host, route.target)
				_pairs.append({"front": front, "back": back})
		for pair: Dictionary in _pairs:
			_read(pair.front, pair.back, now, false)
			_read(pair.back, pair.front, now, true)
		var waiting: Array = []
		for entry: Array in _queue:
			if entry[0] <= now:
				entry[1].put_packet(entry[2])
			else:
				waiting.append(entry)
		_queue = waiting
		OS.delay_usec(500)


func _read(from: PacketPeerUDP, to: PacketPeerUDP, now: float, upload: bool) -> void:
	while from.get_available_packet_count() > 0:
		var bytes := from.get_packet()
		if upload:
			_lock.lock()
			_from_host += bytes.size() + IP_UDP
			_lock.unlock()
		if _rng.randf() < loss:
			lost += 1
			continue
		_queue.append([now + delay_ms + _rng.randf() * jitter_ms, to, bytes])
