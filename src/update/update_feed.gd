extends RefCounted
## L'annonce d'une version : {"version": "0.2.0", "notes": "…", "packages": {"Windows":
## {"url", "size", "sha256", "file", "data": {"url", "size", "sha256", "program"}}}}. « url »
## est le programme entier ; « data », facultatif, le seul pack de données, pour le programme
## « program ». Les clients 0.4.0 ignorent « data ». Rien n'y est cru avant la signature. Aucun nœud.

const Rules := preload("res://src/update/update_rules.gd")
const Boot := preload("res://src/boot/boot.gd")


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
	var out := _download(found)
	var file: Variant = found.get("file")
	if out.is_empty() or typeof(file) != TYPE_STRING or file == "":
		return {}
	var notes: Variant = json.data.get("notes")
	out.merge({"version": version, "file": file, "data": {},
			"notes": (notes as String).left(Rules.NOTES_MAX) if typeof(notes) == TYPE_STRING else ""})
	var data: Variant = found.get("data")
	if typeof(data) == TYPE_DICTIONARY and typeof(data.get("program")) == TYPE_STRING:
		var pack := _download(data)
		if not pack.is_empty():
			pack["program"] = data.program
			out.data = pack
	return out


## {url, size, sha256} bien formés (https seulement), {} sinon.
static func _download(found: Dictionary) -> Dictionary:
	var url: Variant = found.get("url")
	var size: Variant = found.get("size")
	var digest_text: Variant = found.get("sha256")
	if typeof(url) != TYPE_STRING or not (url as String).begins_with("https://") \
			or typeof(size) != TYPE_FLOAT or size < 1.0 or size > Rules.PACKAGE_MAX \
			or typeof(digest_text) != TYPE_STRING or (digest_text as String).length() != 64:
		return {}
	return {"url": url, "size": int(size), "sha256": (digest_text as String).to_lower()}


static func signed(raw: PackedByteArray, signature: PackedByteArray, public_key: String) -> bool:
	return Boot.signed(raw, signature, public_key)


static func digest(bytes: PackedByteArray) -> PackedByteArray:
	return Boot.digest(bytes)


## « 0.10.0 » est plus récente que « 0.9.3 » ; une version mal écrite ne l'est jamais.
static func newer(version: String, current: String) -> bool:
	return Boot.newer(version, current)
