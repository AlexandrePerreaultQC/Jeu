extends RefCounted
## L'annonce d'une version : {"version": "0.2.0", "notes": "…", "packages": {"Windows":
## {"url", "size", "sha256", "file"}}}. Rien n'y est cru avant la signature. Aucun nœud.

const Rules := preload("res://src/update/update_rules.gd")


## L'annonce signée et plus récente que « current », {} sinon.
static func read(raw: PackedByteArray, signature: PackedByteArray, public_key: String,
		current: String, system: String) -> Dictionary:
	if raw.size() > Rules.FEED_MAX or not signed(raw, signature, public_key):
		return {}
	var json := JSON.new()
	if json.parse(raw.get_string_from_utf8()) != OK or typeof(json.data) != TYPE_DICTIONARY:
		return {}
	var version: Variant = json.data.get("version")
	var packages: Variant = json.data.get("packages")
	if typeof(version) != TYPE_STRING or not newer(version, current) \
			or typeof(packages) != TYPE_DICTIONARY:
		return {}
	var found: Variant = packages.get(system)
	if typeof(found) != TYPE_DICTIONARY:
		return {}
	var url: Variant = found.get("url")
	var size: Variant = found.get("size")
	var digest: Variant = found.get("sha256")
	var file: Variant = found.get("file")
	if typeof(url) != TYPE_STRING or not (url as String).begins_with("https://") \
			or typeof(size) != TYPE_FLOAT or size < 1.0 or size > Rules.PACKAGE_MAX \
			or typeof(digest) != TYPE_STRING or (digest as String).length() != 64 \
			or typeof(file) != TYPE_STRING or file == "":
		return {}
	var notes: Variant = json.data.get("notes")
	return {"version": version, "url": url, "size": int(size), "sha256": (digest as String).to_lower(),
			"file": file, "notes": (notes as String).left(Rules.NOTES_MAX) if typeof(notes) == TYPE_STRING else ""}


static func signed(raw: PackedByteArray, signature: PackedByteArray, public_key: String) -> bool:
	if public_key == "" or signature.is_empty() or signature.size() > Rules.SIGNATURE_MAX:
		return false
	var key := CryptoKey.new()
	if key.load_from_string(public_key, true) != OK:
		return false
	return Crypto.new().verify(HashingContext.HASH_SHA256, digest(raw), signature, key)


static func digest(bytes: PackedByteArray) -> PackedByteArray:
	var context := HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	context.update(bytes)
	return context.finish()


## « 0.10.0 » est plus récente que « 0.9.3 » ; une version mal écrite ne l'est jamais.
static func newer(version: String, current: String) -> bool:
	var a := _numbers(version)
	var b := _numbers(current)
	return not a.is_empty() and not b.is_empty() and a > b


static func _numbers(version: String) -> Array:
	var parts := version.split(".")
	if parts.size() != 3:
		return []
	var out: Array = []
	for part in parts:
		if not part.is_valid_int() or part.length() > 6 or part.to_int() < 0:
			return []
		out.append(part.to_int())
	return out
