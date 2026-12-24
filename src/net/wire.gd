extends RefCounted
## Messages de l'hôte vers les joueurs (comprimés au-delà d'une taille) et réglages d'une
## liaison. Les messages des joueurs, eux, ne sont jamais comprimés (codec.gd).

const NetRules := preload("res://src/net/net_rules.gd")

const PACKED := 0x315A4A4A ## en-tête d'un message comprimé (un Variant commence par 27)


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
