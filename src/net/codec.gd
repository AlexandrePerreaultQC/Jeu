extends RefCounted
## Lit un message d'un client sans rien lui faire confiance : la forme binaire est vérifiée
## AVANT bytes_to_var. Seul passe un dictionnaire à plat, à clés texte, dont les valeurs
## sont des booléens, entiers, réels, textes courts ou Vector3. Ni objet, ni tableau, ni
## emboîtement, ni octet en trop.

const NetRules := preload("res://src/net/net_rules.gd")

const WIDE := 1 << 16 ## drapeau : entier ou réel sur 64 bits


## {} si le message est refusé (aucun message valable n'est vide).
static func read(bytes: PackedByteArray) -> Dictionary:
	var size := bytes.size()
	if size < 8 or size > NetRules.MAX_PACKET or size % 4 != 0 \
			or bytes.decode_u32(0) != TYPE_DICTIONARY:
		return {}
	var count := bytes.decode_u32(4)
	if count < 1 or count > NetRules.MAX_ENTRIES:
		return {}
	var at := 8
	for k in count * 2:
		at = _skip(bytes, at, k % 2 == 0)
		if at < 0:
			return {}
	if at != size:
		return {}
	var msg: Variant = bytes_to_var(bytes)
	return msg if typeof(msg) == TYPE_DICTIONARY else {}


## Position après la valeur qui commence en « at » ; -1 si elle est refusée.
static func _skip(bytes: PackedByteArray, at: int, key: bool) -> int:
	var size := bytes.size()
	if at + 8 > size:
		return -1
	var header := bytes.decode_u32(at)
	var type := header & 0xff
	var flags := header & ~0xff
	at += 4
	if key and type != TYPE_STRING:
		return -1
	match type:
		TYPE_BOOL:
			return at + 4 if flags == 0 else -1
		TYPE_INT, TYPE_FLOAT:
			if flags != 0 and flags != WIDE:
				return -1
			at += 8 if flags == WIDE else 4
		TYPE_VECTOR3:
			if flags != 0:
				return -1
			at += 12
		TYPE_STRING:
			var length := bytes.decode_u32(at)
			if flags != 0 or length > NetRules.MAX_TEXT or at + 4 + length > size \
					or not _utf8(bytes, at + 4, length):
				return -1
			at += 4 + int((length + 3) / 4) * 4
		_:
			return -1
	return at if at <= size else -1


## UTF-8 bien formé et sans octet nul (sinon le moteur se plaint à chaque message).
static func _utf8(bytes: PackedByteArray, from: int, length: int) -> bool:
	var k := from
	var end := from + length
	while k < end:
		var b := bytes[k]
		var more := 0
		var low := 0
		var code := b
		if b == 0:
			return false
		elif b >= 0xC2 and b <= 0xDF:
			more = 1
			low = 0x80
			code = b & 0x1F
		elif b >= 0xE0 and b <= 0xEF:
			more = 2
			low = 0x800
			code = b & 0x0F
		elif b >= 0xF0 and b <= 0xF4:
			more = 3
			low = 0x10000
			code = b & 0x07
		elif b >= 0x80:
			return false
		if k + more >= end:
			return false
		for j in more:
			var next := bytes[k + 1 + j]
			if next & 0xC0 != 0x80:
				return false
			code = (code << 6) | (next & 0x3F)
		if more > 0 and (code < low or code > 0x10FFFF or (code >= 0xD800 and code <= 0xDFFF)):
			return false
		k += 1 + more
	return true
