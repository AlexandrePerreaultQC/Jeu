extends RefCounted
## Petits fichiers locaux en JSON (records, défis) : lus avec méfiance, écrits sans risque
## de rester à moitié. Ils ne contiennent que de l'ASCII. Aucun nœud.


## {} si le fichier est absent, trop gros, abîmé ou illisible.
static func read(path: String, max_bytes: int) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null or file.get_length() > max_bytes:
		return {}
	var bytes := file.get_buffer(file.get_length())
	for byte in bytes:
		if byte >= 128 or byte == 0:
			return {}
	var json := JSON.new()
	if json.parse(bytes.get_string_from_ascii()) != OK or typeof(json.data) != TYPE_DICTIONARY:
		return {}
	return json.data


## Un nombre fini et positif, tel qu'on en attend d'un fichier.
static func is_count(value: Variant) -> bool:
	return (typeof(value) == TYPE_FLOAT or typeof(value) == TYPE_INT) \
			and value >= 0 and value < 1.0e9


## Écrit à côté puis renomme : une coupure ne laisse pas un fichier tronqué.
static func write(path: String, data: Dictionary) -> void:
	var draft := path + ".tmp"
	var file := FileAccess.open(draft, FileAccess.WRITE)
	if file == null:
		return
	var whole := file.store_string(JSON.stringify(data))
	file.flush()
	whole = whole and file.get_error() == OK
	file.close()
	if not whole: # disque plein : l'ancien fichier reste
		DirAccess.remove_absolute(draft)
		return
	DirAccess.rename_absolute(draft, path)
