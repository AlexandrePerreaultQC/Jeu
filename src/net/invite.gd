extends RefCounted
## Code d'invitation : adresse, port, secret et empreinte du certificat, en lettres et
## chiffres sans ambiguïté (ni I, L, O ni U), avec un caractère de contrôle. 34 signes.

const NetRules := preload("res://src/net/net_rules.gd")
const Secure := preload("res://src/net/secure.gd")

const ALPHABET := "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
const GROUP := 5


static func new_secret() -> PackedByteArray:
	return Crypto.new().generate_random_bytes(NetRules.SECRET_BYTES)


## Adresse IPv4 « a.b.c.d » ; "" si l'hôte ne la connaît pas (à saisir par l'invité).
static func encode(address: String, port: int, secret: PackedByteArray,
		print: PackedByteArray) -> String:
	var bytes := PackedByteArray([NetRules.CODE_VERSION])
	var parts := address.split(".")
	for k in 4:
		bytes.append(parts[k].to_int() if address.is_valid_ip_address() and parts.size() == 4 else 0)
	bytes.append(port >> 8)
	bytes.append(port & 0xff)
	bytes.append_array(secret)
	bytes.append_array(print)
	bytes.append(Secure.digest(bytes)[0])
	var text := _to_text(bytes)
	var groups := PackedStringArray()
	for k in range(0, text.length(), GROUP):
		groups.append(text.substr(k, GROUP))
	return "-".join(groups)


## {address ("" si absente), port, secret (texte), print} ; {} si le code est faux. Les
## espaces, tirets, retours à la ligne et minuscules sont tolérés.
static func decode(code: String) -> Dictionary:
	var text := ""
	for c in code.left(200).to_upper():
		if c in " -\t\r\n":
			continue
		var letter := "0" if c == "O" else ("1" if c in "IL" else c)
		if not letter in ALPHABET:
			return {}
		text += letter
	var size := 1 + 4 + 2 + NetRules.SECRET_BYTES + NetRules.PRINT_BYTES + 1
	if text.length() != ceili(size * 8 / 5.0):
		return {}
	var bytes := _to_bytes(text).slice(0, size)
	if bytes[0] != NetRules.CODE_VERSION or bytes[size - 1] != Secure.digest(bytes.slice(0, size - 1))[0]:
		return {}
	var address := "%d.%d.%d.%d" % [bytes[1], bytes[2], bytes[3], bytes[4]]
	var port := bytes[5] * 256 + bytes[6]
	if port < 1:
		return {}
	var at := 7 + NetRules.SECRET_BYTES
	return {"address": "" if address == "0.0.0.0" else address, "port": port,
			"secret": bytes.slice(7, at).hex_encode(),
			"print": bytes.slice(at, at + NetRules.PRINT_BYTES)}


static func _to_text(bytes: PackedByteArray) -> String:
	var out := ""
	var held := 0
	var bits := 0
	for b in bytes:
		held = (held << 8) | b
		bits += 8
		while bits >= 5:
			bits -= 5
			out += ALPHABET[(held >> bits) & 31]
		held &= (1 << bits) - 1
	if bits > 0:
		out += ALPHABET[(held << (5 - bits)) & 31]
	return out


static func _to_bytes(text: String) -> PackedByteArray:
	var out := PackedByteArray()
	var held := 0
	var bits := 0
	for c in text:
		held = (held << 5) | ALPHABET.find(c)
		bits += 5
		if bits >= 8:
			bits -= 8
			out.append((held >> bits) & 0xff)
		held &= (1 << bits) - 1
	return out
