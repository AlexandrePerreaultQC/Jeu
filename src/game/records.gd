extends RefCounted
## Records personnels hors ligne : un petit fichier local de nombres, sans rien qui désigne
## le joueur, et aucun classement entre joueurs. Aucun nœud.
## Ajouter un record : une ligne dans RECORDS et, s'il lit une autre donnée de la partie,
## la clé correspondante dans le résultat donné à update.

const PATH := "user://records.json"
const MAX_BYTES := 4096

## Clé -> description, dans l'ordre d'affichage. from : donnée du résultat de la partie
## {rank, kills, won, games}. keep : « sum » (on additionne), « high » ou « low » (le
## meilleur). per_mode : un record par mode. news : annoncé sous ce nom quand il est battu.
const RECORDS := {
	"rank": {"label": "meilleur rang", "from": "rank", "keep": "low", "per_mode": true,
			"news": "meilleur rang"},
	"kills": {"label": "éliminations en une partie", "from": "kills", "keep": "high",
			"news": "éliminations en une partie"},
	"wins": {"label": "victoires", "from": "won", "keep": "sum"},
	"games": {"label": "parties jouées", "from": "games", "keep": "sum"},
}


static func _key(key: String, mode: String) -> String:
	return "%s_%s" % [key, mode] if RECORDS[key].get("per_mode", false) else key


## Ajoute une partie finie. Rend {records, news : noms des records battus}. Une première
## partie ne bat rien : il n'y avait rien à battre.
static func update(records: Dictionary, mode: String, result: Dictionary) -> Dictionary:
	var out := records.duplicate()
	var news := PackedStringArray()
	var full := result.duplicate()
	full["games"] = 1
	for key: String in RECORDS:
		var record: Dictionary = RECORDS[key]
		var name_key := _key(key, mode)
		var value := int(full[record.from])
		if record.keep == "sum":
			out[name_key] = int(out.get(name_key, 0)) + value
			continue
		if record.keep == "low" and value <= 0:
			continue
		var had := out.has(name_key)
		var better: bool = not had or (value < int(out[name_key]) if record.keep == "low"
				else value > int(out[name_key]))
		if better:
			out[name_key] = value
			if had and record.has("news"):
				news.append(record.news)
	return {"records": out, "news": news}


## « Meilleur rang : 3 · … », pour ce mode.
static func summary(records: Dictionary, mode: String) -> String:
	var parts := PackedStringArray()
	for key: String in RECORDS:
		if records.has(_key(key, mode)):
			parts.append("%s : %d" % [RECORDS[key].label, records[_key(key, mode)]])
	return "" if parts.is_empty() else "Vos records — " + " · ".join(parts)


## Fichier absent, abîmé ou illisible : on repart de rien. Seuls les nombres positifs des
## records connus sont gardés.
static func load_records(path := PATH) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null or file.get_length() > MAX_BYTES:
		return {}
	var bytes := file.get_buffer(file.get_length())
	for byte in bytes: # le fichier n'est fait que d'ASCII
		if byte >= 128 or byte == 0:
			return {}
	var json := JSON.new()
	if json.parse(bytes.get_string_from_ascii()) != OK or typeof(json.data) != TYPE_DICTIONARY:
		return {}
	var out := {}
	for name_key: Variant in json.data:
		var value: Variant = json.data[name_key]
		var known := typeof(name_key) == TYPE_STRING and RECORDS.keys().any(
				func(key: String) -> bool: return name_key == key or name_key.begins_with(key + "_"))
		if known and typeof(value) == TYPE_FLOAT and value >= 0.0 and value < 1.0e9:
			out[name_key] = int(value)
	return out


static func save_records(records: Dictionary, path := PATH) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify(records))
