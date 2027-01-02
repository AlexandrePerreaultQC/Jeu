extends RefCounted
## Messages de l'hôte vers les joueurs (comprimés au-delà d'une taille) et réglages d'une
## liaison. Les messages des joueurs, eux, ne sont jamais comprimés (codec.gd). Un gros instantané
## est coupé (« cut ») et voyage sans renvoi ; Pieces le recolle.

const NetRules := preload("res://src/net/net_rules.gd")

const PACKED := 0x315A4A4A ## en-tête d'un message comprimé (un Variant commence par 27)
const PIECE := 0x324A4A4A  ## en-tête d'un morceau : numéro d'instantané, rang, nombre
const PIECE_HEAD := 12


## Recolle les morceaux d'un instantané. Il en manque un : cet instantané est perdu, le suivant
## le remplace.
class Pieces:
	var _number := 0
	var _count := 0
	var _parts := {}

	## Le message entier : « bytes » si ce n'est pas un morceau, vide s'il en manque.
	func take(bytes: PackedByteArray) -> PackedByteArray:
		if bytes.size() < PIECE_HEAD or bytes.decode_u32(0) != PIECE:
			return bytes
		var number := bytes.decode_u32(4)
		var rank := bytes.decode_u16(8)
		var count := bytes.decode_u16(10)
		if number < _number or rank >= count or count > NetRules.MAX_PIECES:
			return PackedByteArray()
		if number > _number:
			_number = number
			_count = count
			_parts.clear()
		if count != _count: # le même instantané ne change pas de taille
			return PackedByteArray()
		_parts[rank] = bytes.slice(PIECE_HEAD)
		var whole := PackedByteArray()
		if _parts.size() == count:
			for k in count:
				whole.append_array(_parts[k])
			_parts.clear()
		return whole


static func pack(msg: Dictionary) -> PackedByteArray:
	var bytes := var_to_bytes(msg)
	if bytes.size() <= NetRules.COMPRESS_OVER:
		return bytes
	var small := PackedByteArray()
	small.resize(8)
	small.encode_u32(0, PACKED)
	small.encode_u32(4, bytes.size())
	small.append_array(bytes.compress(FileAccess.COMPRESSION_ZSTD))
	return small if small.size() < bytes.size() else bytes


## En paquets d'au plus PIECE_BYTES ; « number » grandit d'un instantané à l'autre.
static func cut(bytes: PackedByteArray, number: int) -> Array[PackedByteArray]:
	if bytes.size() <= NetRules.PIECE_BYTES:
		return [bytes]
	var out: Array[PackedByteArray] = []
	var count := ceili(float(bytes.size()) / NetRules.PIECE_BYTES)
	for k in count:
		var part := PackedByteArray()
		part.resize(PIECE_HEAD)
		part.encode_u32(0, PIECE)
		part.encode_u32(4, number)
		part.encode_u16(8, k)
		part.encode_u16(10, count)
		part.append_array(bytes.slice(k * NetRules.PIECE_BYTES, (k + 1) * NetRules.PIECE_BYTES))
		out.append(part)
	return out


## Le message, ou null s'il est annoncé trop gros ou abîmé.
static func unpack(bytes: PackedByteArray) -> Variant:
	if bytes.size() < 8:
		return null
	if bytes.decode_u32(0) == PACKED:
		var size := bytes.decode_u32(4)
		if size < 8 or size > NetRules.MAX_UNPACKED:
			return null
		bytes = bytes.slice(8).decompress(size, FileAccess.COMPRESSION_ZSTD)
		if bytes.size() != size:
			return null
	return bytes_to_var(bytes)


## Des deux côtés : de larges délais de silence (bâtir l'île fige un ordinateur lent), et
## aucun paquet jeté par ENet quand le délai d'Internet varie.
static func tune(peer: ENetPacketPeer) -> void:
	peer.set_timeout(0, NetRules.TIMEOUT_MIN_MS, NetRules.TIMEOUT_MAX_MS)
	peer.throttle_configure(5000, ENetPacketPeer.PACKET_THROTTLE_SCALE, 0)
