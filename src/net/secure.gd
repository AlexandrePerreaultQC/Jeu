extends RefCounted
## Chiffrement de la liaison. L'hôte fabrique à chaque salle une clé et un certificat,
## gardés en mémoire seulement. Le certificat (public) est servi en clair sur le port
## suivant ; l'invité n'accepte que celui dont l'empreinte figure dans son code
## d'invitation, puis chiffre (DTLS) en n'ayant confiance qu'en lui.

const NetRules := preload("res://src/net/net_rules.gd")

const MAGIC := "JEUCERT1"


## {key, cert, pem, print} : une seconde de calcul au plus.
static func identity() -> Dictionary:
	var crypto := Crypto.new()
	var key := crypto.generate_rsa(NetRules.KEY_BITS)
	var cert := crypto.generate_self_signed_certificate(key, "CN=" + NetRules.CERT_NAME,
			"20240101000000", "20440101000000")
	var pem := cert.save_to_string().to_utf8_buffer()
	return {"key": key, "cert": cert, "pem": pem, "print": fingerprint(pem)}


static func fingerprint(pem: PackedByteArray) -> PackedByteArray:
	return digest(pem).slice(0, NetRules.PRINT_BYTES)


static func digest(bytes: PackedByteArray) -> PackedByteArray:
	var hashing := HashingContext.new()
	hashing.start(HashingContext.HASH_SHA256)
	hashing.update(bytes)
	return hashing.finish()


## Comparaison dont la durée ne renseigne pas sur le secret.
static func same(expected: String, given: String) -> bool:
	return Crypto.new().constant_time_compare(digest(expected.to_utf8_buffer()),
			digest(given.to_utf8_buffer()))


## Chez l'hôte : donne le certificat à qui le demande. Une demande doit être aussi grosse
## que la réponse, et le nombre de réponses est limité (pas d'amplification).
class Beacon extends RefCounted:
	var _server := UDPServer.new()
	var _reply: PackedByteArray
	var _second := 0
	var _sent := 0
	var _by_address := {} ## adresse -> réponses pendant cette seconde

	func listen(port: int, pem: PackedByteArray, bind_ip := "*") -> Error:
		_reply = MAGIC.to_utf8_buffer() + pem
		_server.max_pending_connections = 64
		return _server.listen(port, bind_ip)

	func poll(now: int) -> void:
		_server.poll()
		@warning_ignore("integer_division")
		if now / 1000 != _second:
			@warning_ignore("integer_division")
			_second = now / 1000
			_sent = 0
			_by_address.clear()
		while _server.is_connection_available():
			var peer := _server.take_connection()
			var asked := peer.get_packet()
			if _sent < NetRules.CERT_PER_SECOND and asked.size() >= maxi(NetRules.CERT_REQUEST,
					_reply.size()) and asked.slice(0, MAGIC.length()).get_string_from_ascii() == MAGIC:
				var from := peer.get_packet_ip()
				var had: int = _by_address.get(from, 0)
				if had < NetRules.CERT_PER_ADDRESS:
					_by_address[from] = had + 1
					_sent += 1
					peer.put_packet(_reply)
			peer.close()

	func close() -> void:
		_server.stop()


## Chez l'invité : demande le certificat jusqu'à obtenir celui de l'empreinte attendue.
class Fetch extends RefCounted:
	var certificate: X509Certificate ## null tant qu'il n'est pas arrivé
	var wrong := false               ## un certificat est arrivé, mais pas le bon
	var trust_first := false         ## premier contact avec un serveur : sans empreinte connue
	var seen: PackedByteArray        ## empreinte du certificat accepté
	var _peer := PacketPeerUDP.new()
	var _print: PackedByteArray
	var _asked_at := -NetRules.CERT_RETRY_MS

	func start(address: String, port: int, print: PackedByteArray) -> Error:
		_print = print
		return _peer.connect_to_host(address, port)

	func poll(now: int) -> void:
		while certificate == null and _peer.get_available_packet_count() > 0:
			var got := _peer.get_packet()
			if got.slice(0, MAGIC.length()).get_string_from_ascii() != MAGIC:
				continue
			var pem := got.slice(MAGIC.length())
			if not pem.is_empty() and (digest_of(pem) == _print or (trust_first and _print.is_empty())):
				var loaded := X509Certificate.new()
				if loaded.load_from_string(pem.get_string_from_ascii()) == OK:
					certificate = loaded
					seen = digest_of(pem)
			else:
				wrong = true
		if certificate == null and now - _asked_at >= NetRules.CERT_RETRY_MS:
			_asked_at = now
			var request := MAGIC.to_utf8_buffer()
			request.resize(NetRules.CERT_REQUEST)
			_peer.put_packet(request)

	static func digest_of(pem: PackedByteArray) -> PackedByteArray:
		var hashing := HashingContext.new()
		hashing.start(HashingContext.HASH_SHA256)
		hashing.update(pem)
		return hashing.finish().slice(0, NetRules.PRINT_BYTES)

	func close() -> void:
		_peer.close()
