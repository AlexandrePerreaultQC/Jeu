extends RefCounted
## Records personnels hors ligne : un petit fichier local de nombres, sans rien qui désigne
## le joueur, et aucun classement entre joueurs. Aucun nœud.
## Ajouter un record : une ligne dans RECORDS et, s'il lit une autre donnée de la partie,
## la clé correspondante dans le résultat donné à update.

const Language := preload("res://src/text/language.gd")
const LocalFile := preload("res://src/game/local_file.gd")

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


## Plus petite valeur plausible : un meilleur rang de 0 serait imbattable.
static func _least(name_key: String) -> int:
	for key: String in RECORDS:
		if RECORDS[key].keep == "low" and name_key.begins_with(key):
			return 1
	return 0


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
				news.append(Language.t(record.news))
	return {"records": out, "news": news}


## « Meilleur rang : 3 · … », pour ce mode.
static func summary(records: Dictionary, mode: String) -> String:
	var parts := PackedStringArray()
	for key: String in RECORDS:
		if records.has(_key(key, mode)):
			parts.append(Language.t("%s : %d") % [Language.t(RECORDS[key].label), records[_key(key, mode)]])
	return "" if parts.is_empty() else Language.t("Vos records — ") + " · ".join(parts)


## Fichier absent, abîmé ou illisible : on repart de rien. Seuls les nombres positifs des
## records connus sont gardés.
static func load_records(path := PATH) -> Dictionary:
	var out := {}
	var data := LocalFile.read(path, MAX_BYTES)
	for name_key: Variant in data:
		var value: Variant = data[name_key]
		var known := typeof(name_key) == TYPE_STRING and RECORDS.keys().any(
				func(key: String) -> bool: return name_key == key or name_key.begins_with(key + "_"))
		if known and LocalFile.is_count(value) and int(value) >= _least(name_key):
			out[name_key] = int(value)
	return out


static func save_records(records: Dictionary, path := PATH) -> void:
	LocalFile.write(path, records)
