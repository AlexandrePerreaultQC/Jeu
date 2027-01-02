extends RefCounted
## L'île de la première partie, déjà générée et gardée sur le disque d'un lancement à l'autre. Elle ne sert
## qu'à gagner du temps : absente, abîmée ou d'une autre version du jeu, l'île se génère comme d'habitude. Aucun nœud, tout peut se faire dans un fil.
##
## Interface : fetch() rend une île, du disque si elle y est ; keep() la range ; peek() dit laquelle est rangée.

const DragonPlan := preload("res://src/world/dragon_plan.gd")
const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const PeakGround := preload("res://src/world/peak_ground.gd")
const Version := preload("res://src/update/version.gd")

const SPARE := "user://ile-prochaine.dat" ## celle de la première partie du prochain lancement
const MAX_BYTES := 32 << 20  ## d'un fichier (environ 2 Mo en pratique)
const MAX_OPEN := 128 << 20  ## une fois décompressé
const PACKING := FileAccess.COMPRESSION_ZSTD


## Dans l'éditeur, le générateur change sans que le numéro de version bouge : rien n'est gardé.
static func usable() -> bool:
	return not OS.has_feature("editor")


## L'île rangée là si c'est bien celle-ci, sinon une île générée. null si « stop » l'interrompt. Elle ne sert
## qu'une fois : le fichier s'en va, pour ne pas rejouer la même île au lancement suivant.
## path : "" pour ne pas regarder le disque. tell : voir IslandGenerator.generate().
static func fetch(path: String, seed_value: int, settings := {}, stop := [],
		tell := Callable()) -> IslandData:
	if path != "" and holds(path, seed_value, settings):
		var kept := _read(path)
		DirAccess.remove_absolute(path)
		if kept != null:
			return kept
	return IslandGenerator.generate(seed_value, settings, stop, tell)


## {version, seed, settings} de l'île rangée, {} s'il n'y en a pas pour cette version du jeu.
static func peek(path: String) -> Dictionary:
	var file := _open(path)
	return {} if file == null else _head(file)


static func holds(path: String, seed_value: int, settings: Dictionary) -> bool:
	var head := peek(path)
	return not head.is_empty() and head.seed == seed_value and head.settings == MatchSettings.clean(settings)


## Écrit à côté puis renomme : une coupure ne laisse pas un fichier tronqué.
static func keep(path: String, data: IslandData) -> void:
	var values := {}
	for name in _fields(data):
		values[name] = data.get(name)
	# Chaque case y désigne sa montagne : son numéro suffit, au lieu de la recopier des centaines de fois.
	var rocks := {}
	for cell: int in data.rock_cells:
		rocks[cell] = data.mountains.find(data.rock_cells[cell])
	values.rock_cells = rocks
	var bytes := var_to_bytes(values)
	var draft := path + ".tmp"
	var file := FileAccess.open(draft, FileAccess.WRITE)
	if file == null:
		return
	var packed := bytes.compress(PACKING)
	file.store_var({"version": Version.VERSION, "seed": data.seed_value, "settings": data.settings,
			"size": bytes.size(), "print": _print_of(packed)})
	file.store_buffer(packed)
	file.flush()
	var whole := file.get_error() == OK
	file.close()
	if whole:
		DirAccess.rename_absolute(draft, path)
	else: # disque plein
		DirAccess.remove_absolute(draft)


static func _read(path: String) -> IslandData:
	var file := _open(path)
	if file == null:
		return null
	var head := _head(file)
	if head.is_empty():
		return null
	var packed := file.get_buffer(file.get_length() - file.get_position())
	if _print_of(packed) != head.print:
		return null
	var values: Variant = bytes_to_var(packed.decompress(head.size, PACKING))
	if not values is Dictionary:
		return null
	var data := IslandData.new()
	for name in _fields(data):
		if not values.has(name):
			return null
		data.set(name, values[name])
	if data.seed_value != head.seed or data.settings != head.settings:
		return null
	for cell: int in data.rock_cells:
		data.rock_cells[cell] = data.mountains[data.rock_cells[cell]]
	if not data.dragon.is_empty():
		data.peak = PeakGround.new(data.dragon.layout, DragonPlan.frame(data.dragon))
	return data


static func _open(path: String) -> FileAccess:
	if not FileAccess.file_exists(path):
		return null
	var file := FileAccess.open(path, FileAccess.READ)
	return null if file == null or file.get_length() > MAX_BYTES or file.get_length() < 8 else file


static func _head(file: FileAccess) -> Dictionary:
	if file.get_32() > file.get_length(): # la taille annoncée par store_var
		return {}
	file.seek(0)
	var head: Variant = file.get_var()
	if not head is Dictionary or head.get("version") != Version.VERSION or not head.get("seed") is int \
			or not head.get("settings") is Dictionary or not head.get("print") is String \
			or not head.get("size") is int or head.size <= 0 or head.size > MAX_OPEN:
		return {}
	return head


static func _print_of(bytes: PackedByteArray) -> String:
	var hashing := HashingContext.new()
	hashing.start(HashingContext.HASH_SHA256)
	hashing.update(bytes)
	return hashing.finish().hex_encode()


## Tout ce qui décrit l'île ; le sol exact de la montagne (« peak ») se relit de ses propres ressources.
static func _fields(data: IslandData) -> Array[String]:
	var out: Array[String] = []
	for entry in data.get_property_list():
		if entry.usage & PROPERTY_USAGE_SCRIPT_VARIABLE and entry.name != "peak":
			out.append(entry.name)
	return out
